"""Compare the private Kenchoo mount renders with the current Cataphract at game scale.

Run after the selected walk/gallop frames have been rendered into
runtime/preview/out/cataphract_kenchoo_qa/raw.  These ignored contact sheets
are review aids, not sprite sources.
"""

from pathlib import Path

from PIL import Image, ImageDraw


REPO = Path(__file__).resolve().parents[3]
CURRENT = REPO / "runtime" / "preview" / "out" / "cataphract" / "raw"
CANDIDATE = REPO / "runtime" / "preview" / "out" / "cataphract_kenchoo_qa" / "raw"
OUT = Path(__file__).resolve().parent / "_work"
CELL = (220, 240)
LABEL = 170
HEADER = 38
PIVOT = (192, 240)  # native renderer, top-left coordinates


def tile(path):
    img = Image.open(path).convert("RGBA")
    x = PIVOT[0] - CELL[0] // 2
    y = PIVOT[1] - 198
    return img.crop((x, y, x + CELL[0], y + CELL[1]))


def main():
    OUT.mkdir(exist_ok=True)
    rows = [(state, family, source, root) for state in ("walk", "gallop") for family in "AB"
            for source, root in (("current", CURRENT), ("Kenchoo", CANDIDATE))]
    for phase in (0, 8):
        sheet = Image.new("RGB", (LABEL + 8 * CELL[0], HEADER + len(rows) * CELL[1]), (30, 31, 35))
        draw = ImageDraw.Draw(sheet)
        draw.text((10, 8), f"Cataphract at 57.37 px/m - phase {phase}: current Quaternius vs Kenchoo candidate",
                  fill=(240, 240, 240))
        for facing in range(8):
            draw.text((LABEL + facing * CELL[0] + 8, 18), f"facing {facing}", fill=(210, 210, 210))
        for row, (state, family, source, root) in enumerate(rows):
            block = f"{state}_{family}"
            top = HEADER + row * CELL[1]
            draw.text((10, top + 8), f"{state} {family}", fill=(245, 245, 245))
            draw.text((10, top + 26), source, fill=(180, 190, 200))
            for facing in range(8):
                path = root / block / f"{block}_p{phase:02d}_f{facing}.png"
                if not path.is_file():
                    raise FileNotFoundError(path)
                bg = Image.new("RGBA", CELL, (58, 59, 64, 255))
                bg.alpha_composite(tile(path))
                sheet.paste(bg.convert("RGB"), (LABEL + facing * CELL[0], top))
        path = OUT / f"kenchoo_native_compare_p{phase:02d}.png"
        sheet.save(path)
        print(path)


if __name__ == "__main__":
    main()
