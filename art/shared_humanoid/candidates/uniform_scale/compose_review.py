"""Compose the review sheets in review/ from review/_panels/<tag>/ (render_review.py output).

  py -3 compose_review.py            (system Python 3 with Pillow; Blender's Python has no Pillow)

(a) standing_old_vs_new.png   front and side, approved | candidate | |difference| x8
(b) thrust_old_vs_new.png     frames 12, 17, 21, three-quarter view, measured spear length on each
(c) walk_old_vs_new.png, walk_v2_old_vs_new.png   frames 0, 8, 16, 24: approved | candidate | literal
(d) sprites_idle_f16.png, sprites_thrust_f17.png  game camera, 8 facings, 3x nearest neighbour
"""

import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
PANELS = HERE / "review" / "_panels"
OUT = HERE / "review"
BG = (38, 40, 44)
INK = (235, 235, 235)
DIM = (170, 175, 182)
ACCENT = {"old": (240, 170, 90), "new": (120, 200, 140), "literal": (150, 170, 240)}
NAMES = {"old": "APPROVED (Z-only 0.9 parent)", "new": "CANDIDATE (uniform scale)",
         "literal": "LITERAL world match (reference)"}
INFO = {tag: json.loads((PANELS / f"panels_{tag}.json").read_text(encoding="utf-8"))["panels"]
        for tag in ("old", "new", "literal") if (PANELS / f"panels_{tag}.json").exists()}


def font(size, bold=False):
    for name in (("segoeuib.ttf", "arialbd.ttf") if bold else ("segoeui.ttf", "arial.ttf")):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def panel(tag, name, mode="RGB"):
    return Image.open(PANELS / tag / f"{name}.png").convert(mode)


def titled(img, title, subtitle=None, color=INK):
    head = 34 + (28 if subtitle else 0)
    out = Image.new("RGB", (img.width, img.height + head), BG)
    d = ImageDraw.Draw(out)
    d.text((10, 6), title, fill=color, font=font(22, True))
    if subtitle:
        d.text((10, 36), subtitle, fill=DIM, font=font(19))
    out.paste(img, (0, head))
    return out


def text_width(text, fnt):
    return int(ImageDraw.Draw(Image.new("RGB", (1, 1))).textlength(text, font=fnt)) + 20


def grid(rows, title, note=None, pad=10):
    width = max(max(sum(im.width for im in row) + pad * (len(row) + 1) for row in rows),
                text_width(title, font(28, True)), text_width(note or "", font(19)))
    heights = [max(im.height for im in row) for row in rows]
    top = 56 + (30 if note else 0)
    out = Image.new("RGB", (width, top + sum(heights) + pad * (len(rows) + 1)), BG)
    d = ImageDraw.Draw(out)
    d.text((pad, 10), title, fill=INK, font=font(28, True))
    if note:
        d.text((pad, 50), note, fill=DIM, font=font(19))
    y = top + pad
    for row, h in zip(rows, heights):
        x = pad
        for im in row:
            out.paste(im, (x, y))
            x += im.width + pad
        y += h + pad
    return out


def diff_x8(a, b):
    return ImageChops.difference(a, b).point(lambda v: min(255, v * 8))


def spear(tag, name):
    return INFO[tag][name]["spear_length_m"]


def standing_sheet():
    rows = []
    for view in ("front", "side"):
        old, new = panel("old", f"standing_{view}"), panel("new", f"standing_{view}")
        rows.append([titled(old, NAMES["old"], f"standing, {view}", ACCENT["old"]),
                     titled(new, NAMES["new"], f"standing, {view}", ACCENT["new"]),
                     titled(diff_x8(old, new), "|difference| x 8", f"standing, {view}")])
    grid(rows, "(a) Standing pose: approved vs candidate, same camera and lights",
         "Skinned vertices match to 0.0003 mm; the shield is its true shape now (it was sheared 1.1 % "
         "on the old rig, rim up to 3.8 mm).").save(OUT / "standing_old_vs_new.png")


def thrust_sheet():
    rows = []
    for tag in ("old", "new"):
        rows.append([titled(panel(tag, f"thrust_f{f:02d}"), f"{NAMES[tag]}  frame {f}",
                            f"spear length measured: {spear(tag, f'thrust_f{f:02d}'):.3f} m", ACCENT[tag])
                     for f in (12, 17, 21)])
    grid(rows, "(b) Underarm thrust, frames 12 / 17 / 21, three-quarter view",
         "Authored spear: 2.860 m. On the old rig it stretches as it pitches; on the candidate it is "
         "rigid.").save(OUT / "thrust_old_vs_new.png")


