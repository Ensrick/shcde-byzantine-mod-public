"""Measure frame-to-frame silhouette changes in the existing private shot art.

This reads PNGs only and does not launch Blender or change an atlas. It is a
rough temporal screen: a large ratio can indicate a pop, but an expected
release also changes the silhouette sharply.
"""

from pathlib import Path
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2] / "_work" / "private_frames" / "rider"


def main():
    block = sys.argv[1] if len(sys.argv) > 1 else "shot"
    assert block in ("shot", "melee")
    first, phases = (272, 32) if block == "shot" else (128, 18)
    for facing in range(8):
        alpha = []
        for phase in range(1, phases + 1):
            slot = first + 8 * (phase - 1) + facing
            path = ROOT / f"body_horse_archer_top-{slot}.png"
            with Image.open(path) as image:
                alpha.append(np.asarray(image.convert("RGBA"))[:, :, 3] > 32)
        ranked = []
        for index, (left, right) in enumerate(zip(alpha, alpha[1:]), 1):
            changed = int(np.count_nonzero(left ^ right))
            union = int(np.count_nonzero(left | right))
            ranked.append((changed / union, index, index + 1, changed, union))
        print(f"facing {facing}:", ", ".join(
            f"{p}->{q}={fraction:.3f} ({changed}/{union})"
            for fraction, p, q, changed, union in sorted(ranked, reverse=True)[:8]))


if __name__ == "__main__":
    main()
