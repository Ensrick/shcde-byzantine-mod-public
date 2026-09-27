"""The war helmet review sheet (war_helmet_review.py's renders) as review/war_helmet_sheet.png: the idle's guard
at game scale, front, side and back, now and with the war helmet; the war helmet in the throw, the sword thrust
and a death; his face and the helmet close up, now and with it; the visor's lower edge close up.

  py -3 art/vanguard/gear/compose_war_helmet.py
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
REVIEW = HERE.parent / "review"
FONT = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 20)
BIG = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 26)
SMALL = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 16)
BG, PAPER, INK, SOFT = (34, 37, 42), (118, 122, 128), (236, 232, 221), (205, 200, 190)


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


main()
