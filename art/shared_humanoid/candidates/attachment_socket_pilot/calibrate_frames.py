"""One-time, reproducible calibration of the visually selected palm socket.

Run against the approved shared_spearman.blend. This reads its standing pose and
writes only this pilot's JSON manifest; it does not save or alter the blend.
"""

import json
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


HERE = Path(__file__).resolve().parent
scene = bpy.context.scene
scene.frame_set(16)
bpy.context.view_layer.update()
rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
spear = bpy.data.objects["Byzantine_Right_Hand_Spear"]
hand = rig.pose.bones["hand_r"]
assert spear.parent == rig and spear.parent_bone == "hand_r"

# Four-view placement sweep selected palm_final: its shaft is distal to the
# wrist, behind the curled fingers, with limited overlap accepted by author.
# The world delta is used only here to CALIBRATE a persistent bone-local frame.
calibration_delta = Vector((0.011, -0.061, -0.006))
selected_prop_world = Matrix.Translation(calibration_delta) @ spear.matrix_world
shaft_grip_local = Matrix.Translation((0, 0, spear["grip_height_from_butt_m"]))
selected_grip_world = selected_prop_world @ shaft_grip_local
bone_world = rig.matrix_world @ hand.matrix
body_grip_local = bone_world.inverted() @ selected_grip_world


def frame(matrix):
    q = matrix.to_quaternion().normalized()
    return {
        "translation_m": [round(float(x), 9) for x in matrix.translation],
        "rotation_wxyz": [round(float(x), 9) for x in q],
    }


manifest = {
    "schema_version": 1,
    "status": "isolated candidate; static grip only; not approved for production",
    "units": "meters",
    "quaternion_order": "wxyz",
    "body_sockets": {
        "right_palm_shaft_grip": {
            "bone_role": "right_hand",
            "description": "Centerline of a vertical 33 mm spear shaft, inside the original curled right fingers. Use for spear-like props; never use the wrist joint as a grip.",
            **frame(body_grip_local),
        },
    },
    "body_landmarks": {
        "right_wrist_joint": {
            "bone_role": "right_hand",
            "point_bone_local_m": [0, 0, 0],
            "description": "The hand_r bone head is the wrist. This is an anatomical marker, not an attachment socket.",
        },
    },
    "prop_sockets": {
        "spear_main_grip": {
            "object": "Byzantine_Right_Hand_Spear",
            "description": "Spear shaft centerline 0.985 m above butt; +Z runs toward the tip. Shaft radius at hand is 0.0165 m.",
            **frame(shaft_grip_local),
        },
    },
    "keepout": {
        "right_wrist_region": {
            "bone_role": "right_hand",
            "hand_local_y_below_m": 0.065,
            "description": "Proximal hand and wrist surface; the spear shaft must not intersect this region. Curled-finger overlap is separately inspected.",
        },
    },
    "calibration": {
        "source_blend": "art/hoplite/shared_spearman/shared_spearman.blend",
        "standing_frame": 16,
        "visual_candidate": "palm_final",
        "visual_world_delta_m": list(calibration_delta),
        "source_shaft_radius_m": 0.0165,
    },
}
path = HERE / "attachment_frames.json"
path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
print("WROTE", path)
print("HAND_LOCAL_PALM_SOCKET", manifest["body_sockets"]["right_palm_shaft_grip"])
