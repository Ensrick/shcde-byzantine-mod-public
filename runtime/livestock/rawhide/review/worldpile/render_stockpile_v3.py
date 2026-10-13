"""Build the standalone v3 rawhide sprite from its frozen transparent source.

The old synthetic 6x4 Stockpile composite was rejected because it treated a
goods sprite as floor art. Never infer game placement from that mockup.
"""

from pathlib import Path

from PIL import Image


HERE = Path(__file__).resolve().parent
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


def main() -> None:
    hide = fit_hide(Image.open(HERE / "stacked_hide_source_v3.png").convert("RGBA"))
    hide.save(HERE / "stacked_hide_tile_v3.png")
    print("Wrote standalone v3 64x40 rawhide tile; game Stockpile placement unverified")


if __name__ == "__main__":
    main()
