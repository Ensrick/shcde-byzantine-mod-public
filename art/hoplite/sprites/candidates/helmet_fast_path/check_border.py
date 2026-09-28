"""Audit dynamic border-rendered samples against full-scene paired samples."""

import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
SAMPLES = HERE.parent / "helmet_shine/out"


def load(path):
    return np.asarray(Image.open(path).convert("RGBA"), dtype=np.uint8)


rois = json.loads((HERE / "out8_pad70/helmet_roi.json").read_text())
for facing in range(8):
    name = f"alert_private_p01_f{facing}.png"
    cropped = load(HERE / "out8_pad70/raw/alert_private" / name)
    full = load(SAMPLES / "steel_42/raw/alert_private" / name)
    baseline = load(SAMPLES / "baseline/raw/alert_private" / name)
    x0, y0, x1, y1 = rois[name.removesuffix(".png")]
    assert np.array_equal(cropped[y0:y1, x0:x1], full[y0:y1, x0:x1]), facing
    outside_crop = cropped.copy()
    outside_crop[y0:y1, x0:x1] = 0
    assert not np.any(outside_crop[:, :, 3]), facing
    delta = np.any(full != baseline, axis=2)
    outside_delta = delta.copy()
    outside_delta[y0:y1, x0:x1] = False
    assert not np.any(outside_delta), (facing, int(outside_delta.sum()))
    y, x = np.where(delta)
    print(f"f{facing}: crop exact; material-diff bbox {x.min()},{y.min()} to {x.max()},{y.max()}; "
          f"changed pixels {len(x)}")

print("PASS all eight alert facings")

name = "death_back_p24_f3.png"
x0, y0, x1, y1 = json.loads((HERE / "border_death_pad50/raw/helmet_roi.json").read_text())[
    name.removesuffix(".png")]
cropped = load(HERE / "border_death_pad50/raw/death_back" / name)
full = load(HERE / "full_death/raw/death_back" / name)
baseline = load(HERE / "baseline_death/raw/death_back" / name)
assert np.array_equal(cropped[y0:y1, x0:x1], full[y0:y1, x0:x1])
delta = np.any(full != baseline, axis=2)
outside_delta = delta.copy()
outside_delta[y0:y1, x0:x1] = False
if np.any(outside_delta):
    oy, ox = np.where(outside_delta)
    print("OUTSIDE death", list(zip(ox.tolist(), oy.tolist())))
y, x = np.where(delta)
print(f"death p24 f3: crop exact; ROI {x0},{y0} to {x1},{y1}; "
      f"material-diff bbox {x.min()},{y.min()} to {x.max()},{y.max()}; changed pixels {len(x)}")
print("PASS nine full-scene comparisons")
