"""Show the original empty shovel versus B4's carried soil at actual sprite resolution.

Run after the B4 dig build::

    py -3 art/hoplite/actions/b4_dig/compose_soil_comparison.py
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
WORK = HERE.parent / "_work"
OUT = HERE.parent / "review" / "b4_dig_dirt_visibility.png"
FACES = (1, 3)
PHASES = (1, 4, 8, 10, 11, 12)
SCALE, PAD = 4, 8
BG, CELL_BG = (24, 24, 26, 255), (128, 112, 80, 255)


def font(size):
    path = Path("C:/Windows/Fonts/segoeui.ttf")
    return ImageFont.truetype(str(path), size) if path.exists() else ImageFont.load_default()


def main():
    cells = {}
    for face in FACES:
        for phase in PHASES:
            for stage in ("b3", "b4_dig"):
                raw = Image.open(WORK / stage / "dig" / f"phase_g{face}_{phase - 1:02d}.png").convert("RGBA")
                canvas = Image.new("RGBA", raw.size, CELL_BG)
                canvas.alpha_composite(raw)
                cells[face, phase, stage] = canvas.resize((raw.width * SCALE, raw.height * SCALE), Image.Resampling.NEAREST)
    cw = max(im.width for im in cells.values())
    ch = max(im.height for im in cells.values())
    left, header, footer = 130, 50, 24
    sheet = Image.new("RGBA", (left + len(PHASES) * (cw + PAD) + PAD,
                               header + 4 * (ch + footer + PAD) + PAD), BG)
    draw = ImageDraw.Draw(sheet)
    f = font(17)
    draw.text((PAD, 7), "Hoplite dig soil — B3 vs B4 native game pixels shown 4x nearest-neighbour", fill=(235, 235, 235), font=f)
    for row, (face, stage) in enumerate((
        (1, "b3"), (1, "b4_dig"), (3, "b3"), (3, "b4_dig"),
    )):
        y = header + row * (ch + footer + PAD)
        draw.text((PAD, y + ch // 2 - 16), f"Facing {face}", fill=(235, 235, 235), font=f)
        draw.text((PAD, y + ch // 2 + 4), stage.upper(), fill=(235, 235, 235), font=f)
        for j, phase in enumerate(PHASES):
            x = left + j * (cw + PAD)
            im = cells[face, phase, stage]
            sheet.alpha_composite(im, (x + (cw - im.width) // 2, y + ch - im.height))
            draw.text((x + 3, y + ch + 2), f"Phase {phase}", fill=(235, 235, 235), font=f)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(OUT, optimize=True)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
