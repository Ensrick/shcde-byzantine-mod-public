"""Prove a newly imported, unparented prop follows the one-call socket API."""

import copy
import sys
from pathlib import Path

import bpy


HERE = Path(__file__).resolve().parent
ART = HERE.parents[2]
sys.path.insert(0, str(ART / "tools"))
sys.path.insert(0, str(ART / "hoplite" / "shared_spearman"))
import attachment_sockets as sockets  # noqa: E402
import semantic_rig  # noqa: E402


manifest = sockets.load_manifest(HERE / "attachment_frames.json")
anatomy = semantic_rig.load_anatomy_map()
rig = bpy.data.objects[anatomy["rig"]]
source = bpy.data.objects["Byzantine_Right_Hand_Spear"]
fresh = source.copy()
fresh.name = "TEST_Imported_Unparented_Spear"
bpy.context.scene.collection.objects.link(fresh)
fresh.parent = None
fresh.matrix_world = source.matrix_world.copy()
assert fresh.parent is None
manifest = copy.deepcopy(manifest)
manifest["prop_sockets"]["spear_main_grip"]["object"] = fresh.name
body = manifest["body_sockets"]["right_palm_shaft_grip"]
prop = manifest["prop_sockets"]["spear_main_grip"]

sockets.align_by_names(
    rig, fresh, manifest, anatomy, "right_palm_shaft_grip", "spear_main_grip")
assert fresh.parent == rig and fresh.parent_type == "BONE" and fresh.parent_bone == "hand_r"
action = bpy.data.actions["Byzantine_Walk_Carry"]
rig.animation_data_create().action = action
rig.animation_data.action_slot = action.slots[0]
for frame in (0, 8, 16, 24, 32):
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    expected = sockets.body_socket_world(rig, "hand_r", body)
    actual = sockets.prop_socket_world(fresh, prop)
    distance, degrees = sockets.frame_error(expected, actual)
    assert distance < 1e-5 and degrees < 0.01, (frame, distance, degrees)
    print("FRESH_PROP_FRAME", frame, "socket_error_m", distance)
print("FRESH_PROP_ONE_CALL_PASS")
