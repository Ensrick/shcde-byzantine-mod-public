"""Recover save/key metadata only after R's post-save report path failure.

This opens the saved native read-only. It does not replay fitting, save a scene,
or replace the sole independent physical/geometry inspection.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy

H = Path(__file__).resolve().parent
ROOT = H.parents[3]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pin(path):
    path = Path(path).resolve()
    return {"path": path.relative_to(ROOT).as_posix(), "sha256": sha(path)}


p = argparse.ArgumentParser()
p.add_argument("--scene", required=True)
p.add_argument("--recipe-json", required=True)
p.add_argument("--out", required=True)
a = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
scene_path, recipe_path, out_path = [Path(x).resolve() for x in (a.scene, a.recipe_json, a.out)]
if out_path.exists():
    raise ValueError("Fresh receipt path required")
R = json.loads(recipe_path.read_text(encoding="utf-8-sig"))
native_pin, recipe_pin = pin(scene_path), pin(recipe_path)
bpy.ops.wm.open_mainfile(filepath=str(scene_path))
scene = bpy.context.scene
expected_count = round(R["duration"] * R["fps"] * 2) + 1
expected_times = [1 + j / 2 for j in range(expected_count)]
checks = {
    "bound_recipe_hash_matches": scene.get("hoplite_motion_recipe_sha256") == recipe_pin["sha256"],
    "complete_scope_marker": scene.get("hoplite_motion_scope") == "complete",
    "author_pending_marker": scene.get("hoplite_motion_status") == "COMPLETE_REVIEW_CANDIDATE_AUTHOR_PENDING",
    "native_frame_range_matches": scene.frame_start == 1 and scene.frame_end == round(R["duration"] * R["fps"]) + 1,
    "native_fps_matches": scene.render.fps == R["fps"] and scene.render.fps_base == 1,
}
actions = {}
for name in ("Shared_Humanoid_CC0_Rig", "B3_Shovel", "Byzantine_Left_Forearm_Shield", "B3_Soil_Lump"):
    obj = bpy.data.objects[name]
    action = obj.animation_data.action if obj.animation_data else None
    curves = list(action.fcurves) if action else []
    counts = sorted({len(c.keyframe_points) for c in curves})
    exact_times = bool(curves) and all(
        len(c.keyframe_points) == expected_count
        and all(abs(k.co.x - t) <= 1e-6 for k, t in zip(c.keyframe_points, expected_times))
        for c in curves
    )
    linear = bool(curves) and all(k.interpolation == "LINEAR" for c in curves for k in c.keyframe_points)
    checks[name + "_all_half_frame_keys"] = exact_times
    checks[name + "_linear_keys"] = linear
    actions[name] = {
        "action": action.name if action else None,
        "curve_count": len(curves),
        "key_counts": counts,
        "all_exact_half_frame_times": exact_times,
        "all_linear": linear,
    }
if not all(checks.values()):
    raise ValueError("Saved metadata/key coverage mismatch: " + repr(checks))
archive = H / "reference/build_cycle_r_postsave_metadata_error.py"
log = H / "out/build_r.log"
report = {
    "schema": 1,
    "scope": "POST_SAVE_METADATA_RECOVERY_ONLY_NO_POSE_REPLAY",
    "status": "SAVED_COMPLETE_CANDIDATE_AUTHOR_PENDING",
    "approval": False,
    "installed": False,
    "inputs": {
        "saved_native": native_pin,
        "recipe": recipe_pin,
        "executed_builder_preserved": pin(archive),
        "raw_log_preserved": pin(log),
        "path_corrected_builder": pin(H / "build_cycle.py"),
        "recovery_script": pin(__file__),
    },
    "failure": {
        "stage": "AFTER_NATIVE_SAVE_BEFORE_BUILD_REPORT_WRITE",
        "error": "ValueError: relative output path could not be made relative to absolute repository ROOT",
        "original_build_report_written": False,
        "original_in_memory_fit_rows_unavailable": True,
        "path_fix": "Resolve recipe/output paths before metadata relative_to(ROOT); no motion/controller/recipe/native change",
    },
    "saved_timeline": {
        "fps": scene.render.fps,
        "frame_start": scene.frame_start,
        "frame_end": scene.frame_end,
        "duration_s": R["duration"],
        "native_half_frame_key_count": expected_count,
        "action_name": R["action_name"],
        "phase_times": R["phase_times"],
    },
    "metadata_checks": checks,
    "metadata_checks_passed": True,
    "actions": actions,
    "verification_scope": "Key coverage and saved recipe/status binding only. Independent saved mechanics and actual surfaces are separate receipts.",
}
out_path.parent.mkdir(parents=True, exist_ok=True)
out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
if sha(scene_path) != native_pin["sha256"] or sha(recipe_path) != recipe_pin["sha256"]:
    raise ValueError("Frozen native/recipe bytes changed during read-only extraction")
print("R38_RECOVERED_BUILD_METADATA", pin(out_path), flush=True)
