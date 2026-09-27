"""The bow comparison image from render_bows.py's renders (system Python 3 with Pillow):

  py -3 art/shared_gear/recurve_bow/compose_bows.py

writes art/shared_gear/recurve_bow/review/bows_compare.png: the bows braced, side on, at 300 px/m and at the game's
57.37 px/m (enlarged 3x), each with its length and brace, over a 1 m bar.
"""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "_scratch" / "compare"
OUT = HERE / "review" / "bows_compare.png"
BG, PANEL, TEXT, MUTED, ACCENT = (18, 18, 20), (62, 64, 69), (236, 236, 236), (170, 172, 178), (242, 196, 92)
GAME_BG = (128, 112, 80)
PAD = 12


def font(size, bold=False):
    for name in (["segoeuib.ttf", "arialbd.ttf"] if bold else ["segoeui.ttf", "arial.ttf"]):
        try:
            return ImageFont.truetype(str(Path("C:/Windows/Fonts") / name), size)
        except OSError:
            continue
    return ImageFont.load_default()


F_TITLE, F_HEAD, F_BODY = font(24, True), font(16, True), font(14)


def wrap(text, fnt, width):
    measure = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and measure.textlength(trial, font=fnt) > width:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line]


def panel(path, background, scale=1):
    sprite = Image.open(path).convert("RGBA")
    img = Image.new("RGBA", sprite.size, background + (255,))
    img.alpha_composite(sprite)
    return img.resize((img.width * scale, img.height * scale), Image.NEAREST) if scale > 1 else img


def main():
    m = json.loads((SRC / "bows.json").read_text(encoding="utf-8"))
    real = panel(m["views"]["real"]["path"], PANEL)
    game = panel(m["views"]["game"]["path"], GAME_BG, 3)
    ppm = m["views"]["real"]["px_per_m"]
    n = len(m["bows"])
    col = m["spacing_m"] * ppm
    left = (real.width - col * n) / 2
    notes = ("Braced, seen side on (the string plane): the back to the left, the string to the right. The two recurve "
             "variants share one grip: the same 31 mm round leather and cord bindings. Cavalry: the foot bow's limbs "
             "beyond the bindings shortened to 1.05 m tip to tip (12.5 % shorter) and every bend made 15 % deeper "
             "(the limbs' bend 0.154 m against 0.134 m), so the recurves stand further back and the brace grows from "
             "0.120 to 0.139 m.")
    width = max(real.width, game.width) + 2 * PAD
    lines = wrap(notes, F_BODY, width - 2 * PAD)
    height = 40 + 20 * len(lines) + 10 + real.height + 64 + 30 + game.height + PAD
    img = Image.new("RGBA", (width, height), BG + (255,))
    d = ImageDraw.Draw(img)
    d.text((PAD, 8), "Bows at real scale, braced, side on", font=F_TITLE, fill=TEXT)
    y = 42
    for t in lines:
        d.text((PAD, y), t, font=F_BODY, fill=MUTED)
        y += 20
    y += 10
    img.alpha_composite(real, (PAD, y))
    # a 1 m bar at the panel's lower left
    bar_y = y + real.height - 12
    d.line([(PAD + 10, bar_y), (PAD + 10 + ppm, bar_y)], fill=TEXT, width=3)
    d.text((PAD + 10, bar_y - 20), "1 m", font=F_BODY, fill=TEXT)
    y += real.height + 6
    for k, b in enumerate(m["bows"]):
        x = PAD + left + col * k + 6
        for j, part in enumerate(b["name"].split("|")):
            d.text((x, y + 18 * j), part, font=F_HEAD if j == 0 else F_BODY, fill=ACCENT if j == 0 else TEXT)
        d.text((x, y + 38), f"{b['length']:.2f} m, brace {b['brace']:.2f} m", font=F_BODY, fill=MUTED)
    y += 64
    d.text((PAD, y), "The same at the game's 57.37 px/m, enlarged 3x", font=F_HEAD, fill=TEXT)
    y += 26
    img.alpha_composite(game, (PAD, y))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(OUT, optimize=True)
    print("wrote", OUT, img.size)


if __name__ == "__main__":
    main()
