"""Prove a finished helmet candidate has no changed colour outside helmet ROIs."""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


def rgba(path):
    return np.asarray(Image.open(path).convert("RGBA"), dtype=np.uint8)


parser = argparse.ArgumentParser()
parser.add_argument("--baseline", type=Path, required=True, help="baseline finished group")
parser.add_argument("--candidate", type=Path, required=True, help="candidate finished group")
parser.add_argument("--rois", type=Path, nargs="+", required=True)
parser.add_argument("--grouped", action="store_true", help="baseline/candidate are roots with frames/<group>")
args = parser.parse_args()
rois = {}
groups = {}
for path in args.rois:
    document = json.loads(path.read_text(encoding="utf-8"))
    rois.update(document["rois"])
    groups.update(document["groups"])
outside = 0
changed = 0
for key, (left, top, right, bottom) in rois.items():
    if args.grouped:
        group = groups[key]
        baseline = args.baseline / "frames" / group
        candidate = args.candidate / "frames" / group
    else:
        baseline, candidate = args.baseline, args.candidate
    base = rgba(baseline / f"{key}.png")
    new = rgba(candidate / f"{key}.png")
    assert base.shape == new.shape
    assert np.array_equal(base[:, :, 3], new[:, :, 3]), key
    diff = np.any(base[:, :, :3] != new[:, :, :3], axis=2)
    changed += int(diff.sum())
    diff[top:bottom, left:right] = False
    n = int(diff.sum())
    outside += n
    if n:
        print("OUTSIDE", key, n)
print("FRAMES", len(rois), "changed RGB", changed, "outside helmet ROI", outside)
if outside:
    raise SystemExit(1)
