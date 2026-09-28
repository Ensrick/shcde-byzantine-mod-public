"""Compose native-size A/B rest poses with a 3x display enlargement."""

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE / "review_manifest.json").read_text(encoding="utf-8"))["blocks"]
FACINGS = (0, 2, 3, 6)
BG = (50, 52, 55, 255)
SCALE = 3


def font(size):
    try:
        return ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", size)
    except OSError:
        return ImageFont.load_default()


def main():
    selected = (0, 2) if "C" in sys.argv else (0, 1)
    second = "C easing feet" if selected[1] == 2 else "B narrower"
    cw, ch = 290, 560
    left, top = 165, 72
    sheet = Image.new("RGB", (left + 5 * cw + 18, top + 8 * ch + 20), (20, 21, 23))
    ink = ImageDraw.Draw(sheet)
    ink.text((16, 12), f"Hoplite rest: A planted vs {second}", font=font(22), fill="white")
    ink.text((16, 41), "Actual native pixels rendered at 57 px/m; displayed 3x nearest neighbour", font=font(15), fill=(200, 200, 200))
    for c, phase in enumerate((1, 6, 12, 22, 32)):
        ink.text((left + c * cw + 8, top - 27), f"phase {phase}", font=font(17), fill=(240, 194, 100))
    for ri, facing in enumerate(FACINGS):
        for vi, which in enumerate(selected):
            block = DATA[which]
            row = 2 * ri + vi
            y = top + row * ch
            label = "A planted" if vi == 0 else second
            ink.text((12, y + 10), f"facing {facing}", font=font(17), fill=(235, 235, 235))
            ink.text((12, y + 37), label, font=font(16), fill=(186, 188, 192))
            for c, path in enumerate(block["views"][f"g{facing}"]["paths"]):
                frame = Image.open(path).convert("RGBA")
                panel = Image.new("RGBA", frame.size, BG)
                panel.alpha_composite(frame)
                big = panel.resize((frame.width * SCALE, frame.height * SCALE), Image.Resampling.NEAREST)
                px = left + c * cw + (cw - big.width) // 2
                py = y + (ch - big.height) // 2
                sheet.paste(big.convert("RGB"), (px, py))
    path = HERE / ("review_A_C_native.png" if selected[1] == 2 else "review_A_B_native.png")
    sheet.save(path)
    print(path, sheet.size)


if __name__ == "__main__":
    main()
