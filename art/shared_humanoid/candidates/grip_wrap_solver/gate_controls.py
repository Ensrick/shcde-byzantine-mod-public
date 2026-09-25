"""Run Sol's overlap gate and the enclosure gate on an existing (read-only) grip scene.

The scene is never saved. Pass a label after "--"; the result goes to
<out-dir>/<label>.json (default controls/). From the repo root, for each
rejected placement:

    blender --background -t 2 --factory-startup --python-exit-code 1 <blend> \
        --python art/shared_humanoid/candidates/grip_wrap_solver/gate_controls.py -- <label> \
        [--rig NAME --arms NAME --spear NAME --side r --frame 16 --out-dir DIR]

Labels used in README.md: approved_wrist_placement (shared_spearman.blend),
palm_socket_pilot and sol_aligned_knuckles.
"""

import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
ART = HERE.parents[2]
sys.path.insert(0, str(ART / "tools"))
import anim_cookbook as ac  # noqa: E402
import grip_enclosure  # noqa: E402
import grip_quality  # noqa: E402

parser = argparse.ArgumentParser(prog="gate_controls.py")
parser.add_argument("label")
parser.add_argument("--rig", default="Shared_Humanoid_CC0_Rig")
parser.add_argument("--arms", default="Male_Peasant_Arms")
parser.add_argument("--spear", default="Byzantine_Right_Hand_Spear")
parser.add_argument("--side", default="r", choices=("r", "l"))
parser.add_argument("--frame", type=int, default=16)
parser.add_argument("--out-dir", default=str(HERE / "controls"))
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
label = args.label
scene = bpy.context.scene
scene.frame_set(args.frame)
bpy.context.view_layer.update()
rig = bpy.data.objects[args.rig]
arms = bpy.data.objects[args.arms]
spear = bpy.data.objects[args.spear]
action = rig.animation_data.action.name if rig.animation_data and rig.animation_data.action else None

sol = grip_quality.check_grip(rig, arms, spear, 0.0165, side=args.side)
enclosure = grip_enclosure.check_enclosure(rig, arms, spear, side=args.side)


def local_coords():
    evaluated = arms.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    co = np.empty(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", co)
    evaluated.to_mesh_clear()
    return co.reshape(-1, 3)


posed = local_coords()
rig.data.pose_position = "REST"
bpy.context.view_layer.update()
rest = local_coords()
rig.data.pose_position = "POSE"
bpy.context.view_layer.update()
blend = Path(bpy.data.filepath).resolve()
try:
    blend_name = blend.relative_to(ART.parent).as_posix()
except ValueError:
    blend_name = str(blend)
report = {
    "label": label,
    "blend": blend_name,
    "frame": scene.frame_current,
    "rig_action": action,
    "sol_overlap_gate_pass": sol["passes_numeric_grip_gate"],
    "enclosure_gate_pass": enclosure["passes_enclosure_gate"],
    "sol_grip_quality": sol,
    "enclosure": enclosure,
    "fist_strain_vs_rest_info": grip_enclosure.edge_strain(arms, rest, posed, args.side),
    "spear_triangle_intersections_info": {
        obj.name: ac.overlap_pairs(spear, obj) for obj in scene.objects
        if obj.type == "MESH" and obj is not spear and not obj.hide_render},
}
out = Path(args.out_dir) / f"{label}.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, indent=2, default=float) + "\n", encoding="utf8")
print("CONTROL", label, "action", action)
print("SOL_GATE", sol["passes_numeric_grip_gate"], "knuckle", round(sol["knuckle_axis_error_deg"], 2))
for line in grip_enclosure.summary_lines(enclosure):
    print(line)
print("SPEAR_INTERSECTIONS", {k: v for k, v in report["spear_triangle_intersections_info"].items() if v})
print("WROTE", out)
