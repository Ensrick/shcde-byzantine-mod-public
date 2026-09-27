"""The war helmet review sheet (war_helmet_review.py's renders) as review/war_helmet_sheet.png: the idle's guard
at game scale, front, side and back, now and with the war helmet; the war helmet in the throw, the sword thrust
and a death; his face and the helmet close up, now and with it; the visor's lower edge close up; the crown close
up, the model's round bowl beside the pointed one, and its front outline beside the author's reference.

  py -3 art/vanguard/gear/compose_war_helmet.py
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
REVIEW = HERE.parent / "review"
FONT = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 20)
BIG = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 26)
SMALL = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 16)
BG, PAPER, INK, SOFT = (34, 37, 42), (118, 122, 128), (236, 232, 221), (205, 200, 190)
# the author's reference for the pointed top (a 65 x 51 px screenshot, 2026-09-27; not kept here): the helmet's
# width in each pixel row from its tip down to the crop, pixels darker than 200 of 255
REFERENCE_WIDTHS = (3, 5, 6, 6, 9, 11, 14, 18, 21, 23, 26, 29, 32, 35, 38, 40, 42, 44, 46, 47, 50, 50, 52, 54, 54, 55, 56)


def on_grey(path, scale, crop=True):
    with Image.open(REPO / path) as src:
        im = src.convert("RGBA")
    if crop:
        box = im.getchannel("A").getbbox()
        if box:
            pad = 6
            box = (max(0, box[0] - pad), max(0, box[1] - pad), min(im.width, box[2] + pad), min(im.height, box[3] + pad))
            im = im.crop(box)
    back = Image.new("RGBA", im.size, PAPER + (255,))
    back.alpha_composite(im)
    im = back.convert("RGB")
    return im.resize((im.width * scale, im.height * scale), Image.Resampling.NEAREST) if scale > 1 else im


def profile_panel(profile, bowl_px=300):
    """The pointed crown's front outline (grey, the round bowl's dotted) beside the reference's, each scaled so its
    widest row is `bowl_px` wide, their tips level."""
    pointed = np.array(profile["pointed"])
    rounded = np.array(profile["round"])
    ref = np.array([(i + 0.5, w / 2.0) for i, w in enumerate(REFERENCE_WIDTHS)])
    k = bowl_px / (2 * pointed[:, 1].max())
    kr = bowl_px / (2 * ref[:, 1].max())
    apex = pointed[:, 0].max()
    top, gap = 24, 60
    height = int(top + (apex - pointed[:, 0].min()) * k + 30)
    panel = Image.new("RGB", (2 * bowl_px + gap + 40, height), PAPER)
    d = ImageDraw.Draw(panel)
    cx = 20 + bowl_px // 2
    outline = [(cx + x * k, top + (apex - z) * k) for z, x in pointed[::-1]] + \
              [(cx - x * k, top + (apex - z) * k) for z, x in pointed]
    d.polygon(outline, fill=(150, 154, 160), outline=(40, 42, 46))
    for z, x in rounded[::2]:
        for sign in (-1, 1):
            px, py = cx + sign * x * k, top + (apex - z) * k
            d.ellipse((px - 1.5, py - 1.5, px + 1.5, py + 1.5), fill=(60, 60, 200))
    rx = cx + bowl_px + gap
    ref_outline = [(rx + h * kr, top + dep * kr) for dep, h in ref] + [(rx - h * kr, top + dep * kr) for dep, h in ref[::-1]]
    d.polygon(ref_outline, fill=(150, 154, 160), outline=(40, 42, 46))
    d.text((cx - 60, height - 22), "the pointed crown", font=SMALL, fill=(20, 20, 20))
    d.text((rx - 70, top + ref[-1, 0] * kr + 6), "the reference (cropped)", font=SMALL, fill=(20, 20, 20))
    return panel


def main():
    rep = json.loads((HERE / "war_helmet_review.json").read_text(encoding="utf-8"))
    r = rep["renders"]
    steel = rep["steel"]
    rows = []
    cells = []
    for name, entry in r["idle"].items():
        cells.append((f"{name}, now", on_grey(entry["now"], 4)))
        cells.append((f"{name}, war helmet ({entry['metal']['blown']} blown)", on_grey(entry["war_helmet"], 4)))
    rows.append(("Idle guard (A01) at game scale, 57.37 px/m, shown 4x: his helmet now and the war helmet", cells))
    cells = [(f"{label} ({e['metal']['blown']} blown)", on_grey(e["path"], 4)) for label, e in r["actions"].items()]
    rows.append(("The war helmet in action, game scale, shown 4x", cells))
    cells = []
    for view, entry in r["close"].items():
        cells.append((f"{view}, now", on_grey(entry["now"], 1, crop=False)))
        cells.append((f"{view}, war helmet", on_grey(entry["war_helmet"], 1, crop=False)))
    rows.append(("His face and the helmet close up, 640 px/m", cells))
    cells = [(f"{view}", on_grey(path, 1, crop=False)) for view, path in r["edge"].items()]
    rows.append(("The visor's lower edge close up, 1280 px/m (javelins hidden): the barbed flange that stuck out "
                 "below it is gone", cells))
    cells = []
    for view, entry in r["crown"].items():
        for label in ("round", "pointed"):
            im = on_grey(entry[label], 1, crop=False)
            cells.append((f"{view}, {'the model' if label == 'round' else 'pointed'}", im.crop((0, 0, im.width, im.height * 3 // 5))))
    rows.append(("The crown close up, 1600 px/m, a level camera (javelins hidden): the model's round bowl and the pointed "
                 "one", cells))
    rows.append(("Front outline at the same bowl width: the pointed crown (the round bowl dotted) beside the reference's "
                 "outline, traced from the author's picture", [("", profile_panel(rep["crown_profile"]))]))
    pad = 14
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    rows = [(caption, [(text, im, max(im.width, int(probe.textlength(text, font=SMALL)) + 4)) for text, im in cells])
            for caption, cells in rows]
    width = max(sum(w for _t, _im, w in cells) + pad * (len(cells) + 1) for _c, cells in rows)
    title = ("Vanguard: PolyNex \"War helmet\" for review, rendered in Cycles as the game renders "
             f"(steel metallic {steel[0]}, roughness {steel[1]}; blown = pixels at 250 or more on the helmet)")
    notes = ("Left out, as asked: the thin wire, and the barbed flange under the visor's point (the visor keeps its "
             "pointed V and its centre tab). "
             f"Fitted to his head at {rep['fit']['scale']}x the model's centimetres: his head and face "
             f"{rep['fit']['head_clearance_mm_at_idle']} mm clear at the idle, at least "
             f"{rep['fit']['head_clearance_mm_least']} mm in every pose measured.",
             f"The crown drawn up into a point ending in a small rounded knob, as in the author's picture: "
             f"{rep['crown']['apex_raised'] * rep['fit']['scale']:.1f} cm higher on him, the knob "
             f"{rep['crown']['knob_height'] * rep['fit']['scale']:.1f} cm tall and "
             f"{rep['crown']['knob_width_at_half_height'] * rep['fit']['scale']:.1f} cm wide at half its height; "
             "the bowl's sides, the brim, the visor, the cheek plates and the neck guard as they were.",
             f"Roughness {steel[1]} and the steel colours at {rep['tone']} of their value: at roughness 0.55 its big smooth "
             "neck guard clipped up to 37 pixels in one view. About as bright as his helmet now, with none clipped.")
    width = max([width] + [int(probe.textlength(t, font=f)) + 2 * pad for t, f in ((title, BIG),) + tuple((n, SMALL) for n in notes)])
    top = 50 + 24 * len(notes) + 16
    height = top + sum(max(im.height for _t, im, _w in cells) + 70 for _c, cells in rows)
    sheet = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(sheet)
    d.text((pad, 12), title, font=BIG, fill=INK)
    for k, note in enumerate(notes):
        d.text((pad, 50 + 24 * k), note, font=SMALL, fill=SOFT)
    y = top
    for caption, cells in rows:
        d.text((pad, y), caption, font=FONT, fill=INK)
        y += 30
        x = pad
        row_h = max(im.height for _t, im, _w in cells)
        for text, im, w in cells:
            sheet.paste(im, (x, y + row_h - im.height))
            d.text((x, y + row_h + 4), text, font=SMALL, fill=SOFT)
            x += w + pad
        y += row_h + 40
    out = REVIEW / "war_helmet_sheet.png"
    if out.exists():
        n = 1
        while out.with_name(out.name + f".bak.v{n}").exists():
            n += 1
        out.rename(out.with_name(out.name + f".bak.v{n}"))
    sheet.save(out)
    print(out, sheet.size)


if __name__ == "__main__":
    main()
