"""Test coupled arm/hand repositioning to align the knuckles with the spear.

Read-only Blender pilot. No source blend or approved animation is saved.
"""

import json
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector


HERE = Path(__file__).resolve().parent
REVIEW = HERE / "review"
REVIEW.mkdir(exist_ok=True)
scene = bpy.context.scene
scene.frame_set(16)
rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
upper = rig.pose.bones["upperarm_r"]
lower = rig.pose.bones["lowerarm_r"]
hand = rig.pose.bones["hand_r"]
spear = bpy.data.objects["Byzantine_Right_Hand_Spear"]
arms = bpy.data.objects["Male_Peasant_Arms"]
shield = bpy.data.objects["Byzantine_Left_Forearm_Shield"]
band = bpy.data.objects["Shield_Leather_Forearm_Band"]
shield_children = [obj for obj in bpy.data.objects if obj.parent == shield]
rig_world = rig.matrix_world.copy()
originals = {name: (rig_world @ rig.pose.bones[name].matrix).copy()
             for name in ("upperarm_r", "lowerarm_r", "hand_r")}
orig_spear = spear.matrix_world.copy()
knuckle_names = ("index_01_r", "middle_01_r", "ring_01_r", "pinky_01_r")
knuckles = [rig_world @ rig.pose.bones[name].head for name in knuckle_names]
knuckle_center = sum(knuckles, Vector()) / len(knuckles)
row = (knuckles[-1] - knuckles[0]).normalized()
target_row = Vector((0, 0, -1))
full_rotation = row.rotation_difference(target_row)
rot_axis, full_angle = full_rotation.to_axis_angle()
shoulder = rig_world @ upper.head
original_elbow = rig_world @ lower.head
original_wrist = rig_world @ hand.head
upper_length = (original_elbow - shoulder).length
lower_length = (original_wrist - original_elbow).length
print("ORIGINAL_ROW", tuple(row), "DEGREES", math.degrees(full_angle))
print("ORIGINAL_SHOULDER_ELBOW_WRIST", tuple(shoulder), tuple(original_elbow), tuple(original_wrist))
group_names = {g.index: g.name for g in arms.vertex_groups}
vertex_roles = []
for vertex in arms.data.vertices:
    strongest = max(vertex.groups, key=lambda g: g.weight, default=None)
    group = group_names[strongest.group] if strongest and strongest.weight > 0.5 else ""
    vertex_roles.append(next((role for role in ("index", "middle", "ring", "pinky", "thumb", "hand")
                              if group.startswith(role)), None))


def world_to_pose(world_matrix):
    return rig_world.inverted() @ world_matrix


