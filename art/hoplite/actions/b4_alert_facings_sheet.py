"""Make a reproducible all-facing storyboard from b4_alert.py's headless renders."""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
SPEC = HERE / "_work" / "b4" / "alert" / "sheet.json"
OUT = HERE / "review"
PHASES = ((1, "forward"), (9, "look right"), (24, "look left"))
SCALE = 3
CELL = (90, 185)
PIVOT = (45, 166)
BG = (126, 109, 81, 255)


def font(size):
    path = Path("C:/Windows/Fonts/segoeui.ttf")
    return ImageFont.truetype(str(path), size)


def main():
    spec = json.loads(SPEC.read_text(encoding="utf-8"))["blocks"][0]["views"]
    OUT.mkdir(parents=True, exist_ok=True)
    fw, fh = CELL[0] * SCALE, CELL[1] * SCALE
    label_h, gap, pad = 25, 8, 12
    for start in (0, 4):
        group = range(start, start + 4)
        width = pad * 2 + len(PHASES) * fw + (len(PHASES) - 1) * gap
        height = 70 + 4 * (fh + label_h) + 3 * gap + pad
        sheet = Image.new("RGB", (width, height), (22, 22, 24))
        draw = ImageDraw.Draw(sheet)
        draw.text((pad, 9), f"Hoplite B4 alert — facings {start}–{start + 3}", font=font(22), fill="white")
        draw.text((pad, 40), "Game camera, 57.37 px/m, shown 3×; identical pivot in every cell", font=font(14),
                  fill=(195, 195, 195))
        for row, facing in enumerate(group):
            view = spec[f"g{facing}"]
            x0 = pad
            y0 = 70 + row * (fh + label_h + gap)
            for col, (phase, label) in enumerate(PHASES):
                path = Path(view["paths"][phase - 1])
                sprite = Image.open(path).convert("RGBA")
                cell = Image.new("RGBA", CELL, BG)
                ox = round(PIVOT[0] - view["pivot_px"][0])
                oy = round(PIVOT[1] - view["pivot_px"][1])
                cell.alpha_composite(sprite, (ox, oy))
                enlarged = cell.resize((fw, fh), Image.Resampling.NEAREST)
                x = x0 + col * (fw + gap)
                sheet.paste(enlarged.convert("RGB"), (x, y0))
                draw.text((x + 5, y0 + fh + 3), f"f{facing} · phase {phase} · {label}", font=font(13),
                          fill=(220, 220, 220))
        out = OUT / f"b4_alert_facings_{start}_{start + 3}.png"
        sheet.save(out, optimize=True)
        print(out)


if __name__ == "__main__":
    main()
