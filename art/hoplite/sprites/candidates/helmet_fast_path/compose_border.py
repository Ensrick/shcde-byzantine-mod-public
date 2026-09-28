"""Splice a full-scene Cycles helmet border into exact-pose baseline raw sprites.

Runs under workspace Python (Pillow), once after the headless Blender batch.
No installed game path is accepted or written. Any alpha/edge mismatch fails the
candidate instead of silently shipping changed geometry or a rectangular seam.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


def rgba(path):
    return np.asarray(Image.open(path).convert("RGBA"), dtype=np.uint8)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--baseline-raw", type=Path, required=True)
    p.add_argument("--roi-json", type=Path, required=True)
    p.add_argument("--driver", required=True)
    p.add_argument("--border-pad", type=int, required=True)
    args = p.parse_args()
    out, base = args.out.resolve(), args.baseline_raw.resolve()
    assert out != base and base not in out.parents
    manifest = json.loads(args.roi_json.read_text(encoding="utf-8"))
    report, failures = {}, []
    for key, roi in manifest["rois"].items():
        group = manifest["groups"][key]
        left, top, right, bottom = roi
        source = base / group / f"{key}.png"
        border = out / "border" / group / f"{key}.png"
        destination = out / "raw" / group / f"{key}.png"
        full_mask = out / "raw" / group / f"{key}_raw_m.png"
        baseline_shadow = base / group / f"{key}.shadow.npz"
        new_shadow = out / "raw" / group / f"{key}.shadow.npz"
        if not all(path.is_file() for path in (source, border, full_mask, baseline_shadow, new_shadow)):
            failures.append(f"{group}/{key}: incomplete baseline, border, mask, or shadow")
            continue
        a, b, m = rgba(source), rgba(border), rgba(full_mask)
        if a.shape != b.shape or b.shape != m.shape or a.shape != (384, 384, 4):
            failures.append(f"{group}/{key}: image dimensions changed")
            continue
        if not np.array_equal(a[:, :, 3], m[:, :, 3]):
            failures.append(f"{group}/{key}: copied mask alpha differs from baseline beauty")
            continue
        with np.load(baseline_shadow) as before_shadow, np.load(new_shadow) as after_shadow:
            if (not np.array_equal(before_shadow["pts32"], after_shadow["pts32"]) or
                    not np.array_equal(before_shadow["topology"], after_shadow["topology"])):
                failures.append(f"{group}/{key}: projected shadow or topology reference changed")
                continue
            before_topo = base / group / str(before_shadow["topology"].item())
            after_topo = out / "raw" / group / str(after_shadow["topology"].item())
        if not before_topo.is_file() or not after_topo.is_file() or not np.array_equal(
                np.load(before_topo), np.load(after_topo)):
            failures.append(f"{group}/{key}: shadow topology changed")
            continue
        ac, bc = a[top:bottom, left:right], b[top:bottom, left:right]
        if not np.array_equal(ac[:, :, 3], bc[:, :, 3]):
            failures.append(f"{group}/{key}: baseline pose/alpha differs inside helmet border")
            continue
        dif = np.abs(ac.astype(np.int16) - bc.astype(np.int16))
        edge = max(int(dif[0].max()), int(dif[-1].max()), int(dif[:, 0].max()), int(dif[:, -1].max()))
        if edge:
            failures.append(f"{group}/{key}: border edge differs by {edge}; enlarge border")
            continue
        merged = a.copy()
        merged[top:bottom, left:right] = bc
        assert np.array_equal(merged[:, :, 3], a[:, :, 3])
        Image.fromarray(merged, "RGBA").save(destination)
        assert np.array_equal(rgba(destination), merged)
        outside = np.ones(a.shape[:2], dtype=bool)
        outside[top:bottom, left:right] = False
        assert np.array_equal(merged[outside], a[outside])
        changed = int(np.any(merged[:, :, :3] != a[:, :, :3], axis=2).sum())
        report[key] = {"group": group, "roi": roi, "changedRgbPixels": changed,
                       "alphaExact": True, "teamMaskSource": str(full_mask),
                       "shadowExact": True, "outsideRoiPixelExact": True,
                       "edgeMaxDifference": 0}
    data = {"schema": "hoplite_helmet_border/1", "driver": args.driver,
            "baselineRaw": str(base), "borderPad": args.border_pad,
            "framesExpected": len(manifest["rois"]), "framesPassed": len(report),
            "frames": report, "failures": failures}
    audit = out / "helmet_border_audit.json"
    audit.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    if failures:
        print("BORDER_COMPOSITE_FAILED", len(failures), "of", len(manifest["rois"]))
        for item in failures[:20]:
            print(item)
        raise SystemExit(1)
    print("BORDER_COMPOSITE_PASS", len(report), "beauty frames; full baseline masks reused")


if __name__ == "__main__":
    main()
