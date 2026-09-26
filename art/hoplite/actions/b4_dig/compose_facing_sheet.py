"""Compose selected B4 dig phases in all eight native game facings.

Run after the headless B4 builder with system Python and Pillow::

    py -3 art/hoplite/actions/b4_dig/compose_facing_sheet.py
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FRAMES = HERE.parent / "_work" / "b4_dig" / "dig"
OUT = HERE.parent / "review" / "b4_dig_all_facings.png"
FULL_OUT = HERE.parent / "review" / "b4_dig_front_side_full.png"
PHASES = (1, 4, 8, 10, 12, 15)
SCALE = 3
PAD = 8
LABEL_H = 24
BG = (24, 24, 26, 255)
CELL_BG = (128, 112, 80, 255)


def font(size):
    path = Path("C:/Windows/Fonts/segoeui.ttf")
    return ImageFont.truetype(str(path), size) if path.exists() else ImageFont.load_default()


def main():
    frames = {}
    for facing in range(8):
        for phase in PHASES:
            path = FRAMES / f"phase_g{facing}_{phase - 1:02d}.png"
            rgba = Image.open(path).convert("RGBA")
            canvas = Image.new("RGBA", rgba.size, CELL_BG)
            canvas.alpha_composite(rgba)
            frames[facing, phase] = canvas.resize((rgba.width * SCALE, rgba.height * SCALE), Image.Resampling.NEAREST)
    w = max(im.width for im in frames.values())
    h = max(im.height for im in frames.values())
    label_w = 92
    width = label_w + len(PHASES) * (w + PAD) + PAD
    height = 45 + 8 * (h + LABEL_H + PAD) + PAD
    sheet = Image.new("RGBA", (width, height), BG)
    draw = ImageDraw.Draw(sheet)
    f = font(16)
    draw.text((PAD, 7), "Hoplite B4 digging — eight native facings; pixels shown 3x nearest-neighbour", fill=(235, 235, 235), font=f)
    for facing in range(8):
        y = 45 + facing * (h + LABEL_H + PAD)
        draw.text((PAD, y + h // 2 - 8), f"Facing {facing}", fill=(235, 235, 235), font=f)
        for j, phase in enumerate(PHASES):
            x = label_w + j * (w + PAD)
            im = frames[facing, phase]
            sheet.alpha_composite(im, (x + (w - im.width) // 2, y + h - im.height))
            draw.text((x + 5, y + h + 2), f"Phase {phase}", fill=(235, 235, 235), font=f)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(OUT, optimize=True)
    print(f"Wrote {OUT} ({width} x {height})")

    # The back shield is most prone to turning into a horizontal dome in the
    # front and left-facing views. Show every phase of those views, not just the
    # six sampled moments above.
    full = {}
    for facing in (3, 4):
        for phase in range(1, 16):
            path = FRAMES / f"phase_g{facing}_{phase - 1:02d}.png"
            rgba = Image.open(path).convert("RGBA")
            canvas = Image.new("RGBA", rgba.size, CELL_BG)
            canvas.alpha_composite(rgba)
            full[facing, phase] = canvas.resize((rgba.width * SCALE, rgba.height * SCALE), Image.Resampling.NEAREST)
    w = max(im.width for im in full.values())
    h = max(im.height for im in full.values())
    width = label_w + 8 * (w + PAD) + PAD
    height = 45 + 4 * (h + LABEL_H + PAD) + PAD
    detail = Image.new("RGBA", (width, height), BG)
    draw = ImageDraw.Draw(detail)
    draw.text((PAD, 7), "Hoplite B4 digging — every phase, native facings 3 and 4; 3x nearest-neighbour", fill=(235, 235, 235), font=f)
    for row, (facing, first) in enumerate(((3, 1), (3, 9), (4, 1), (4, 9))):
        y = 45 + row * (h + LABEL_H + PAD)
        draw.text((PAD, y + h // 2 - 8), f"Facing {facing}", fill=(235, 235, 235), font=f)
        for j, phase in enumerate(range(first, min(first + 8, 16))):
            x = label_w + j * (w + PAD)
            im = full[facing, phase]
            detail.alpha_composite(im, (x + (w - im.width) // 2, y + h - im.height))
            draw.text((x + 5, y + h + 2), f"Phase {phase}", fill=(235, 235, 235), font=f)
    detail.convert("RGB").save(FULL_OUT, optimize=True)
    print(f"Wrote {FULL_OUT} ({width} x {height})")


if __name__ == "__main__":
    main()
