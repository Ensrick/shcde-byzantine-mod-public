"""Validate the reopened derived spearman scene. Run with the .blend as input."""

import json
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build_shared_spearman import lower_body_fingerprint, mesh_digest, tunic_skirt_and_buckle_fingerprint
from guard_idle import ACTION_NAME as IDLE_ACTION_NAME, validate_guard_idle
from hand_grip import matrix_error, validate_right_spear_grip
from mail_slit_liner import LINER_NAME, validate_mail_slit_liner
from semantic_rig import anatomy_map_sha256, load_anatomy_map, validate_semantic_rig
from shield_attachment import collision_count
from spear_thrust import ACTION_NAME as THRUST_ACTION_NAME, validate_spear_thrust
from walk_carry import ACTION_NAME as WALK_ACTION_NAME, validate_walk_carry


assert Path(bpy.data.filepath).resolve() == (HERE / "shared_spearman.blend").resolve()
scene = bpy.context.scene
rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
assert len(rig.data.bones) == 65
assert scene["anatomy_map_sha256"] == anatomy_map_sha256()
assert validate_semantic_rig(rig, load_anatomy_map())
print("VALID_SEMANTIC_ANATOMY_MAP_AND_BONE_COLLECTIONS")
assert not rig.animation_data or not rig.animation_data.action
assert json.loads(scene["source_lower_body_fingerprint"]) == lower_body_fingerprint(rig)
assert scene["source_arms_geometry_sha256"] == mesh_digest(bpy.data.objects["Male_Peasant_Arms"])
assert json.loads(scene["source_skirt_and_buckle_fingerprint"]) == tunic_skirt_and_buckle_fingerprint()

body = bpy.data.objects["Male_Peasant_Body"]
assert any(material.name == "Byzantine_Brown_Padded_Linen" for material in body.data.materials)
for name in ("Byzantine_Quilted_Cuirass", "Byzantine_Mail_Gorget"):
    armor = bpy.data.objects[name]
    assert armor.type == "MESH" and armor.parent == rig
    assert any(mod.type == "ARMATURE" and mod.object == rig for mod in armor.modifiers)
    print("VALID_ARMOR", name)
gorget = bpy.data.objects["Byzantine_Mail_Gorget"]
assert gorget["front_half_angle_degrees"] == 48
assert max(vertex.co.y for vertex in gorget.data.vertices) < 0.0
print("VALID_GORGET_CLEAR_OF_SIDE_AND_REAR_AVENTAIL")

for side in ("L", "R"):
    sleeve = bpy.data.objects[f"Byzantine_Padded_Sleeve_{side}"]
    assert sleeve.type == "MESH" and sleeve.parent == rig
    assert all(sleeve.vertex_groups.get(f"{bone}_{side.lower()}") for bone in ("upperarm", "lowerarm", "hand"))
    assert any(mod.type == "ARMATURE" and mod.object == rig for mod in sleeve.modifiers)
    print("VALID_SLEEVE", sleeve.name)

for name, bone, source in (
    ("Byzantine_Right_Hand_Spear", "hand_r", "Spear"),
    ("Byzantine_Left_Forearm_Shield", "lowerarm_l", "Shield"),
    ("Byzantine_Fitted_Helmet", "Head", "Helmet"),
):
    obj = bpy.data.objects[name]
    assert obj.type == "MESH"
    assert obj.parent == rig and obj.parent_type == "BONE" and obj.parent_bone == bone
    assert obj["source_object"] == source
    print("VALID_PROP", name, bone)

helmet = bpy.data.objects["Byzantine_Fitted_Helmet"]
assert helmet["derived_head_fit"] == "narrower bowl, shorter dome and mail curtain"
assert abs(helmet["mail_hem_raise_m"] - 0.045) < 1e-6
assert abs(helmet["dome_height_factor"] - 0.88) < 1e-6
assert abs(helmet["bowl_radius_factor"] - 0.90) < 1e-6
print("VALID_DERIVED_HELMET_FIT")
grip_stats = validate_right_spear_grip(rig, bpy.data.objects["Byzantine_Right_Hand_Spear"])
assert json.loads(scene["right_spear_grip_metrics"]) == {key: list(value) for key, value in grip_stats.items()}
print("VALID_RIGHT_SPEAR_GRIP", grip_stats)

