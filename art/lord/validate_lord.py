"""Headless checks for Lord_Rough.blend; run with the saved blend open."""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parent
sys.path[:0] = [str(HERE), str(ART / "tools"), str(ART / "hoplite" / "actions")]
import anim_cookbook as ac
import b1_common as b1
from carrier_slots import native_slot, validate_contract

rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
ctx = b1.Ctx()
contract = validate_contract()
for action_name, count in contract["action_frames"].items():
    action = bpy.data.actions[action_name]
    assert tuple(action.frame_range) == (1.0, float(count)), action_name
    assert action.use_fake_user, action_name
    poses = b1.sample(ctx, action, range(1, count + 1))
    assert all(math.isfinite(x) for pose in poses for q, loc in pose.values()
               for x in list(q) + list(loc)), action_name
    assert b1.pose_angle(poses[0], poses[count // 2]) > 1.0, action_name

for name in (
    "Byzantine_Fitted_Helmet", "Byzantine_Left_Forearm_Shield",
    "Byzantine_Quilted_Cuirass", "Byzantine_Right_Hand_Spear",
):
    assert bpy.data.objects[name].hide_render, name

for name in ("Lord_Gold_Circlet", "Lord_Circlet_Points", "Lord_Crimson_Mantle",
             "Lord_Mantle_Gold_Hem", "Lord_Gold_Court_Collar"):
    obj = bpy.data.objects[name]
    assert obj.parent == rig, name
    assert any(mod.type == "ARMATURE" for mod in obj.modifiers), name
    assert all(v.groups for v in obj.data.vertices), name
    for v in obj.data.vertices:
        assert abs(sum(g.weight for g in v.groups) - 1.0) < 1e-5, (name, v.index)

held = bpy.data.objects["Lord_Drawn_Spathion"]
sheathed = bpy.data.objects["Lord_Sheathed_Spathion"]
dropped = bpy.data.objects["Lord_Dropped_Spathion"]
assert held.parent == rig and held.parent_bone == "hand_r"
assert sheathed.parent == rig and sheathed.parent_bone == "pelvis"
assert dropped.parent == bpy.data.objects["Shared_Humanoid_Height"]
assert native_slot(1216 + 8 * 19).held_sword
assert not native_slot(1216 + 8 * 19).dropped_sword
assert native_slot(1216 + 8 * 20).dropped_sword
assert not native_slot(1216 + 8 * 20).held_sword
held.hide_render = held.hide_viewport = False
sheathed.hide_render = sheathed.hide_viewport = True
ac.play(rig, bpy.data.actions["Lord_Rough_Melee"])
ctx.scene.frame_set(13)
bpy.context.view_layer.update()
hand = rig.matrix_world @ rig.pose.bones["hand_r"].head
grip = held.matrix_world @ Vector((0, 0, 1.0))
grip_miss = (hand - grip).length
assert grip_miss < 0.12, grip_miss
assert held.matrix_world.determinant() != 0

ac.play(rig, bpy.data.actions["Lord_Rough_Defeat"])
boots = bpy.data.objects["Male_Peasant_Feet"]
dropped.hide_viewport = dropped.hide_render = False


def lowest(name):
    obj = bpy.data.objects[name]
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    evaluated_mesh = evaluated.to_mesh()
    value = min((evaluated.matrix_world @ v.co).z for v in evaluated_mesh.vertices)
    evaluated.to_mesh_clear()
    return value


grounded = {}
for frame in (16, 22):
    ctx.scene.frame_set(frame)
    bpy.context.view_layer.update()
    sole = lowest("Male_Peasant_Feet")
    assert -0.04 <= sole <= 0.04, (frame, sole)
    grounded[frame] = round(sole, 4)

ctx.scene.frame_set(28)
bpy.context.view_layer.update()
final_contact = {name: round(lowest(name), 4) for name in (
    "Male_Peasant_Body", "Male_Peasant_Arms", "Male_Peasant_Legs",
    "Male_Peasant_Feet", "Lord_Dropped_Spathion")}
assert 0 <= final_contact["Male_Peasant_Body"] <= 0.04, final_contact
assert -0.04 <= final_contact["Male_Peasant_Arms"] <= 0.04, final_contact
assert 0 <= final_contact["Male_Peasant_Legs"], final_contact
assert 0 <= final_contact["Male_Peasant_Feet"], final_contact
assert 0 <= final_contact["Lord_Dropped_Spathion"] <= 0.04, final_contact
head_height = (rig.matrix_world @ rig.pose.bones["Head"].head).z
shoulder_height = (rig.matrix_world @ rig.pose.bones["spine_03"].head).z
assert head_height < 0.40 and shoulder_height < 0.40, (
    head_height, shoulder_height)

report = {"slot_contract": contract, "sword_grip_to_hand_m": round(grip_miss, 4),
          "skinned_new_pieces": 5, "actions_valid": len(contract["action_frames"]),
          "defeat_boot_sole_z_m": grounded,
          "defeat_final_min_z_m": final_contact,
          "defeat_final_head_shoulder_z_m": [round(head_height, 4),
                                             round(shoulder_height, 4)]}
print("LORD_VALIDATE_OK", json.dumps(report, sort_keys=True))
