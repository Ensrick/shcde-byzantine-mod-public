"""Native-pixel, all-facing visual QA for PPU-only Hoplite size changes.

The source atlas is never resampled. The 90% panel imitates Unity's Point
texture filter at the smaller on-screen size, around the same ground pivot.
"""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
RED = np.array((0.800, 0.109, 0.219))
SOURCE_PIVOT = (192, 240)  # 384 px canvas; native bottom-left pivot y = 144
CROP = (86, 54, 298, 298)


def tinted_sprite(folder, facing, strength):
    key = f"walk_p01_f{facing}"
    colour = np.asarray(Image.open(folder / f"{key}.png").convert("RGBA"), dtype=np.float64)
    mask = np.asarray(Image.open(folder / f"{key}_m.png").convert("RGBA"), dtype=np.float64)
    assert colour.shape == mask.shape == (384, 384, 4)
    red = np.rint(mask[:, :, 0:1] * strength) / 255.0
    colour[:, :, :3] = np.rint(colour[:, :, :3] * ((1 - red) + red * RED))
    return Image.fromarray(colour.astype(np.uint8), "RGBA")


def at_scale(image, scale):
    if scale == 1.0:
        return image
    width = round(image.width * scale)
    height = round(image.height * scale)
    smaller = image.resize((width, height), Image.Resampling.NEAREST)
    canvas = Image.new("RGBA", image.size)
    target_pivot = (round(SOURCE_PIVOT[0] * scale), round(SOURCE_PIVOT[1] * scale))
    canvas.alpha_composite(smaller, (SOURCE_PIVOT[0] - target_pivot[0],
                                    SOURCE_PIVOT[1] - target_pivot[1]))
    return canvas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=HERE.parent / "out" / "hoplite_team_colour")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    folder = args.root / "frames" / "walk"
    panel_w, panel_h = CROP[2] - CROP[0], CROP[3] - CROP[1]
    sheet = Image.new("RGB", (panel_w * 8, 28 + 2 * (panel_h + 24)), "#45423c")
    draw = ImageDraw.Draw(sheet)
    draw.text((5, 6), "Hoplite walk / all 8 facings / same ground pivot / Point pixels / red team",
              fill="white")
    for row, scale in enumerate((1.0, 0.9)):
        for facing in range(8):
            sprite = at_scale(tinted_sprite(folder, facing, 0.76), scale).crop(CROP)
            x, y = facing * panel_w, 28 + row * (panel_h + 24)
            tile = Image.new("RGBA", sprite.size, (103, 95, 83, 255))
            tile.alpha_composite(sprite)
            sheet.paste(tile.convert("RGB"), (x, y))
            draw.text((x + 4, y + panel_h + 3), f"f{facing} / {round(scale * 100)}%", fill="white")
    output = args.out or args.root / "scale_all_facings_point_native.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output)
    print(output)


if __name__ == "__main__":
    main()
