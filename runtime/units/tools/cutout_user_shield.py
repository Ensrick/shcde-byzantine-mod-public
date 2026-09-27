"""Remove the white/grey backdrop from the user's shield without repainting it.

The downloaded JPEG has a warm brown/gold shield against a neutral white
backdrop and grey cast shadow. This colour-separation mask follows the shield's
outer silhouette, fills its interior by scanline, and copies every original
RGB pixel verbatim. It is intentionally specific to this approved source.

    py -3 runtime/units/tools/cutout_user_shield.py
"""

from pathlib import Path

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "art_sources/user_byzantine_shield_original.jpg"
OUTPUT = ROOT / "art_sources/user_byzantine_shield_cutout.png"
NATIVE = ROOT / "review/user_byzantine_shield_60x70.png"


def main() -> None:
    with Image.open(SOURCE) as file:
        original = np.asarray(file.convert("RGB"), dtype=np.uint8)
    if original.shape != (1120, 960, 3):
        raise ValueError(f"Unexpected approved shield dimensions: {original.shape}")

    rgb = original.astype(np.int16)
    # Wood and spear are chromatic. The white backdrop and cast shadow are
    # neutral; their red and blue channels remain close even at dark edges.
    chromatic = ((rgb[:, :, 0] - rgb[:, :, 2] > 16) &
                 (rgb[:, :, 0] - rgb[:, :, 1] > 6) &
                 (rgb[:, :, 0] < 245))
    alpha = np.zeros(original.shape[:2], dtype=np.uint8)
    active_rows = 0
    for y, row in enumerate(chromatic):
        xs = np.flatnonzero(row)
        if xs.size:
            alpha[y, xs[0]:xs[-1] + 1] = 255
            active_rows += 1

    bounds = Image.fromarray(alpha, "L").getbbox()
    if bounds is None or not (45 <= bounds[0] <= 65 and 45 <= bounds[1] <= 65 and
                              905 <= bounds[2] <= 925 and 1020 <= bounds[3] <= 1050):
        raise ValueError(f"Unexpected shield cutout bounds: {bounds}")
    if not 970 <= active_rows <= 1000:
        raise ValueError(f"Unexpected number of shield rows: {active_rows}")

    rgba = np.dstack((original, alpha))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    cutout = Image.fromarray(rgba, "RGBA")
    cutout.save(OUTPUT)
    NATIVE.parent.mkdir(parents=True, exist_ok=True)
    cutout.resize((60, 70), Image.Resampling.LANCZOS).save(NATIVE)
    print(f"Copied source RGB unchanged; transparent bounds {bounds}; "
          f"{active_rows} shield rows; {OUTPUT}; {NATIVE}")


if __name__ == "__main__":
    main()