shield = bpy.data.objects["Byzantine_Left_Forearm_Shield"]
band = bpy.data.objects["Shield_Leather_Forearm_Band"]
assert band.type == "MESH" and band.parent == shield
assert abs(band["width_m"] - 0.030) < 1e-6
assert abs(band["surface_clearance_m"] - 0.007) < 1e-6
for label in ("lower", "upper"):
    rivet = bpy.data.objects[f"Shield_Band_{label}_Rivet"]
    assert rivet.type == "MESH" and rivet.parent == shield
assert collision_count(band, bpy.data.objects["Byzantine_Padded_Sleeve_L"]) == 0
assert collision_count(band, bpy.data.objects["Male_Peasant_Arms"]) == 0
assert shield["broad_source_forearm_bar_removed"] is True
assert abs(shield["local_depth_clearance_m"] - 0.015) < 1e-6
assert collision_count(shield, bpy.data.objects["Byzantine_Padded_Sleeve_L"]) == 0
assert collision_count(shield, bpy.data.objects["Male_Peasant_Arms"]) == 0
print("VALID_SHIELD_BAND_AND_RIVETS")
print("VALID_SHIELD_BOARD_CLEAR_OF_SLEEVE_AND_ARM")

walk = bpy.data.actions[WALK_ACTION_NAME]
assert walk.use_fake_user and len(walk.slots) == 1
walk_stats = validate_walk_carry(
    rig, walk, bpy.data.objects["Byzantine_Right_Hand_Spear"], shield, band,
    bpy.data.objects["Byzantine_Padded_Sleeve_L"], bpy.data.objects["Male_Peasant_Arms"],
    bpy.data.objects["Ground"],
)
recorded_walk_stats = json.loads(scene["walk_carry_metrics"])
assert recorded_walk_stats.keys() == walk_stats.keys()
for key, expected in recorded_walk_stats.items():
    actual = walk_stats[key]
    if isinstance(expected, float):
        # Reopening a Blender file can move a measured vertex by about 1 µm.
        assert abs(expected - actual) <= 2e-6, (key, expected, actual)
    else:
        assert expected == actual, (key, expected, actual)
assert not rig.animation_data or rig.animation_data.action is None
print("VALID_WALK_CARRY", walk_stats)

liner = bpy.data.objects[LINER_NAME]
assert liner.type == "MESH" and liner.parent == rig
assert len(liner.data.vertices) == 24 and len(liner.data.polygons) == 14
assert liner["source_material"] == "../hoplite.blend:mail"
mail_stats = validate_mail_slit_liner(rig, liner, walk)
assert json.loads(scene["mail_liner_metrics"]) == mail_stats
print("VALID_MAIL_UNDERLAYER", mail_stats)

idle = bpy.data.actions[IDLE_ACTION_NAME]
assert idle.use_fake_user and len(idle.slots) == 1
idle_stats = validate_guard_idle(
    rig, idle, bpy.data.objects["Byzantine_Right_Hand_Spear"], shield, band,
    bpy.data.objects["Byzantine_Padded_Sleeve_L"], bpy.data.objects["Male_Peasant_Arms"],
    bpy.data.objects["Ground"],
)
recorded_idle_stats = json.loads(scene["guard_idle_metrics"])
assert recorded_idle_stats.keys() == idle_stats.keys()
for key, expected in recorded_idle_stats.items():
    actual = idle_stats[key]
    if isinstance(expected, float):
        # Reopening a Blender file can move a measured vertex by about 1 µm.
        assert abs(expected - actual) <= 2e-6, (key, expected, actual)
    else:
        assert expected == actual, (key, expected, actual)
