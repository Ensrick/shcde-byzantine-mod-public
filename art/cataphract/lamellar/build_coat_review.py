"""Review all four horse coats with steel/gold lamellar at native sprite scale."""

import argparse
from pathlib import Path

from PIL import Image, ImageDraw

from recolor_lamellar import COATS, colourize, raw_crop, read_rows


def frame(base, masks, family):
    slot = 2 + (720 if family == "B" else 0)
    row = next(row for row in read_rows(base) if int(row["slot"]) == slot and int(row["alt"]) == 0)
    with Image.open(base / f"page{row['page']}.png") as image:
        page = image.convert("RGBA")
    with Image.open(base / f"page{row['page']}_m.png") as image:
        team_page = image.convert("RGBA")
    x = int(row["x"])
    y = page.height - int(row["y"]) - int(row["h"])
    w, h = int(row["w"]), int(row["h"])
    steel = page.crop((x, y, x + w, y + h))
    key = f"walk_{family}_p00_f2_lamellar_m.png"
    with Image.open(masks / f"walk_{family}" / key) as image:
        ids = image.convert("RGBA").crop(raw_crop(row))
    return steel, colourize(steel, ids, team_page.crop((x, y, x + w, y + h)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--coats", type=Path, required=True)
    parser.add_argument("--masks", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    sprites = []
    for coat in COATS:
        base = args.coats / coat / "body_knight"
        for family in "AB":
            sprites.append((f"{coat} · {'mace' if family == 'A' else 'lance'}", *frame(base, args.masks, family)))
    cell_w = 180
    heights = [max(a.height, b.height) + 31 for _, a, b in sprites]
    sheet = Image.new("RGB", (cell_w * 2, sum(heights) + 27), (38, 39, 42))
    draw = ImageDraw.Draw(sheet)
    draw.text((20, 8), "Steel", fill="white")
    draw.text((cell_w + 20, 8), "Gold", fill="white")
    y = 27
    for (title, steel, gold), height in zip(sprites, heights):
        draw.text((8, y + 2), title, fill=(188, 195, 203))
        for column, sprite in enumerate((steel, gold)):
            x = column * cell_w + (cell_w - sprite.width) // 2
            sheet.paste(sprite, (x, y + 22), sprite)
        y += height
    args.out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.out)
    print(f"native 1:1 four-coat review: {args.out}")


if __name__ == "__main__":
    main()
