"""Native 1:1 review of steel and gold in both weapon families and facings."""

import argparse
from pathlib import Path

from PIL import Image, ImageDraw

from recolor_lamellar import colourize

SAMPLES = (("Mace facing 2", "walk_A_p00_f2"),
           ("Mace facing 6", "walk_A_p00_f6"),
           ("Lance facing 2", "walk_B_p00_f2"),
           ("Lance facing 6", "walk_B_p00_f6"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--masks", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    sprites = []
    for title, key in SAMPLES:
        block = key.split("_p")[0]
        with Image.open(args.raw / block / (key + ".png")) as image, Image.open(
                args.masks / block / (key + "_lamellar_m.png")) as ids:
            steel = image.convert("RGBA")
            gold = colourize(steel, ids)
        box = steel.getchannel("A").getbbox()
        sprites.append((title, steel.crop(box), gold.crop(box)))
    cell_w = 184
    row_heights = [max(steel.height, gold.height) + 35 for _, steel, gold in sprites]
    sheet = Image.new("RGB", (cell_w * 2, sum(row_heights) + 27), (38, 39, 42))
    draw = ImageDraw.Draw(sheet)
    draw.text((20, 8), "Steel", fill="white")
    draw.text((cell_w + 20, 8), "Gold", fill="white")
    y = 27
    for n, (title, steel, gold) in enumerate(sprites):
        draw.text((7, y + 3), title, fill=(188, 195, 203))
        for column, sprite in enumerate((steel, gold)):
            x = column * cell_w + (cell_w - sprite.width) // 2
            sheet.paste(sprite, (x, y + 25), sprite)
        y += row_heights[n]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.out)
    print(f"native 1:1 review: {args.out}")


if __name__ == "__main__":
    main()
