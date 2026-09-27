"""Merge rendered B4 attack frames into the darker, approved Hoplite finish.

Run after the B4 melee-only render and finish. Unchanged groups are copied
byte-for-byte; the three attack groups receive the same Archer shield and
darkened team-paint finish as the currently approved main atlas. This stages
an isolated complete frame set; it never edits an installed game file.
"""

import argparse
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image


MELEE = {"melee_level", "melee_up", "melee_down"}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", type=Path, required=True,
                    help="Hoplite darker-colour candidate root, containing frames/")
    ap.add_argument("--render", type=Path, required=True,
                    help="isolated B4 melee render root, containing raw/ and frames/")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    base, render, out = (p.resolve() for p in (args.baseline, args.render, args.out))
    if out.exists() or out == base or base in out.parents or out == render or render in out.parents:
        raise SystemExit("output must be new and separate from all sources")
    baseline_groups = {p.parent.name: p for p in (base / "frames").glob("*/frames.json")}
    render_groups = {p.parent.name: p for p in (render / "frames").glob("*/frames.json")}
    if set(baseline_groups) != {"celebrate", "death_back", "death_back_arrow", "death_forward",
                                "dig", "idle", "melee_down", "melee_level", "melee_up", "sit",
                                "walk", "walk_x"} or set(render_groups) != MELEE:
        raise SystemExit("source group inventory is incomplete")
    out.mkdir(parents=True)
    report = {"schema": "hoplite_b4_melee_reach_darker_finish/1", "baseline_manifest_sha256":
              sha(base / "units/Hoplite/body_pikeman/manifest.json"), "groups": {}}
    slots = set()
    for group, baseline_doc in baseline_groups.items():
        dest = out / "frames" / group
        shutil.copytree(baseline_doc.parent, dest)
        doc = json.loads((dest / "frames.json").read_text(encoding="utf-8"))
        if group not in MELEE:
            report["groups"][group] = {"frames": len(doc["frames"]), "kind": "byte_identical_baseline",
                                       "framesJsonSha256": sha(dest / "frames.json")}
        else:
            source_doc = render_groups[group]
            new_doc = json.loads(source_doc.read_text(encoding="utf-8"))
            if len(doc["frames"]) != 64 or len(new_doc["frames"]) != 8:
                raise SystemExit(f"{group}: expected 64 baseline frames and 8 revised phase-4 frames")
            by_key = {rec["key"]: i for i, rec in enumerate(doc["frames"])}
            changed = 0
            for rec in new_doc["frames"]:
                if rec["phase"] != 4 or rec["key"] not in by_key:
                    raise SystemExit(f"{group}: non-phase-4 replacement or unknown key {rec['key']}")
                color = np.asarray(Image.open(source_doc.parent / rec["image"]).convert("RGBA"), dtype=np.uint8)
                mask = np.asarray(Image.open(source_doc.parent / rec["mask"]).convert("RGBA"), dtype=np.uint8)
                raw = np.asarray(Image.open(render / "raw" / group / rec["raw_mask"]).convert("RGBA"), dtype=np.uint8)
                if color.shape != mask.shape or color.shape != raw.shape or not np.array_equal(color[:, :, 3], mask[:, :, 3]):
                    raise SystemExit(f"{group}/{rec['key']}: render and mask disagree")
                shield = (raw[:, :, 1].astype(np.float64) / 255.0) * (mask[:, :, 0].astype(np.float64) / 255.0)
                output = color.copy()
                output[:, :, :3] = np.rint(color[:, :, :3].astype(np.float64) *
                                           (1.0 - 0.36 * shield[:, :, None])).astype(np.uint8)
                output[:, :, :3] = np.rint(output[:, :, :3].astype(np.float64) *
                                           (1.0 - 0.10 * mask[:, :, 0:1].astype(np.float64) / 255.0)).astype(np.uint8)
                changed += int(np.count_nonzero(np.any(output[:, :, :3] != color[:, :, :3], axis=2)))
                Image.fromarray(output, "RGBA").save(dest / rec["image"])
                shutil.copy2(source_doc.parent / rec["mask"], dest / rec["mask"])
                doc["frames"][by_key[rec["key"]]] = rec
            doc["colour_postprocess"] = {"shield_rgb_factor": 0.64, "team_paint_rgb_factor": 0.90,
                                          "source_frames_json_sha256": sha(source_doc)}
            (dest / "frames.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
            report["groups"][group] = {"frames": len(doc["frames"]), "kind": "B4_phase4_reach",
                                       "replaced": len(new_doc["frames"]),
                                       "sourceFramesJsonSha256": sha(source_doc), "changedRgbPixels": changed}
        for rec in doc["frames"]:
            if not rec.get("slot") or rec["slot"] in slots:
                raise SystemExit(f"duplicate/empty slot in {group}: {rec.get('slot')}")
            slots.add(rec["slot"])
    if len(slots) != 1270 or sum(report["groups"][g]["replaced"] for g in MELEE) != 24:
        raise SystemExit("full carrier slot inventory or attack blocks missing")
    report["frames"] = len(slots)
    (out / "merge_manifest.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Staged {len(slots)} frames: 24 B4 phase-4 attacks, 1246 byte-identical approved frames")


if __name__ == "__main__":
    main()
