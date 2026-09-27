"""Audit every changed pixel in the isolated darker Hoplite atlas source."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image


SCHEMA = "hoplite_darker_team_paint/1"
FACTOR = 0.90


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def rgba(path: Path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGBA"), dtype=np.uint8)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--file", choices=("body_pikeman", "body_pikeman_alert", "body_pikeman_rest",
                                           "body_pikeman_dig", "body_pikeman_jog"), default="body_pikeman")
    args = parser.parse_args()
    source, candidate = args.source.resolve(), args.candidate.resolve()
    report = json.loads((candidate / "darker_manifest.json").read_text(encoding="utf-8"))
    source_manifest = source / "units" / "Hoplite" / args.file / "manifest.json"
    if report["schema"] != SCHEMA or report["team_paint_rgb_factor"] != FACTOR or report.get("file", "body_pikeman") != args.file:
        raise ValueError("candidate recipe differs")
    if report["source_atlas_manifest_sha256"] != digest(source_manifest):
        raise ValueError("source atlas manifest differs")
    groups = sorted((source / "frames").glob("*/frames.json"))
    if set(report["groups"]) != {p.parent.name for p in groups}:
        raise ValueError("group inventory differs")
    slots = set()
    total = 0
    for source_doc in groups:
        group = source_doc.parent.name
        output_dir = candidate / "frames" / group
        base_doc = json.loads(source_doc.read_text(encoding="utf-8"))
        output_doc = output_dir / "frames.json"
        new_doc = json.loads(output_doc.read_text(encoding="utf-8"))
        postprocess = new_doc.pop("colour_postprocess_darker")
        if new_doc != base_doc or postprocess != {
            "schema": SCHEMA,
            "source_frames_json_sha256": digest(source_doc),
            "team_paint_rgb_factor": FACTOR,
        }:
            raise ValueError(f"{group}: source animation metadata differs")
        info = report["groups"][group]
        if (info["frames"] != len(base_doc["frames"]) or
                info["source_frames_json_sha256"] != digest(source_doc) or
                info["candidate_frames_json_sha256"] != digest(output_doc)):
            raise ValueError(f"{group}: manifest counts or hashes differ")
        base_clipping = source_doc.parent / "clipping.json"
        if base_clipping.exists() and digest(base_clipping) != digest(output_dir / "clipping.json"):
            raise ValueError(f"{group}: clipping audit changed")
        changed = 0
        for rec in base_doc["frames"]:
            if rec["slot"] in slots:
                raise ValueError(f"duplicate carrier slot: {rec['slot']}")
            slots.add(rec["slot"])
            base = rgba(source_doc.parent / rec["image"])
            result = rgba(output_dir / rec["image"])
            mask_path = source_doc.parent / rec["mask"]
            if digest(mask_path) != digest(output_dir / rec["mask"]):
                raise ValueError(f"{group}/{rec['key']}: mask changed")
            mask = rgba(mask_path)
            if base.shape != result.shape or base.shape != mask.shape:
                raise ValueError(f"{group}/{rec['key']}: dimensions changed")
            if not np.array_equal(base[:, :, 3], result[:, :, 3]):
                raise ValueError(f"{group}/{rec['key']}: silhouette or shadow changed")
            multiplier = 1.0 - (1.0 - FACTOR) * mask[:, :, 0].astype(np.float64) / 255.0
            expected = np.rint(base[:, :, :3].astype(np.float64) * multiplier[:, :, None]).astype(np.uint8)
            if not np.array_equal(result[:, :, :3], expected):
                raise ValueError(f"{group}/{rec['key']}: RGB differs from team-only formula")
            if np.any(base[:, :, :3][mask[:, :, 0] == 0] != result[:, :, :3][mask[:, :, 0] == 0]):
                raise ValueError(f"{group}/{rec['key']}: non-team RGB changed")
            changed += int(np.count_nonzero(np.any(base[:, :, :3] != result[:, :, :3], axis=2)))
        if changed != info["rgb_changed_pixels"]:
            raise ValueError(f"{group}: changed-pixel count differs")
        total += changed
        print(f"PASS {group}: {len(base_doc['frames'])} frames, {changed} darker team pixels")
    if len(slots) != report["frames"] or total != report["rgb_changed_pixels"]:
        raise ValueError("total slot or pixel count differs")
    print(f"PASS {len(slots)} unique slots, {total} team RGB pixels; other RGB, alpha, masks, and metadata unchanged")


if __name__ == "__main__":
    main()