def arm_closeup_sheet():
    old, new = panel("old", "arm_close_thrust_f17"), panel("new", "arm_close_thrust_f17")
    grid([[titled(old, NAMES["old"], "thrust frame 17, right arm", ACCENT["old"]),
           titled(new, NAMES["new"], "thrust frame 17, right arm", ACCENT["new"]),
           titled(diff_x8(old, new), "|difference| x 8", "thrust frame 17, right arm")]],
         "(b) Close-up: right shoulder and arm at the strike",
         "The old upper arm stretches 226.9 -> 243.7 mm (+7.4 %) when raised (shear); the candidate keeps "
         "226.9 mm, so the wrist is 17.6 mm nearer the shoulder.").save(OUT / "thrust_f17_arm_closeup.png")


def walk_sheet(prefix, title, out_name):
    rows = []
    for tag in ("old", "new", "literal"):
        if tag not in INFO:
            continue
        rows.append([titled(panel(tag, f"{prefix}_f{f:02d}"), f"{NAMES[tag]}  f{f}", None, ACCENT[tag])
                     for f in (0, 8, 16, 24)])
    grid(rows, title, "Seen from his right, 8 deg down. The candidate keeps the old sole contacts "
         "(leg pass); the literal method keeps limb directions but moves the feet.").save(OUT / out_name)


def alpha_bbox(images):
    box = None
    for im in images:
        b = im.getchannel("A").getbbox()
        if b:
            box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
    return box


def sprite_sheet(name, frame_label, out_name, scale=3, margin=4):
    tags = ("old", "new")
    imgs = {t: [panel(t, f"sprite_{name}_d{k}", "RGBA") for k in range(8)] for t in tags}
    x0, y0, x1, y1 = alpha_bbox([im for t in tags for im in imgs[t]])
    box = (max(0, x0 - margin), max(0, y0 - margin), x1 + margin, y1 + margin)
    rows = []
    for t in tags:
        cells = []
        for k, im in enumerate(imgs[t]):
            crop = im.crop(box)
            flat = Image.new("RGBA", crop.size, BG + (255,))
            flat.alpha_composite(crop)
            big = flat.convert("RGB").resize((crop.width * scale, crop.height * scale), Image.NEAREST)
            cells.append(titled(big, f"facing {45 * k} deg", None, ACCENT[t]))
        width = sum(c.width for c in cells[:4]) + 30
        rows += [[label_strip(f"{NAMES[t]}  -  {frame_label}", ACCENT[t], width)], cells[:4], cells[4:]]
    first = f"sprite_{name}_d0"
    grid(rows, f"(d) Game camera: orthographic, 30 deg down from -Y, {frame_label}, 8 facings",
         f"62 px per metre (standing figure about 90 px), shown {scale}x nearest neighbour. 0 deg faces the "
         f"camera; each step turns him 45 deg counter-clockwise seen from above. Spear {spear('old', first):.3f} m "
         f"(approved) vs {spear('new', first):.3f} m (candidate).").save(OUT / out_name)


def label_strip(text, color, width):
    im = Image.new("RGB", (width, 36), BG)
    ImageDraw.Draw(im).text((4, 4), text, fill=color, font=font(24, True))
    return im


def main():
    OUT.mkdir(exist_ok=True)
    standing_sheet()
    thrust_sheet()
    arm_closeup_sheet()
    walk_sheet("walk", "(c) Byzantine_Walk_Carry, frames 0 / 8 / 16 / 24", "walk_old_vs_new.png")
    walk_sheet("walkv2", "(c) Sol's V2 mixed walk (CANDIDATE_Byzantine_Walk_Carry_Mixed_V2), frames 0 / 8 / 16 / 24",
               "walk_v2_old_vs_new.png")
    sprite_sheet("idle_f16", "guard idle frame 16", "sprites_idle_f16.png")
    sprite_sheet("thrust_f17", "thrust frame 17", "sprites_thrust_f17.png")
    print("sheets written to", OUT)


if __name__ == "__main__":
    main()
