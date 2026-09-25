"""Strict grasp preflight; known V1 candidate is expected to fail this gate."""

import json
import sys
from pathlib import Path

import bpy


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
import grip_quality  # noqa: E402


assert Path(bpy.data.filepath).resolve() == (HERE / "Byzantine_Spear_PalmSocket_CANDIDATE.blend").resolve()
rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
arms = bpy.data.objects["Male_Peasant_Arms"]
spear = bpy.data.objects["Byzantine_Right_Hand_Spear"]
bpy.context.scene.frame_set(16)
bpy.context.view_layer.update()
report = grip_quality.check_grip(rig, arms, spear, 0.0165)
path = HERE / "grasp_quality.json"
path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print("GRASP_REPORT", path)
print("KNUCKLE_ANGLE_DEG", report["knuckle_axis_error_deg"])
for name, result in report["finger_intrusion"].items():
    print("FINGER", name, result)
assert report["passes_numeric_grip_gate"], "Grasp rejected: align knuckles and clear fingers"
