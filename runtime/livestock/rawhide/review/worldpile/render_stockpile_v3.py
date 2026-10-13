"""Preview squared rawhide piles on a broad isometric native-goods Stockpile.

This is a review-only composite. Native extracted tile_goods are read in place.
No game data is written or installed.
"""

import argparse
from pathlib import Path

from PIL import Image


HERE = Path(__file__).resolve().parent
BASE_SIZE = (64, 32)
HIDE_SIZE = (64, 40)


def fit_hide(source: Image.Image) -> Image.Image:
    # Ignore the nearly invisible image-generation halo before fitting the
    # squared pile to the native 64x32 cell footprint.
    bounds = source.getchannel("A").point(
        lambda alpha: 255 if alpha >= 8 else 0).getbbox()
    if not bounds:
        raise ValueError("rawhide source is empty")
    scaled = source.crop(bounds).resize((56, 38), Image.Resampling.LANCZOS)
    scaled.putalpha(scaled.getchannel("A").point(
        lambda alpha: 0 if alpha < 8 else alpha))
    tile = Image.new("RGBA", HIDE_SIZE)
    tile.alpha_composite(scaled, (4, 0))
    return tile


def load_native(directory: Path, number: int) -> Image.Image:
    image = Image.open(directory / f"tile_goods {number:03}.png").convert("RGBA")
    if image.width != BASE_SIZE[0] or image.height < BASE_SIZE[1]:
        raise ValueError(f"unexpected native tile_goods {number:03} size {image.size}")
    return image


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--native", type=Path, required=True,
                        help="read-only directory extracted by art/medium_armor/extract_armory.py")
    args = parser.parse_args()

    hide = fit_hide(Image.open(HERE / "stacked_hide_source_v3.png").convert("RGBA"))
    hide.save(HERE / "stacked_hide_tile_v3.png")

    native_ids = {5, 193, 241, 265, 393, 777, 905}
    native = {number: load_native(args.native, number) for number in native_ids}

    # Six-by-four contiguous 64x32 isometric cells: each visible native good
    # replaces its empty cell. Four rawhide piles form a central 2x2 block.
    # The hide sprite has no personal pallet; its shared cell uses the game's
    # stockpile floor (tile_goods 005) as every empty cell does.
    layout = [
        [193, 193, 265, 393, 905, 777],
        [193, 241, 265, 393, 905, 777],
        [5,   241, "hide", "hide", 905, 5],
        [5,   5,   "hide", "hide", 5,   5],
    ]
    background = (68, 68, 59, 255)
    canvas = Image.new("RGBA", (384, 208), background)
    ground_x, ground_y = 128, 15
    cells = [(row, col, kind) for row, kinds in enumerate(layout)
             for col, kind in enumerate(kinds)]
    for row, col, kind in sorted(cells, key=lambda cell: (cell[0] + cell[1], cell[1])):
        x = ground_x + (col - row) * 32
        y = ground_y + (col + row) * 16
        base = native[5 if kind == "hide" else kind]
        canvas.alpha_composite(base, (x, y + BASE_SIZE[1] - base.height))
        if kind == "hide":
            canvas.alpha_composite(hide, (x, y + BASE_SIZE[1] - hide.height))

    canvas.save(HERE / "stockpile_broad_v3_game_scale.png")
    canvas.resize((1152, 624), Image.Resampling.NEAREST).save(
        HERE / "stockpile_broad_v3_review.png")
    print("Wrote v3 64x40 rawhide tile and 6x4 native-goods Stockpile previews")


if __name__ == "__main__":
    main()
