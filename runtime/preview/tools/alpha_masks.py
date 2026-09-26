"""Write the raw mask finish_sprites.py expects for renders made without a mask pass (system Python + Pillow).

The preview has no team colour, so a unit rendered by render_unit_sprites.py needs no mask render: for
every frame in <raw>/<group>/frames.json this writes <key>_raw_m.png with R, G and B zero and alpha equal
to the beauty's alpha, which is what finish_sprites.py reads (R = team, G and B only for its checks).

  py -3.13 runtime/preview/tools/alpha_masks.py --raw runtime/preview/out/vanguard/raw --groups walk_javelin
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--groups", nargs="+", required=True)
    args = ap.parse_args()
    for group in args.groups:
        folder = args.raw / group
        man = json.loads((folder / "frames.json").read_text(encoding="utf-8"))
        for f in man["frames"]:
            beauty = np.asarray(Image.open(folder / f["image"]).convert("RGBA"))
            mask = np.zeros_like(beauty)
            mask[:, :, 3] = beauty[:, :, 3]
            Image.fromarray(mask, "RGBA").save(folder / f["raw_mask"])
        print(f"{group}: {len(man['frames'])} alpha-only raw masks")


if __name__ == "__main__":
    main()
