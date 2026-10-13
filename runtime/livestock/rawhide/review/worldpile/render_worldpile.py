"""Render a review-only freestanding rawhide stack beside extracted native goods.

This writes only to this review directory. The native tile_goods references are
read locally and never copied into the repository.
"""

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
TILE_SIZE = (64, 32)
HIDE_SIZE = (64, 40)  # Same ground footprint, eight pixels of extra pile height.
NATIVE = {
    "planks": 193,
    "blocks": 241,
    "flour": 393,
    "iron": 777,
    "sacks": 905,
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--native", type=Path, required=True,
                        help="read-only directory extracted by art/medium_armor/extract_armory.py")
    args = parser.parse_args()

    source = Image.open(HERE / "stacked_hide_source_v2.png").convert("RGBA")
    if source.size[0] != 2 * source.size[1]:
        raise ValueError(f"source is not a 2:1 tile: {source.size}")
    # The generator leaves a wide near-invisible halo; crop to the real pile.
    bounds = source.getchannel("A").point(
        lambda value: 255 if value >= 8 else 0).getbbox()
    if not bounds:
        raise ValueError("source has no visible rawhide")
    # Crop empty generation margins before fitting the game-scale footprint.
    scaled = source.crop(bounds).resize((56, 38), Image.Resampling.LANCZOS)
    scaled.putalpha(scaled.getchannel("A").point(lambda value: 0 if value < 8 else value))
    hide = Image.new("RGBA", HIDE_SIZE)
    hide.alpha_composite(scaled, (4, 0))
    hide.save(HERE / "stacked_hide_tile_v2.png")

    tiles = {name: Image.open(args.native / f"tile_goods {number:03}.png").convert("RGBA")
             for name, number in NATIVE.items()}
    for name, tile in tiles.items():
        if tile.size != TILE_SIZE:
            raise ValueError(f"native {name} tile has changed: {tile.size}")

    # Exact 1:1 game-scale arrangement of adjoining isometric stockpile cells.
    olive = (70, 70, 60, 255)
    cluster = Image.new("RGBA", (224, 128), olive)
    cells = [
        (0, 0, tiles["planks"]), (1, 0, tiles["blocks"]), (2, 0, tiles["flour"]),
        (0, 1, tiles["iron"]), (1, 1, hide), (2, 1, tiles["sacks"]),
    ]
    for i, j, tile in sorted(cells, key=lambda cell: (cell[0] + cell[1], cell[0])):
        x = 80 + (i - j) * 32
        y = 19 + (i + j) * 16
        # Tall goods occupy the same 64x32 ground cell but extend upward.
        cluster.alpha_composite(tile, (x, y + TILE_SIZE[1] - tile.height))
    cluster.save(HERE / "stockpile_cluster_v2_game_scale.png")
    cluster.resize((896, 512), Image.Resampling.NEAREST).save(
        HERE / "stockpile_cluster_v2_review.png")

    # Separate 5x pixel-scale comparison for silhouette, palette and tile fit.
    font = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 17)
    names = [("Planks", tiles["planks"]), ("Stone", tiles["blocks"]),
             ("Rawhide", hide), ("Iron", tiles["iron"]), ("Sacks", tiles["sacks"])]
    strip = Image.new("RGBA", (5 * 330, 210), olive)
    draw = ImageDraw.Draw(strip)
    for index, (name, tile) in enumerate(names):
        x = index * 330 + 5
        draw.text((x + 4, 5), name, font=font, fill=(239, 228, 206, 255))
        scaled = tile.resize((tile.width * 5, tile.height * 5), Image.Resampling.NEAREST)
        strip.alpha_composite(scaled, (x, 192 - scaled.height))
    strip.save(HERE / "stockpile_comparison_v2.png")
    print("Wrote 64x40 hide pile, exact-scale cluster and comparison")


if __name__ == "__main__":
    main()
