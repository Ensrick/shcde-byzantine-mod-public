"""Audit a helmet candidate's finished frames against installed-look art."""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


def rgba(path):
    return np.asarray(Image.open(path).convert("RGBA"), dtype=np.uint8)


parser = argparse.ArgumentParser()
parser.add_argument("--baseline", required=True, type=Path, help="root with frames/<group>")
parser.add_argument("--candidate", required=True, type=Path, help="root with frames/<group>")
args = parser.parse_args()
base, candidate = args.baseline.resolve(), args.candidate.resolve()
groups = sorted((base / "frames").glob("*/frames.json"))
assert groups
total = 0
changed = []
for base_doc in groups:
    group = base_doc.parent.name
    base_frames = json.loads(base_doc.read_text(encoding="utf-8"))["frames"]
    candidate_dir = candidate / "frames" / group
    candidate_frames = json.loads((candidate_dir / "frames.json").read_text(encoding="utf-8"))["frames"]
    assert [(x["key"], x["slot"]) for x in candidate_frames] == [
        (x["key"], x["slot"]) for x in base_frames], f"{group}: action frame inventory changed"
    for rec in base_frames:
        a = rgba(base_doc.parent / rec["image"])
        b = rgba(candidate_dir / rec["image"])
        am = rgba(base_doc.parent / rec["mask"])
        bm = rgba(candidate_dir / rec["mask"])
        assert a.shape == b.shape and np.array_equal(a[:, :, 3], b[:, :, 3]), (
            group, rec["key"], "silhouette changed")
        assert np.array_equal(am, bm), (group, rec["key"], "team/shadow mask changed")
        difference = np.max(np.abs(a[:, :, :3].astype(np.int16) - b[:, :, :3].astype(np.int16)), axis=2)
        changed.append(int(np.count_nonzero(difference)))
        total += 1
    print("PASS", group, len(base_frames), "identical alpha/masks, median changed RGB pixels",
          round(float(np.median(changed[-len(base_frames):])), 1))
print("PASS", total, "finished frames: every silhouette and mask identical;")
print("     RGB changed pixels/frame median", round(float(np.median(changed)), 1),
      "max", max(changed), "no-change frames", sum(n == 0 for n in changed))
