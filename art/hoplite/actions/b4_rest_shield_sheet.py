"""Compose the headless B4 rest contact renders for eight-facing visual review."""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "_work" / "b4_rest_shield" / "rest" / "sheet.json"
OUT = HERE / "review" / "b4_rest_shield_all_facings.png"
COMPARE = HERE / "review" / "b4_rest_shield_before_after.png"
SCALE = 3  # nearest-neighbour display only; source PNGs are native resolution
CHOSEN = ("1", "7", "8", "9", "10", "11", "12", "22", "32")
FACE_NAMES = ("back", "back-right", "right", "front-right", "front",
              "front-left", "left", "back-left")
BG = (125, 108, 76, 255)


def font(size, bold=False):
    name = "segoeuib.ttf" if bold else "segoeui.ttf"
    try:
        return ImageFont.truetype(str(Path("C:/Windows/Fonts") / name), size)
    except OSError:
        return ImageFont.load_default()


def main():
    spec = json.loads(MANIFEST.read_text(encoding="utf-8"))
    block = spec["blocks"][0]
    label_to_index = {label: i for i, label in enumerate(block["labels"])}
    # One common cell size preserves size relationships between facings.
    cell_w = max(block["views"][f"g{i}"]["size"][0] for i in range(8)) * SCALE + 14
    cell_h = max(block["views"][f"g{i}"]["size"][1] for i in range(8)) * SCALE + 14
    left, top, bottom = 125, 94, 18
    sheet = Image.new("RGBA", (left + len(CHOSEN) * cell_w + 16,
                                top + 8 * cell_h + bottom), (16, 16, 18, 255))
    draw = ImageDraw.Draw(sheet)
    big, small = font(24, True), font(16)
    draw.text((14, 9), "Hoplite B4 rest — shield contact, 8 facings", fill="white", font=big)
    draw.text((14, 43), "Native 57.37 px/m rendered frames, displayed 3× nearest-neighbour; B3 body and hand poses kept.",
              fill=(194, 192, 184), font=small)
    for c, label in enumerate(CHOSEN):
        draw.text((left + c * cell_w + 8, 73), f"phase {label}", fill=(245, 202, 104), font=small)
    for facing in range(8):
        name = f"g{facing}"
        view = block["views"][name]
        y = top + facing * cell_h
        draw.text((10, y + 8), f"{facing}: {FACE_NAMES[facing]}", fill=(200, 200, 200), font=small)
        for c, label in enumerate(CHOSEN):
            x = left + c * cell_w
            source = Image.open(view["paths"][label_to_index[label]]).convert("RGBA")
            backdrop = Image.new("RGBA", source.size, BG)
            backdrop.alpha_composite(source)
            scaled = backdrop.resize((source.width * SCALE, source.height * SCALE), Image.Resampling.NEAREST)
            sheet.alpha_composite(scaled, (x + (cell_w - scaled.width) // 2,
                                          y + (cell_h - scaled.height) // 2))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(OUT)
    print(OUT, sheet.size)

    # High-resolution three-quarter comparison at the render's real 180 px/m.
    # B3 source frames are numbered from zero; the B4 manifest has phase labels.
    phases = (8, 9, 10, 11, 12)
    old_dir = HERE / "_work" / "b3" / "rest"
    variants = ([("B3: original", old_dir / f"phase_3q_{phase - 1:02d}.png") for phase in phases],
                [("B4: corrected", Path(block["views"]["3q"]["paths"][label_to_index[str(phase)]]))
                 for phase in phases])
    sources = [[Image.open(path).convert("RGBA") for _name, path in row] for row in variants]
    cw = max(im.width for row in sources for im in row) + 14
    ch = max(im.height for row in sources for im in row) + 14
    compare = Image.new("RGBA", (150 + len(phases) * cw + 12, 75 + 2 * ch + 12), (16, 16, 18, 255))
    pen = ImageDraw.Draw(compare)
    pen.text((12, 8), "Hoplite rest: shield hand contact", fill="white", font=big)
    pen.text((12, 39), "Same 180 px/m view; body and hand poses identical. Only shield frame revised.",
             fill=(194, 192, 184), font=small)
    for c, phase in enumerate(phases):
        pen.text((150 + c * cw + 7, 56), f"phase {phase}", fill=(245, 202, 104), font=small)
    for row_index, row in enumerate(sources):
        y = 75 + row_index * ch
        pen.text((12, y + 10), variants[row_index][0][0], fill=(220, 220, 220), font=small)
        for c, src in enumerate(row):
            panel = Image.new("RGBA", src.size, (62, 64, 69, 255))
            panel.alpha_composite(src)
            compare.alpha_composite(panel, (150 + c * cw + (cw - src.width) // 2,
                                            y + (ch - src.height) // 2))
    compare.convert("RGB").save(COMPARE)
    print(COMPARE, compare.size)


if __name__ == "__main__":
    main()
