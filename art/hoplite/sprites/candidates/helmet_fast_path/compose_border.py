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
        key_pad = int(manifest.get("pads", {}).get(key, args.border_pad))
        assert 70 <= key_pad <= 120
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
            if not np.array_equal(before_shadow["pts32"], after_shadow["pts32"]):
                failures.append(f"{group}/{key}: projected shadow points changed")
                continue
            # Sparse rerenders may name an identical topology after a different
            # first frame. Compare geometry arrays, not the reference filename.
            before_topo = base / group / str(before_shadow["topology"].item())
            after_topo = out / "raw" / group / str(after_shadow["topology"].item())
        if not before_topo.is_file() or not after_topo.is_file() or not np.array_equal(
                np.load(before_topo), np.load(after_topo)):
            failures.append(f"{group}/{key}: shadow topology changed")
            continue
        ac, bc = a[top:bottom, left:right], b[top:bottom, left:right]
        drift_y, drift_x = np.where(ac[:, :, 3] != bc[:, :, 3])
        reused_aa = 0
        if len(drift_x):
            # Rare Cycles one-sample antialias jitter on *other* equipment was
            # observed in six B3 attack facings. Never alter helmet contour:
            # only reuse an approved baseline pixel if it is well outside the
            # projected helmet mesh and differs by at most one 64-sample step.
            hleft, htop = left + key_pad, top + key_pad
            hright, hbottom = right - key_pad, bottom - key_pad
            alpha_delta = np.abs(ac[drift_y, drift_x, 3].astype(np.int16) -
                                 bc[drift_y, drift_x, 3].astype(np.int16))
            rgb_delta = np.abs(ac[drift_y, drift_x, :3].astype(np.int16) -
                               bc[drift_y, drift_x, :3].astype(np.int16))
            gx, gy = drift_x + left, drift_y + top
            dx = np.maximum(np.maximum(hleft - gx, gx - (hright - 1)), 0)
            dy = np.maximum(np.maximum(htop - gy, gy - (hbottom - 1)), 0)
            # Raw mask G/B explicitly identify shield/spear pixels, both
            # certainly unrelated to the iron helmet. A near-transparent
            # spear tip may vary markedly in straight RGB when one Cycles
            # sample moves, although its alpha changes only 4/255.
            explicit_prop = (m[gy, gx, 1] >= 200) | (m[gy, gx, 2] >= 200)
            far_from_helmet = dx * dx + dy * dy >= 20 * 20
            rgb_max = rgb_delta.max(axis=1)
            alpha_max = np.maximum(ac[drift_y, drift_x, 3], bc[drift_y, drift_x, 3])
            colour_ok = ((rgb_max <= 2) |
                         (explicit_prop & (rgb_max <= 3)) |
                         (explicit_prop & (alpha_max <= 12) & (rgb_max <= 32)))
            if (len(drift_x) > 2 or alpha_delta.max() > 4 or
                    not np.all(colour_ok) or not np.all(far_from_helmet | explicit_prop)):
                failures.append(f"{group}/{key}: baseline pose/alpha differs inside helmet border "
                                f"({len(drift_x)} pixels, max alpha {int(alpha_delta.max())}, "
                                f"max RGB {int(rgb_delta.max())})")
                continue
            bc = bc.copy()
            bc[drift_y, drift_x] = ac[drift_y, drift_x]
            reused_aa = len(drift_x)
            assert np.array_equal(ac[:, :, 3], bc[:, :, 3])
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
        report[key] = {"group": group, "roi": roi, "borderPad": key_pad,
                       "changedRgbPixels": changed,
                       "alphaExact": True, "teamMaskSource": str(full_mask),
                       "shadowExact": True, "outsideRoiPixelExact": True,
                       "edgeMaxDifference": 0,
                       "baselineAntialiasPixelsReused": reused_aa}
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
