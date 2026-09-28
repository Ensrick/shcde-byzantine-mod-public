"""Prove every fast-composited alert pixel equals the 240-frame full Cycles gold."""

from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[5]
FAST = Path(__file__).resolve().parent / "composite_alert240/raw/alert_private"
GOLD = ROOT / "runtime/preview/out/hoplite_steel42_full/alert/raw/alert_private"


def load(path):
    return np.asarray(Image.open(path).convert("RGBA"), dtype=np.uint8)


for phase in range(1, 31):
    for facing in range(8):
        stem = f"alert_private_p{phase:02d}_f{facing}"
        for suffix in (".png", "_raw_m.png"):
            a, b = load(FAST / f"{stem}{suffix}"), load(GOLD / f"{stem}{suffix}")
            if not np.array_equal(a, b):
                diff = np.any(a != b, axis=2)
                raise AssertionError(f"{stem}{suffix}: {int(diff.sum())} differing pixels")
print("PASS 240/240 raw beauties and 240/240 full raw team masks pixel-exact vs gold")
