"""Make an isolated Archer-matched Hoplite colour candidate from saved renders.

This is a deterministic 2-D finish, not a geometry or animation edit. Raw mask G
marks the shield's painted team surface; finished mask R is its anti-aliased team
coverage after the shadow finish. Their product isolates the shield face, while
the finished mask, alpha, shadow, and every non-shield colour pixel stay intact.

Example (run from the repository root)::

  py -3.13 -B art/hoplite/sprites/candidates/archer_colour/recolour_frames.py \
    --source runtime/preview/out/hoplite_team_colour \
    --out runtime/preview/out/hoplite_archer_colour_candidate
"""

import argparse
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image


SHIELD_RGB_FACTOR = 0.64
FORMULA = "round(finished_RGB * (1 - (1 - 0.64) * raw_mask_G/255 * finished_mask_R/255))"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--expected-frames", type=int, default=1270)
    args = parser.parse_args()
    source = args.source.resolve()
    out = args.out.resolve()
    if source == out or source in out.parents or out.exists():
        raise SystemExit("output must be a new, independent directory outside the source")
    groups = sorted((source / "frames").glob("*/frames.json"))
    if not groups:
        raise SystemExit("no finished groups found")
    expected = sum(len(json.loads(p.read_text(encoding="utf-8"))["frames"]) for p in groups)
    if expected != args.expected_frames:
        raise SystemExit(f"source has {expected} frames, expected {args.expected_frames}")

    out_frames = out / "frames"
    out_frames.mkdir(parents=True)
    summary = {
        "schema": "hoplite_archer_colour_finish/1",
        "source": str(source),
        "shield_rgb_factor": SHIELD_RGB_FACTOR,
        "formula": FORMULA,
        "team_mask_strength_for_pack": 1.0,
        "sprite_scale_for_pack": 0.9,
        "groups": {},
    }
    all_slots = set()
    changed_total = 0
    for source_doc in groups:
        group = source_doc.parent.name
        source_raw = source / "raw" / group
        dest = out_frames / group
        dest.mkdir()
        doc = json.loads(source_doc.read_text(encoding="utf-8"))
        changed = 0
        shield = 0
        for rec in doc["frames"]:
            slot = rec.get("slot")
            if not slot or slot in all_slots:
                raise ValueError(f"missing or repeated carrier slot: {slot}")
            all_slots.add(slot)
            original_path = source_doc.parent / rec["image"]
            mask_path = source_doc.parent / rec["mask"]
            raw_path = source_raw / rec["raw_mask"]
            colour = np.asarray(Image.open(original_path).convert("RGBA"), dtype=np.uint8)
            mask = np.asarray(Image.open(mask_path).convert("RGBA"), dtype=np.uint8)
            raw = np.asarray(Image.open(raw_path).convert("RGBA"), dtype=np.uint8)
            if colour.shape != mask.shape or colour.shape != raw.shape:
                raise ValueError(f"{group}/{rec['key']}: source dimensions differ")
            if not np.array_equal(colour[:, :, 3], mask[:, :, 3]):
                raise ValueError(f"{group}/{rec['key']}: finished alpha differs from mask")
            weight = (raw[:, :, 1].astype(np.float64) / 255.0) * (mask[:, :, 0].astype(np.float64) / 255.0)
            if np.any(weight[colour[:, :, 3] == 0]):
                raise ValueError(f"{group}/{rec['key']}: shield weight outside silhouette")
            result = colour.copy()
            result[:, :, :3] = np.rint(
                colour[:, :, :3].astype(np.float64) * (1.0 - (1.0 - SHIELD_RGB_FACTOR) * weight[:, :, None])
            ).astype(np.uint8)
            if not np.array_equal(result[:, :, 3], colour[:, :, 3]):
                raise ValueError(f"{group}/{rec['key']}: alpha changed")
            if np.any(result[:, :, :3][weight == 0] != colour[:, :, :3][weight == 0]):
                raise ValueError(f"{group}/{rec['key']}: a non-shield RGB pixel changed")
            changed += int(np.count_nonzero(np.any(result[:, :, :3] != colour[:, :, :3], axis=2)))
            shield += int(np.count_nonzero(weight))
            Image.fromarray(result, "RGBA").save(dest / rec["image"])
            shutil.copy2(mask_path, dest / rec["mask"])
        doc["colour_postprocess"] = {
            "schema": "hoplite_archer_colour_finish/1",
            "source_frames_json_sha256": sha256(source_doc),
            "source_raw_directory": str(source_raw),
            "shield_rgb_factor": SHIELD_RGB_FACTOR,
            "formula": FORMULA,
        }
        (dest / "frames.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
        clipping = source_doc.parent / "clipping.json"
        if clipping.exists():
            shutil.copy2(clipping, dest / "clipping.json")
        summary["groups"][group] = {
            "frames": len(doc["frames"]),
            "source_frames_json_sha256": sha256(source_doc),
            "candidate_frames_json_sha256": sha256(dest / "frames.json"),
            "shield_coverage_pixels": shield,
            "rgb_changed_pixels": changed,
        }
        changed_total += changed
        print(f"{group}: {len(doc['frames'])} frames, {changed} shield RGB pixels changed")
    if len(all_slots) != args.expected_frames or not changed_total:
        raise ValueError("missing carrier slots or no shield colour correction")
    summary["frames"] = len(all_slots)
    summary["rgb_changed_pixels"] = changed_total
    (out / "recolour_manifest.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"CANDIDATE {out}: {len(all_slots)} frames; masks and alpha retained")


if __name__ == "__main__":
    main()
