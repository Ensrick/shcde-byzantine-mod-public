"""Assemble the approved Hoplite main action inventory with helmet-only renders.

The 1,270-frame carrier contains B3 core art, the approved small-arrow B4
death, and exactly 24 B4 phase-4 spear-reach frames. Each input is a guarded
full-scene Cycles border render composited onto its exact-pose baseline raw
frame. This script only stages an isolated candidate; it never installs art.

Run before finish_sprites.py, then apply the approved Archer-colour shield
correction to **all** finished frames before the 0.90 team-paint pass. This
matches both the 1,246 B3 frames and the 24 B4 reach frames in the baseline.
"""

import argparse
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[5]
FAST = ROOT / "runtime/preview/out/hoplite_steel42_fast"
STAGE = ROOT / "runtime/preview/out/hoplite_steel42_full/main"
BASELINE = ROOT / "runtime/preview/out/hoplite_b4_reach_darker_candidate"
CORE = ("celebrate", "death_back", "death_forward", "dig", "idle", "sit", "walk", "walk_x")
MELEE = ("melee_down", "melee_level", "melee_up")
ARROW = "death_back_arrow"
COUNTS = {"celebrate": 64, "death_back": 192, "death_forward": 192,
          "dig": 120, "idle": 30, "sit": 32, "walk": 128, "walk_x": 128,
          "melee_down": 64, "melee_level": 64, "melee_up": 64,
          "death_back_arrow": 192}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def doc(path):
    return json.loads(path.read_text(encoding="utf-8"))


def frame_index(path):
    return {x["key"]: x for x in doc(path)["frames"]}


def source(group):
    if group in CORE:
        return FAST / "main_core_merged/raw" / group
    if group in MELEE:
        return FAST / "main_melee_merged/raw" / group
    assert group == ARROW
    return FAST / "main_arrow_merged/raw" / group


def check_audits():
    for stage, count in (("main_core_merged", sum(COUNTS[g] for g in CORE)),
                         ("main_melee_merged", 192),
                         ("main_melee_b4_reach_pad90", 24),
                         ("main_arrow_merged", 192)):
        path = FAST / stage / "helmet_border_audit.json"
        audit = doc(path)
        assert audit["framesExpected"] == audit["framesPassed"] == count, (stage, audit)
        assert not audit["failures"], (stage, audit["failures"][:3])


def overlay(target_dir, source_dir, revision, *, allowed_phases):
    baseline = doc(target_dir / "frames.json")
    for field in ("camera", "shadow", "mask"):
        assert revision[field] == baseline[field], (target_dir.name, field)
    index = {f["key"]: i for i, f in enumerate(baseline["frames"])}
    replaced = []
    for f in revision["frames"]:
        key = f["key"]
        assert f["phase"] in allowed_phases and key in index, key
        assert f["slot"] == baseline["frames"][index[key]]["slot"], key
        for name in (f["image"], f["raw_mask"], f["shadow"]):
            shutil.copy2(source_dir / name, target_dir / name)
        with np.load(source_dir / f["shadow"]) as shadow:
            topology = str(shadow["topology"].item())
        assert Path(topology).name == topology
        shutil.copy2(source_dir / topology, target_dir / topology)
        baseline["frames"][index[key]] = f
        replaced.append(key)
    (target_dir / "frames.json").write_text(json.dumps(baseline, indent=1) + "\n",
                                             encoding="utf-8")
    return replaced


def assemble():
    check_audits()
    raw = STAGE / "raw"
    assert not raw.exists(), f"refusing to overwrite {raw}"
    report = {"schema": "hoplite_steel_main_raw/1", "groups": {}}
    for group, expected in COUNTS.items():
        src = source(group)
        manifest = src / "frames.json"
        assert manifest.is_file(), manifest
        assert len(doc(manifest)["frames"]) == expected, group
        shutil.copytree(src, raw / group)
        report["groups"][group] = {"frames": expected, "source": str(src),
                                    "framesJsonSha256": sha(manifest)}
    reach = FAST / "main_melee_b4_reach_pad90/raw"
    replaced = []
    for group in MELEE:
        source_dir = reach / group
        revision = doc(source_dir / "frames.json")
        assert len(revision["frames"]) == 8, group
        target_dir = raw / group
        replaced.extend(overlay(target_dir, source_dir, revision, allowed_phases={4}))
    assert len(replaced) == 24 and len(set(replaced)) == 24
    approved = {x["key"]: x["slot"] for p in (BASELINE / "frames").glob("*/frames.json")
                for x in doc(p)["frames"]}
    actual = {x["key"]: x["slot"] for p in raw.glob("*/frames.json")
              for x in doc(p)["frames"]}
    assert len(actual) == 1270 and actual == approved, "approved main keys/slots changed"
    report["frames"] = len(actual)
    report["b4ReachKeys"] = sorted(replaced)
    STAGE.mkdir(parents=True, exist_ok=True)
    (STAGE / "steel_main_assembly.json").write_text(json.dumps(report, indent=2) + "\n",
                                                    encoding="utf-8")
    print("ASSEMBLED", len(actual), "raw frames, 24 approved B4 reach replacements")


if __name__ == "__main__":
    assemble()
