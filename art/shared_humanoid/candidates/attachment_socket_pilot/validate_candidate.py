"""Reopen and audit the isolated spear socket across saved unit actions."""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


HERE = Path(__file__).resolve().parent
ART = HERE.parents[2]
EXPECTED = HERE / "Byzantine_Spear_PalmSocket_CANDIDATE.blend"
sys.path.insert(0, str(ART / "tools"))
sys.path.insert(0, str(ART / "hoplite" / "shared_spearman"))
import attachment_sockets as sockets  # noqa: E402
import semantic_rig  # noqa: E402


assert Path(bpy.data.filepath).resolve() == EXPECTED.resolve()
manifest = sockets.load_manifest(HERE / "attachment_frames.json")
anatomy = semantic_rig.load_anatomy_map()
rig = bpy.data.objects[anatomy["rig"]]
hand_name = anatomy["roles"]["right_hand"]["bone"]
spear = bpy.data.objects[manifest["prop_sockets"]["spear_main_grip"]["object"]]
arms = bpy.data.objects["Male_Peasant_Arms"]
body_entry = manifest["body_sockets"]["right_palm_shaft_grip"]
prop_entry = manifest["prop_sockets"]["spear_main_grip"]
assert spear.parent == rig and spear.parent_type == "BONE" and spear.parent_bone == hand_name
for name in ("SOCKET.RightPalm.ShaftGrip", "SOCKET.Spear.MainGrip",
             "LANDMARK.RightWrist.NOT_A_GRIP"):
    assert bpy.data.objects[name].hide_render
body_marker = bpy.data.objects["SOCKET.RightPalm.ShaftGrip"]
prop_marker = bpy.data.objects["SOCKET.Spear.MainGrip"]
wrist_marker = bpy.data.objects["LANDMARK.RightWrist.NOT_A_GRIP"]

scene = bpy.context.scene
keepout = manifest["keepout"]["right_wrist_region"]
shaft_radius = manifest["calibration"]["source_shaft_radius_m"]
grip_height = prop_entry["translation_m"][2]


def wrist_clearance():
    """Conservative 3D surface gap to proximal right-hand mesh.

    Include any face touching the wrist-side window. A negative result is a
    shaft/wrist surface overlap. This does not grade curled-finger overlap.
    """
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = arms.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        verts = [evaluated.matrix_world @ v.co for v in mesh.vertices]
        hand_inv = (rig.matrix_world @ rig.pose.bones[hand_name].matrix).inverted()
        local = [hand_inv @ v for v in verts]
        wrist_side = [p.y < keepout["hand_local_y_below_m"] for p in local]
        near_hand = [-0.11 < p.x < 0.05 and -0.075 < p.z < 0.08 for p in local]
        faces = [tuple(p.vertices) for p in mesh.polygons
                 if any(wrist_side[i] for i in p.vertices)
                 and any(near_hand[i] for i in p.vertices)]
        assert faces, "No proximal-hand faces selected"
        tree = BVHTree.FromPolygons(verts, faces)
        distances = []
        for i in range(49):
            z = grip_height - 0.060 + i * 0.0025
            point = spear.matrix_world @ Vector((0, 0, z))
            nearest = tree.find_nearest(point)
            assert nearest is not None
            distances.append(nearest[3] - shaft_radius)
        return min(distances)
    finally:
        evaluated.to_mesh_clear()


actions = {
    "Byzantine_Spear_Guard_Idle": (0, 60),
    "Byzantine_Walk_Carry": (0, 32),
    "Byzantine_Spear_Underarm_Thrust": (0, 36),
}
report = {"candidate": EXPECTED.name, "shaft_radius_m": shaft_radius,
          "actions": {}, "finger_overlap": "visually reviewed; some overlap allowed; not collision-clean"}
for action_name, (start, end) in actions.items():
    action = bpy.data.actions[action_name]
    rig.animation_data_create().action = action
    rig.animation_data.action_slot = action.slots[0]
    gaps = []
    positional_errors = []
    angular_errors = []
    marker_errors = []
    samples = [(frame, 0.0) for frame in range(start, end + 1)]
    samples += [(frame, 0.5) for frame in range(start, end)]
    for frame, subframe in samples:
        scene.frame_set(frame, subframe=subframe)
        bpy.context.view_layer.update()
        body = sockets.body_socket_world(rig, hand_name, body_entry)
        prop = sockets.prop_socket_world(spear, prop_entry)
        position, angle = sockets.frame_error(body, prop)
        positional_errors.append(position)
        angular_errors.append(angle)
        marker_errors.append(sockets.frame_error(body_marker.matrix_world, body)[0])
        marker_errors.append(sockets.frame_error(prop_marker.matrix_world, prop)[0])
        wrist = rig.matrix_world @ rig.pose.bones[hand_name].head
        marker_errors.append((wrist_marker.matrix_world.translation - wrist).length)
        gaps.append((frame + subframe, wrist_clearance()))
    report["actions"][action_name] = {
        "frames": [start, end],
        "sample_count_including_half_frames": len(samples),
        "min_wrist_surface_clearance_m": min(gap for _, gap in gaps),
        "min_clearance_frame": min(gaps, key=lambda pair: pair[1])[0],
        "max_socket_position_error_m": max(positional_errors),
        "max_socket_angle_error_deg": max(angular_errors),
        "max_scene_marker_error_m": max(marker_errors),
    }
    print("ACTION", action_name, report["actions"][action_name])
    assert max(positional_errors) < 1e-5
    assert max(angular_errors) < 0.01
    assert max(marker_errors) < 1e-5
    assert min(gap for _, gap in gaps) > 0.002, f"Shaft too close to wrist during {action_name}"

# Negative control: the original wrist-based placement must fail this same
# gate. Restore the candidate transform immediately; neither scene is saved.
rig.animation_data.action = None
scene.frame_set(manifest["calibration"]["standing_frame"])
bpy.context.view_layer.update()
candidate_world = spear.matrix_world.copy()
delta = Vector(manifest["calibration"]["visual_world_delta_m"])
spear.matrix_world = Matrix.Translation(-delta) @ candidate_world
bpy.context.view_layer.update()
report["original_wrist_placement_clearance_m"] = wrist_clearance()
assert report["original_wrist_placement_clearance_m"] < -0.005
spear.matrix_world = candidate_world
bpy.context.view_layer.update()

path = HERE / "validation.json"
path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print("WROTE", path)
