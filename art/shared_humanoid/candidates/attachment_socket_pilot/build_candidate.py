"""Create an isolated palm-socket spear candidate from the approved spearman."""

import sys
from pathlib import Path

import bpy


HERE = Path(__file__).resolve().parent
REPO_ART = HERE.parents[2]
SOURCE = REPO_ART / "hoplite" / "shared_spearman" / "shared_spearman.blend"
OUTPUT = HERE / "Byzantine_Spear_PalmSocket_CANDIDATE.blend"
sys.path.insert(0, str(REPO_ART / "tools"))
sys.path.insert(0, str(REPO_ART / "hoplite" / "shared_spearman"))
import attachment_sockets as sockets  # noqa: E402
import semantic_rig  # noqa: E402


assert Path(bpy.data.filepath).resolve() == SOURCE.resolve(), bpy.data.filepath
manifest = sockets.load_manifest(HERE / "attachment_frames.json")
anatomy = semantic_rig.load_anatomy_map()
rig = bpy.data.objects[anatomy["rig"]]
spear = bpy.data.objects[manifest["prop_sockets"]["spear_main_grip"]["object"]]
body_entry = manifest["body_sockets"]["right_palm_shaft_grip"]
prop_entry = manifest["prop_sockets"]["spear_main_grip"]
hand_name = anatomy["roles"][body_entry["bone_role"]]["bone"]
assert hand_name == "hand_r"
assert spear.parent == rig and spear.parent_type == "BONE" and spear.parent_bone == hand_name
bpy.context.scene.frame_set(16)
bpy.context.view_layer.update()

target = sockets.align_by_names(
    rig, spear, manifest, anatomy, "right_palm_shaft_grip", "spear_main_grip")
actual = sockets.prop_socket_world(spear, prop_entry)
distance, degrees = sockets.frame_error(target, actual)
assert distance < 1e-6 and degrees < 1e-3, (distance, degrees)

collection = bpy.data.collections.new("ATTACHMENT FRAMES — candidate")
bpy.context.scene.collection.children.link(collection)
body_marker = sockets.add_body_marker(
    collection, "SOCKET.RightPalm.ShaftGrip", rig, hand_name, body_entry)
prop_marker = sockets.add_prop_marker(
    collection, "SOCKET.Spear.MainGrip", spear, prop_entry)
wrist_entry = {
    "translation_m": [0, 0, 0],
    "rotation_wxyz": [1, 0, 0, 0],
    "description": "Wrist joint at the hand bone head; anatomy only, never a weapon grip.",
}
wrist_marker = sockets.add_body_marker(
    collection, "LANDMARK.RightWrist.NOT_A_GRIP", rig, hand_name, wrist_entry)
wrist_marker.empty_display_size = 0.035

for marker, expected in ((body_marker, target), (prop_marker, target)):
    error = sockets.frame_error(marker.matrix_world, expected)
    assert error[0] < 1e-6 and error[1] < 1e-3, (marker.name, error)

spear["attachment_body_socket"] = "right_palm_shaft_grip"
spear["attachment_prop_socket"] = "spear_main_grip"
spear["attachment_manifest"] = "attachment_frames.json"
spear["candidate_not_approved"] = True
rig["attachment_socket_candidate"] = "right_palm_shaft_grip"
bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT), compress=True)
print("SAVED_CANDIDATE", OUTPUT)
print("SOCKET_ALIGNMENT_M_DEG", distance, degrees)
