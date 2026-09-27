"""Show the finished, shadowed Border Rider and barded Cataphract coat sprites."""

import csv
from pathlib import Path

from PIL import Image, ImageDraw

from recolor_coat import COATS, REPO

OUT = REPO / "art/horse/review/final_coats_native_atlas.png"


def frame(root, slot):
    with (root / "frames.tsv").open(encoding="utf-8", newline="") as file:
        row = next(r for r in csv.DictReader(file, delimiter="\t")
                   if int(r["slot"]) == slot and int(r["alt"]) == 0)
    with Image.open(root / f"page{row['page']}.png") as page:
        x, y, w, h = [int(row[k]) for k in ("x", "y", "w", "h")]
        crop = page.crop((x, page.height - y - h, x + w, page.height - y)).convert("RGBA")
    pivot = (round(float(row["pivot_x"]) * w), round((1 - float(row["pivot_y"])) * h))
    return crop, pivot


def put(canvas, root, slot, ground):
    image, pivot = frame(root, slot)
    canvas.alpha_composite(image, (ground[0] - pivot[0], ground[1] - pivot[1]))


def main():
    cols = len(COATS)
    tile_w, tile_h = 270, 225
    sheet = Image.new("RGB", (cols * tile_w + 24, 2 * tile_h + 32), (48, 49, 50))
    draw = ImageDraw.Draw(sheet)
    rider = REPO / "runtime/preview/out/units/BorderRider/body_horse_archer_top"
    for n, coat in enumerate(COATS):
        border = REPO / f"runtime/preview/out/units/BorderRider/coats/{coat}/body_horse_archer"
        cat = REPO / f"runtime/preview/out/identity_units/Cataphract/coats/{coat}/body_knight"
        for row, unit in enumerate(("Border Rider", "Cataphract")):
            cell = Image.new("RGBA", (tile_w, tile_h - 24))
            if row == 0:
                put(cell, border, 1202, (135, 162))
                put(cell, rider, 1202, (135, 162))
            else:
                put(cell, cat, 386, (135, 162))
            x, y = n * tile_w + 12, row * tile_h + 24
            sheet.paste(cell, (x, y), cell)
            draw.text((x + 4, y - 19), f"{unit} - {coat}", fill="white")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
