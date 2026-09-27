"""Check that an exact-camera Kenchoo ID mask lands on its beauty frame.

This is an independent registration check for the candidate pose/camera path;
the UV projection compositor uses its own finer-grained per-texel information.
"""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]


def check(mask_dir: Path, beauty_dir: Path, min_overlap: float) -> None:
    masks = sorted(mask_dir.glob("*_coat_m.png"))
    if not masks:
        raise RuntimeError(f"No coat ID masks in {mask_dir}")
    for mask_path in masks:
        key = mask_path.stem.removesuffix("_coat_m")
        beauty_path = beauty_dir / f"{key}.png"
        with Image.open(mask_path) as mask_image, Image.open(beauty_path) as beauty_image:
            mask = np.asarray(mask_image.convert("RGBA"))
            beauty = np.asarray(beauty_image.convert("RGBA"))
        if mask.shape != beauty.shape:
            raise RuntimeError(f"Mask/beauty sizes differ for {key}: {mask.shape}, {beauty.shape}")
        opaque = mask[:, :, 3] > 0
        red = opaque & (mask[:, :, 0] > 200) & (mask[:, :, 1] < 70)
        green = opaque & (mask[:, :, 1] > 200) & (mask[:, :, 0] < 70)
        coat = red | green
        if red.sum() < 100 or green.sum() < 50:
            raise RuntimeError(f"Missing Kenchoo body/lower-leg IDs for {key}: {red.sum()}, {green.sum()}")
        overlap = float((coat & (beauty[:, :, 3] > 0)).sum()) / float(coat.sum())
        print(f"{key}: body={red.sum()} lower={green.sum()} beauty-overlap={overlap:.4f}")
        if overlap < min_overlap:
            raise RuntimeError(f"Mask/beauty registration failed for {key}: {overlap:.4f}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mask-dir", type=Path, default=HERE / "_work/facing_masks/walk_A")
    parser.add_argument("--beauty-dir", type=Path,
                        default=REPO / "runtime/preview/out/cataphract_kenchoo/raw/walk_A")
    parser.add_argument("--min-overlap", type=float, default=0.90)
    args = parser.parse_args()
    check(args.mask_dir, args.beauty_dir, args.min_overlap)


if __name__ == "__main__":
    main()
