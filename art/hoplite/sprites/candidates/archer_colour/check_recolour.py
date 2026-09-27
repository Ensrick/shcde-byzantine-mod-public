"""Independent per-pixel audit of the isolated Archer-matched Hoplite finish."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def rgba(path: Path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGBA"), dtype=np.uint8)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--expected-frames", type=int, default=1270)
    args = parser.parse_args()
    source, candidate = args.source.resolve(), args.candidate.resolve()
    overview = json.loads((candidate / "recolour_manifest.json").read_text(encoding="utf-8"))
    if overview["schema"] != "hoplite_archer_colour_finish/1" or overview["shield_rgb_factor"] != 0.64:
        raise ValueError("correction recipe differs")
    groups = sorted((source / "frames").glob("*/frames.json"))
    if set(overview["groups"]) != {p.parent.name for p in groups}:
        raise ValueError("group inventory differs")
    slots = set()
    total_changed = 0
    for source_doc in groups:
        group = source_doc.parent.name
        dest = candidate / "frames" / group
        original = json.loads(source_doc.read_text(encoding="utf-8"))
        derived = json.loads((dest / "frames.json").read_text(encoding="utf-8"))
        correction = derived.pop("colour_postprocess")
        if derived != original or correction["source_frames_json_sha256"] != digest(source_doc):
            raise ValueError(f"{group}: geometry, action, or render metadata differs")
        if overview["groups"][group]["source_frames_json_sha256"] != digest(source_doc):
            raise ValueError(f"{group}: source hash differs")
        if overview["groups"][group]["candidate_frames_json_sha256"] != digest(dest / "frames.json"):
            raise ValueError(f"{group}: candidate hash differs")
        if digest(dest / "clipping.json") != digest(source_doc.parent / "clipping.json"):
            raise ValueError(f"{group}: clipping audit differs")
        changed = 0
        coverage = 0
        for rec in original["frames"]:
            if rec["slot"] in slots:
                raise ValueError(f"duplicate native carrier slot: {rec['slot']}")
            slots.add(rec["slot"])
            base = rgba(source_doc.parent / rec["image"])
            result = rgba(dest / rec["image"])
            old_mask = rgba(source_doc.parent / rec["mask"])
            new_mask = rgba(dest / rec["mask"])
            shield_raw = rgba(source / "raw" / group / rec["raw_mask"])
            if not (base.shape == result.shape == old_mask.shape == new_mask.shape == shield_raw.shape):
                raise ValueError(f"{group}/{rec['key']}: dimensions differ")
            if not np.array_equal(old_mask, new_mask):
                raise ValueError(f"{group}/{rec['key']}: a team/cutaway/alpha mask pixel changed")
            if not np.array_equal(base[:, :, 3], result[:, :, 3]):
                raise ValueError(f"{group}/{rec['key']}: silhouette or shadow alpha changed")
            # Raw green identifies the shield paint; finished red is its team-tinted surface.
            shield = shield_raw[:, :, 1].astype(np.float64) * old_mask[:, :, 0].astype(np.float64)
            multiplier = 1.0 - 0.36 * shield / (255.0 * 255.0)
            expected = np.rint(base[:, :, :3].astype(np.float64) * multiplier[:, :, None]).astype(np.uint8)
            if not np.array_equal(result[:, :, :3], expected):
                raise ValueError(f"{group}/{rec['key']}: RGB differs from exact shield-only formula")
            if np.any(base[:, :, :3][shield == 0] != result[:, :, :3][shield == 0]):
                raise ValueError(f"{group}/{rec['key']}: non-shield art changed")
            changed += int(np.count_nonzero(np.any(base[:, :, :3] != result[:, :, :3], axis=2)))
            coverage += int(np.count_nonzero(shield))
        info = overview["groups"][group]
        if (info["frames"], info["rgb_changed_pixels"], info["shield_coverage_pixels"]) != (
                len(original["frames"]), changed, coverage):
            raise ValueError(f"{group}: correction counts differ")
        total_changed += changed
        print(f"PASS {group}: {len(original['frames'])} frames, {changed} shield RGB pixels changed")
    if len(slots) != args.expected_frames or overview["frames"] != len(slots):
        raise ValueError("incomplete carrier slot inventory")
    if total_changed != overview["rgb_changed_pixels"]:
        raise ValueError("total changed-pixel count differs")
    print(f"PASS exact-source correction: {len(slots)} unique slots, {total_changed} shield RGB pixels, "
          "all other RGB and all alpha/masks/metadata unchanged")


if __name__ == "__main__":
    main()
