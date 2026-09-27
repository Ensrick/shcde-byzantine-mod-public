"""Derive a darker team-painted Hoplite from the approved 1.0-mask atlas source.

Only RGB beneath the finished red team mask changes. Masks, alpha, all render
metadata, and the approved Blender model/action sources remain byte-identical.
"""

import argparse
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image


TEAM_PAINT_FACTOR = 0.90
SCHEMA = "hoplite_darker_team_paint/1"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--file", choices=("body_pikeman", "body_pikeman_alert", "body_pikeman_rest",
                                           "body_pikeman_dig", "body_pikeman_jog"), default="body_pikeman")
    parser.add_argument("--expected-frames", type=int, default=1270)
    args = parser.parse_args()
    source, out = args.source.resolve(), args.out.resolve()
    if out.exists() or source == out or source in out.parents:
        raise SystemExit("output must be a new independent directory")
    source_manifest = source / "units" / "Hoplite" / args.file / "manifest.json"
    source_info = json.loads(source_manifest.read_text(encoding="utf-8"))
    if (source_info["teamMaskStrength"], source_info["spriteScale"], source_info["frames"]) != (1.0, 0.9, args.expected_frames):
        raise SystemExit("source is not the approved complete 1.0-mask, 0.9-scale candidate")
    groups = sorted((source / "frames").glob("*/frames.json"))
    if sum(len(json.loads(p.read_text(encoding="utf-8"))["frames"]) for p in groups) != args.expected_frames:
        raise SystemExit("source frame inventory differs")
    report = {
        "schema": SCHEMA,
        "source": str(source),
        "file": args.file,
        "source_atlas_manifest_sha256": digest(source_manifest),
        "team_paint_rgb_factor": TEAM_PAINT_FACTOR,
        "formula": "round(source_RGB * (1 - 0.10 * finished_mask_R / 255))",
        "team_mask_strength_for_pack": 1.0,
        "sprite_scale_for_pack": 0.9,
        "groups": {},
    }
    slots = set()
    changed_total = 0
    for source_doc in groups:
        group = source_doc.parent.name
        destination = out / "frames" / group
        destination.mkdir(parents=True)
        document = json.loads(source_doc.read_text(encoding="utf-8"))
        changed = 0
        for rec in document["frames"]:
            slot = rec["slot"]
            if not slot or slot in slots:
                raise ValueError(f"missing or repeated carrier slot: {slot}")
            slots.add(slot)
            color_path = source_doc.parent / rec["image"]
            mask_path = source_doc.parent / rec["mask"]
            color = np.asarray(Image.open(color_path).convert("RGBA"), dtype=np.uint8)
            mask = np.asarray(Image.open(mask_path).convert("RGBA"), dtype=np.uint8)
            if color.shape != mask.shape or not np.array_equal(color[:, :, 3], mask[:, :, 3]):
                raise ValueError(f"{group}/{rec['key']}: color/mask alignment differs")
            if np.any(mask[:, :, 0][color[:, :, 3] == 0]):
                raise ValueError(f"{group}/{rec['key']}: team paint leaks outside silhouette")
            strength = 1.0 - (1.0 - TEAM_PAINT_FACTOR) * mask[:, :, 0].astype(np.float64) / 255.0
            result = color.copy()
            result[:, :, :3] = np.rint(color[:, :, :3].astype(np.float64) * strength[:, :, None]).astype(np.uint8)
            changed += int(np.count_nonzero(np.any(result[:, :, :3] != color[:, :, :3], axis=2)))
            Image.fromarray(result, "RGBA").save(destination / rec["image"])
            shutil.copy2(mask_path, destination / rec["mask"])
        document["colour_postprocess_darker"] = {
            "schema": SCHEMA,
            "source_frames_json_sha256": digest(source_doc),
            "team_paint_rgb_factor": TEAM_PAINT_FACTOR,
        }
        output_doc = destination / "frames.json"
        output_doc.write_text(json.dumps(document, indent=1) + "\n", encoding="utf-8")
        clipping = source_doc.parent / "clipping.json"
        if clipping.exists():
            shutil.copy2(clipping, destination / "clipping.json")
        report["groups"][group] = {
            "frames": len(document["frames"]),
            "source_frames_json_sha256": digest(source_doc),
            "candidate_frames_json_sha256": digest(output_doc),
            "rgb_changed_pixels": changed,
        }
        changed_total += changed
        print(f"{group}: {len(document['frames'])} frames, {changed} darker RGB pixels")
    if len(slots) != args.expected_frames or not changed_total:
        raise ValueError("incomplete frame inventory or no darker team paint")
    report["frames"] = len(slots)
    report["rgb_changed_pixels"] = changed_total
    (out / "darker_manifest.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"CANDIDATE {out}: {len(slots)} frames; masks and alpha retained")


if __name__ == "__main__":
    main()