def set_pose(fraction, spear_offset=(0, 0, 0), yaw_deg=0):
    # Retain the center of all four knuckles, rotate the WHOLE hand, then
    # reposition upper arm and forearm analytically so the wrist reaches it.
    rotor = (Matrix.Rotation(math.radians(yaw_deg), 4, "Z") @
             Matrix.Rotation(full_angle * fraction, 4, rot_axis))
    desired_hand = (Matrix.Translation(knuckle_center) @ rotor @
                    Matrix.Translation(-knuckle_center) @ originals["hand_r"])
    desired_wrist = desired_hand.translation
    to_wrist = desired_wrist - shoulder
    distance = to_wrist.length
    assert abs(upper_length - lower_length) < distance < upper_length + lower_length
    toward = to_wrist.normalized()
    along = (upper_length**2 - lower_length**2 + distance**2) / (2 * distance)
    out = math.sqrt(max(0, upper_length**2 - along**2))
    old_elbow_offset = original_elbow - shoulder
    plane = (old_elbow_offset - old_elbow_offset.dot(toward) * toward).normalized()
    desired_elbow = shoulder + along * toward + out * plane

    # Rotate source upper arm axis into desired shoulder-to-elbow direction.
    upper_rot = (original_elbow - shoulder).rotation_difference(desired_elbow - shoulder)
    desired_upper = (Matrix.Translation(shoulder) @ upper_rot.to_matrix().to_4x4() @
                     Matrix.Translation(-shoulder) @ originals["upperarm_r"])
    upper.matrix = world_to_pose(desired_upper)
    bpy.context.view_layer.update()
    for _ in range(3):
        actual_tail = rig_world @ upper.tail
        error = (actual_tail-desired_elbow).length
        if error < 1e-5:
            break
        correction = (actual_tail-shoulder).rotation_difference(desired_elbow-shoulder)
        current = rig_world @ upper.matrix
        corrected = (Matrix.Translation(shoulder) @ correction.to_matrix().to_4x4() @
                     Matrix.Translation(-shoulder) @ current)
        upper.matrix = world_to_pose(corrected)
        bpy.context.view_layer.update()

    lower_rot = (original_wrist - original_elbow).rotation_difference(desired_wrist - desired_elbow)
    desired_lower = (Matrix.Translation(desired_elbow) @ lower_rot.to_matrix().to_4x4() @
                     Matrix.Translation(-original_elbow) @ originals["lowerarm_r"])
    lower.matrix = world_to_pose(desired_lower)
    bpy.context.view_layer.update()
    for _ in range(3):
        actual_tail = rig_world @ lower.tail
        error = (actual_tail-desired_wrist).length
        if error < 1e-5:
            break
        actual_head = rig_world @ lower.head
        correction = (actual_tail-actual_head).rotation_difference(desired_wrist-actual_head)
        current = rig_world @ lower.matrix
        corrected = (Matrix.Translation(actual_head) @ correction.to_matrix().to_4x4() @
                     Matrix.Translation(-actual_head) @ current)
        lower.matrix = world_to_pose(corrected)
        bpy.context.view_layer.update()

    hand.matrix = world_to_pose(desired_hand)
    bpy.context.view_layer.update()
    spear.matrix_world = Matrix.Translation(spear_offset) @ orig_spear
    bpy.context.view_layer.update()
    actual_row = (rig_world @ rig.pose.bones["pinky_01_r"].head -
                  rig_world @ rig.pose.bones["index_01_r"].head).normalized()
    actual_wrist = rig_world @ hand.head
    actual_elbow = rig_world @ lower.head
    result = {
        "fraction": fraction,
        "yaw_deg": yaw_deg,
        "target_wrist": tuple(desired_wrist),
        "actual_wrist": tuple(actual_wrist),
        "wrist_error_mm": (actual_wrist - desired_wrist).length * 1000,
        "elbow_error_mm": (actual_elbow - desired_elbow).length * 1000,
        "upper_tip_to_elbow_gap_mm": (rig_world @ upper.tail - actual_elbow).length*1000,
        "lower_tip_to_wrist_gap_mm": (rig_world @ lower.tail - actual_wrist).length*1000,
        "actual_knuckle_row": tuple(actual_row),
        "knuckle_off_vertical_deg": math.degrees(actual_row.angle(target_row)),
        "wrist_shift_mm": (actual_wrist-original_wrist).length*1000,
        "elbow_shift_mm": (actual_elbow-original_elbow).length*1000,
    }
    axis_origin = spear.matrix_world @ Vector((0, 0, spear["grip_height_from_butt_m"]))
    axis = (spear.matrix_world.to_3x3() @ Vector((0,0,1))).normalized()
    dep = bpy.context.evaluated_depsgraph_get()
    ev = arms.evaluated_get(dep)
    mesh = ev.to_mesh()
    try:
        for role in ("index", "middle", "ring", "pinky", "thumb", "hand"):
            depths=[]
            gaps=[]
            for vertex in mesh.vertices:
                if vertex_roles[vertex.index] != role:
                    continue
                p = ev.matrix_world @ vertex.co
                v = p - axis_origin
                axial = v.dot(axis)
                if abs(axial) > 0.095:
                    continue
                radial = (v - axial*axis).length
                gaps.append((radial-0.0165)*1000)
                depths.append(max(0, (0.0165-radial)*1000))
            result[role+"_inside_count"] = sum(d > 0 for d in depths)
            result[role+"_deepest_mm"] = max(depths, default=0)
            result[role+"_total_depth_mm"] = sum(depths)
            result[role+"_closest_abs_gap_mm"] = min((abs(g) for g in gaps), default=999)
            result[role+"_min_signed_gap_mm"] = min(gaps, default=999)
    finally:
        ev.to_mesh_clear()
    return result


camera = scene.camera
camera.data.type = "ORTHO"
camera.data.ortho_scale = 0.38
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 640
scene.render.resolution_y = 640
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
def render_pose(label):
    target = spear.matrix_world @ Vector((0, 0, spear["grip_height_from_butt_m"]))
    for view, offset, hide_shield in (
        ("front", (0, -2, 0.20), False),
        ("finger_side", (2, 0, 0.16), True),
        ("wrist_side", (-2, 0, 0.16), False),
    ):
        shield.hide_render = band.hide_render = hide_shield
        for child in shield_children:
            child.hide_render = hide_shield
        camera.location = target + Vector(offset)
        camera.rotation_euler = (target-camera.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(REVIEW / f"{label}_{view}.png")
        bpy.ops.render.render(write_still=True)
        print("RENDER", scene.render.filepath)


if __name__ == "__main__":
    records = []
    for fraction in (0, 0.33, 0.67, 1.0):
        label = f"knuckles_{round(fraction*100):03d}"
        result = set_pose(fraction)
        records.append(result)
        print("POSE", label, result)
        render_pose(label)
    with (HERE/"arm_ik_report.json").open("w", encoding="utf8") as f:
        json.dump(records, f, indent=2)