idle_mail_stats = validate_mail_slit_liner(rig, liner, idle, range(61))
assert json.loads(scene["idle_mail_liner_metrics"]) == idle_mail_stats
assert not rig.animation_data or rig.animation_data.action is None
print("VALID_GUARD_IDLE", idle_stats)
print("VALID_IDLE_MAIL_UNDERLAYER", idle_mail_stats)

thrust = bpy.data.actions[THRUST_ACTION_NAME]
assert thrust.use_fake_user and len(thrust.slots) == 1
thrust_stats = validate_spear_thrust(
    rig, thrust, bpy.data.objects["Byzantine_Right_Hand_Spear"], shield, band,
    bpy.data.objects["Byzantine_Padded_Sleeve_R"],
    bpy.data.objects["Byzantine_Padded_Sleeve_L"], body,
    bpy.data.objects["Byzantine_Quilted_Cuirass"],
    bpy.data.objects["Male_Peasant_Arms"], bpy.data.objects["Ground"],
)
recorded_thrust_stats = json.loads(scene["spear_thrust_metrics"])
assert recorded_thrust_stats.keys() == thrust_stats.keys()
for key, expected in recorded_thrust_stats.items():
    actual = thrust_stats[key]
    if isinstance(expected, float):
        assert abs(expected - actual) <= 2e-6, (key, expected, actual)
    else:
        assert expected == actual, (key, expected, actual)
thrust_mail_stats = validate_mail_slit_liner(rig, liner, thrust, range(37))
assert json.loads(scene["thrust_mail_liner_metrics"]) == thrust_mail_stats
assert not rig.animation_data or rig.animation_data.action is None
print("VALID_SPEAR_THRUST", thrust_stats)
print("VALID_THRUST_MAIL_UNDERLAYER", thrust_mail_stats)

finger_names = [f"{digit}_{segment:02d}_r"
                for digit in ("index", "middle", "ring", "pinky", "thumb")
                for segment in (1, 2, 3)]
standing_fingers = {name: rig.pose.bones[name].matrix_basis.copy() for name in finger_names}
standing_pose = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}
saved_frame = scene.frame_current
try:
    for action, last in ((idle, 60), (walk, 32), (thrust, 36)):
        rig.animation_data_create().action = action
        rig.animation_data.action_slot = action.slots[0]
        for frame in range(last + 1):
            scene.frame_set(frame)
            for name in finger_names:
                assert matrix_error(rig.pose.bones[name].matrix_basis, standing_fingers[name]) < 1e-5, (action.name, frame, name)
finally:
    rig.animation_data_clear()
    scene.frame_set(saved_frame)
    for bone in rig.pose.bones:
        bone.matrix_basis = standing_pose[bone.name]
    bpy.context.view_layer.update()
print("VALID_GRIP_HELD_IN_IDLE_WALK_AND_THRUST")

for image in bpy.data.images:
    if image.source == "FILE" and image.users:
        assert image.packed_file, image.name
print("VALID_PACKED_IMAGES")

for name in ("front.png", "three_quarter.png", "side.png", "back.png", "armor_detail.png",
             "helmet_front_detail.png", "helmet_three_quarter_detail.png",
             "helmet_back_detail.png",
             "spear_grip_front_detail.png", "spear_grip_oblique_detail.png",
             "spear_grip_opposite_detail.png",
             "shield_strap_rear.png", "sleeve_bend.png", "walk_f08_three_quarter.png",
             "walk_f20_three_quarter.png", "idle_f00_three_quarter.png",
             "idle_f16_three_quarter.png", "idle_f45_three_quarter.png",
             "thrust_f12_three_quarter.png", "thrust_f17_three_quarter.png",
             "thrust_f21_three_quarter.png"):
    assert (HERE / "review" / name).is_file(), name
print("VALID_REVIEW_IMAGES")
print("VALID_LOWER_BODY_UNCHANGED")
print("VALID_SOURCE_HAND_MESH_UNCHANGED")
print("VALID_WHITE_SKIRT_AND_BUCKLE_UNCHANGED")
