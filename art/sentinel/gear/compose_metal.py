"""The metal check image from metal_check.py's renders (system Python 3 with Pillow):

  py -3 art/sentinel/gear/compose_metal.py

writes art/sentinel/review/metal_check.png: the views where Sol's steel blew out most (the idle's guard, facing 3;
melee phase 11, facing 7), at the game's 57.37 px/m enlarged 4x: Cycles as the atlas renders them with the
materials' own values and with sentinel_gear.METAL, and Workbench as the reviews render them, with the totals over
all 32 views.
"""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "_work" / "metal_check"
OUT = HERE.parent / "review" / "metal_check.png"
BG, TEXT, MUTED, ACCENT, GAME = (18, 18, 20), (236, 236, 236), (170, 172, 178), (242, 196, 92), (128, 112, 80)
PAD, SCALE = 10, 4
VIEWS = ("idle01_f3", "melee11_f7")
LOOKS = (("cycles_{}_before", "Cycles, own values"), ("cycles_{}_after", "Cycles, now"),
         ("workbench_{}_after", "Workbench review, now"))


def font(size, bold=False):
    for name in (["segoeuib.ttf", "arialbd.ttf"] if bold else ["segoeui.ttf", "arial.ttf"]):
        try:
            return ImageFont.truetype(str(Path("C:/Windows/Fonts") / name), size)
        except OSError:
            continue
    return ImageFont.load_default()


F_TITLE, F_HEAD, F_BODY = font(22, True), font(15, True), font(13)


def wrap(d, text, fnt, width):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if d.textlength(trial, font=fnt) > width and line:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line]


def tile(path):
    im = Image.open(path).convert("RGBA")
    box = im.getbbox()
    im = im.crop((box[0] - 4, box[1] - 4, box[2] + 4, box[3] + 4))
    bg = Image.new("RGBA", im.size, GAME + (255,))
    bg.alpha_composite(im)
    return bg.resize((bg.width * SCALE, bg.height * SCALE), Image.NEAREST)


def main():
    rep = json.loads((SRC / "metal_check.json").read_text(encoding="utf-8"))
    s = rep["summary"]
    steel, axe = rep["metal"]["Sentinel_Steel"], rep["metal"]["sentinel_axe_steel"]
    notes = [f"Blown pixels (250 or more) over 32 views (idle, walk, two melee phases, 8 facings each), Cycles as the "
             f"atlas renders: Sol's steel {s['cycles before']['shield and quiver steel']['blown_total']} "
             f"(clusters of {s['cycles before']['shield and quiver steel']['largest_cluster']}), now "
             f"{s['cycles after']['shield and quiver steel']['blown_total']}; the axe "
             f"{s['cycles before']['axe']['blown_total']}, now {s['cycles after']['axe']['blown_total']}; "
             f"the helmet, mail, buckle and arrowheads 0.",
             f"Sol's steel (the shields' rims and bosses, the quiver's rim): metallic {steel[0]}, roughness {steel[1]}, "
             f"its colour at {steel[2]}. The axe: metallic {axe[0]}, roughness {axe[1]}. The helmet: "
             f"metallic {rep['helmet']['metallic']}, roughness {rep['helmet']['roughness']}.",
             "Workbench (the review sheets) now reads the same values, with its specular highlight on."]
    tiles = [[tile(SRC / (pattern.format(v) + ".png")) for pattern, _label in LOOKS] for v in VIEWS]
    col_w = max(t.width for row in tiles for t in row)
    row_h = [max(t.height for t in row) for row in tiles]
    width = PAD + len(LOOKS) * (col_w + PAD)
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    lines = [ln for t in notes for ln in wrap(probe, t, F_BODY, width - 2 * PAD)]
    height = 40 + 18 * len(lines) + 30 + sum(h + PAD for h in row_h)
    img = Image.new("RGBA", (width, height), BG + (255,))
    d = ImageDraw.Draw(img)
    d.text((PAD, 8), "Sentinel metal: the atlas's look, no blown highlights", font=F_TITLE, fill=TEXT)
    y = 40
    for t in lines:
        d.text((PAD, y), t, font=F_BODY, fill=MUTED)
        y += 18
    y += 6
    for k, (_p, label) in enumerate(LOOKS):
        d.text((PAD + k * (col_w + PAD), y), label, font=F_HEAD, fill=ACCENT)
    y += 24
    for row, h in zip(tiles, row_h):
        for k, t in enumerate(row):
            img.alpha_composite(t, (PAD + k * (col_w + PAD), y))
        y += h + PAD
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(OUT, optimize=True)
    print("wrote", OUT, img.size)


if __name__ == "__main__":
    main()
