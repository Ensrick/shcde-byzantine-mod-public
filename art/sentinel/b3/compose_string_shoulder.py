"""The string/shoulder check image from string_shoulder_check.py's renders (system Python 3 with Pillow):

  py -3 art/sentinel/b3/compose_string_shoulder.py

writes art/sentinel/b3/review/shot_level_string_shoulder.png: the level shot's draw 6, 7 and 8 at the game's 57.37 px/m
(enlarged 4x) in facings 1, 3 and 7, each as rendered and with the string flat red.
"""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "_work" / "string_shoulder"
OUT = HERE / "review" / "shot_level_string_shoulder.png"
DRAWS, VIEWS, SCALE, PAD = (6, 7, 8), ("g1", "g3", "g7"), 4, 10
BG, TEXT, MUTED, ACCENT, GAME = (18, 18, 20), (236, 236, 236), (170, 172, 178), (242, 196, 92), (128, 112, 80)


def font(size, bold=False):
    for name in (["segoeuib.ttf", "arialbd.ttf"] if bold else ["segoeui.ttf", "arial.ttf"]):
        try:
            return ImageFont.truetype(str(Path("C:/Windows/Fonts") / name), size)
        except OSError:
            continue
    return ImageFont.load_default()


F_TITLE, F_HEAD, F_BODY = font(22, True), font(15, True), font(13)


def tile(path):
    im = Image.open(path).convert("RGBA")
    bg = Image.new("RGBA", im.size, GAME + (255,))
    bg.alpha_composite(im)
    return bg.resize((bg.width * SCALE, bg.height * SCALE), Image.NEAREST)


def main():
    shot = json.loads((HERE / "data" / "shot.json").read_text(encoding="utf-8"))["heights"]["level"]["checks"]
    pairs = shot["crossings_per_phase"]["string_body"]
    phases = shot["phases"]
    tiles = {(d, v, t): tile(SRC / f"draw{d}" / f"{t}_{v}_00.png") for d in DRAWS for v in VIEWS for t in ("plain", "red")}
    col_w = {v: max(tiles[(d, v, t)].width for d in DRAWS for t in ("plain", "red")) for v in VIEWS}
    row_h = {d: max(tiles[(d, v, t)].height for v in VIEWS for t in ("plain", "red")) for d in DRAWS}
    width = PAD + sum(2 * col_w[v] + 3 * PAD for v in VIEWS)
    notes = ["The string runs through the bow arm's shoulder at full draw (the crossings below, triangle pairs, fists "
             "left out). Each facing: as rendered, then with the string flat red, which shows all of it the camera sees.",
             "At 57.37 px/m the 9 mm string is about half a pixel wide and reads as a faint light line from the draw "
             "hand to the nocks. Its pass through the shoulder does not read in any of the nine, so the draw pose stays."]
    height = 40 + 18 * len(notes) + 10 + sum(row_h[d] + 44 for d in DRAWS)
    img = Image.new("RGBA", (width, height), BG + (255,))
    d = ImageDraw.Draw(img)
    d.text((PAD, 8), "Sentinel level shot: the string at the shoulder, full draw, game scale", font=F_TITLE, fill=TEXT)
    y = 40
    for t in notes:
        d.text((PAD, y), t, font=F_BODY, fill=MUTED)
        y += 18
    y += 10
    for dr in DRAWS:
        i = next(k for k, p in enumerate(phases) if p == f"draw {dr}") if f"draw {dr}" in phases else None
        n = pairs[i] if i is not None else "?"
        d.text((PAD, y), f"draw {dr}: string/body {n} pairs", font=F_HEAD, fill=ACCENT)
        x = PAD
        for v in VIEWS:
            for t in ("plain", "red"):
                im = tiles[(dr, v, t)]
                img.alpha_composite(im, (x, y + 22))
                if t == "plain":
                    d.text((x, y + 22 + im.height + 2), f"facing {v[1]}", font=F_BODY, fill=MUTED)
                x += col_w[v] + PAD
            x += PAD
        y += row_h[dr] + 44
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(OUT, optimize=True)
    print("wrote", OUT, img.size)


if __name__ == "__main__":
    main()
