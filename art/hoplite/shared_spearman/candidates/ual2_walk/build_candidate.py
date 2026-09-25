"""Separate UAL2 Walk_Carry_Loop adaptation; never alters the approved asset.

Run headlessly with Blender 4.4. The donor's full 49-frame action supplies the
motion of every major body region. Group strengths preserve the approved
equipment pose, while the right elbow carries the long spear clear of ground.
"""

from math import acos, degrees, floor
from pathlib import Path
import json
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree


HERE = Path(__file__).resolve().parent
ART = HERE.parents[3]
APPROVED = ART / "hoplite" / "shared_spearman" / "shared_spearman.blend"
UAL2 = ART / "shared_humanoid" / "assets" / "UAL2_Standard.glb"
OUTPUT = HERE / "Byzantine_Walk_Carry_UAL2_CANDIDATE.blend"
REVIEW = HERE / "review"
ACTION_NAME = "CANDIDATE_Byzantine_Walk_Carry_UAL2"
SOURCE_NAME = "Walk_Carry_Loop"
SOURCE_LAST = 48
LAST = 32  # 33 keyed samples, played at 30 fps like the approved walk.


def influence(name):
    if name == "pelvis" or name.startswith(("thigh_", "calf_", "foot_", "ball_")):
        return 0.30
    if name.startswith("spine_"):
        return 0.55
    if name.startswith("neck_") or name == "Head":
        return 0.50
    if name.startswith("clavicle_"):
        return 0.50
    if name.startswith("upperarm_"):
        return 0.40
    if name.startswith("lowerarm_"):
        return 0.28
    if name.startswith("hand_"):
        return 0.22
    return 0.0  # root and fingers retain the approved grip.


def aim_bone(rig, name, world_target):
    bone = rig.pose.bones[name]
    head = bone.head.copy()
    current = (bone.tail - head).normalized()
    target = rig.matrix_world.inverted().to_3x3() @ (Vector(world_target) - rig.matrix_world @ head)
    turn = current.rotation_difference(target.normalized())
    bone.matrix = Matrix.Translation(head) @ turn.to_matrix().to_4x4() @ Matrix.Translation(-head) @ bone.matrix
    bpy.context.view_layer.update()


def bvh(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(dg)
    mesh = evaluated.to_mesh()
    try:
        return BVHTree.FromPolygons(
            [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices],
            [tuple(poly.vertices) for poly in mesh.polygons],
        )
    finally:
        evaluated.to_mesh_clear()


def world_z_min(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(dg)
    mesh = evaluated.to_mesh()
    try:
        return min((evaluated.matrix_world @ vertex.co).z for vertex in mesh.vertices)
    finally:
        evaluated.to_mesh_clear()


def boot_contacts(feet):
    """Return sole positions for each boot using fixed source vertex indices."""
    dg = bpy.context.evaluated_depsgraph_get()
    evaluated = feet.evaluated_get(dg)
    mesh = evaluated.to_mesh()
    try:
        out = {}
        for sign, label in ((-1, "negative_x"), (1, "positive_x")):
            points = [evaluated.matrix_world @ vertex.co for index, vertex in enumerate(mesh.vertices)
                      if feet.data.vertices[index].co.x * sign > 0.015]
            minimum = min(point.z for point in points)
            sole = [point for point in points if point.z <= minimum + 0.010]
            out[label] = {"min_z": minimum,
                          "sole_center_xy": [sum(p.x for p in sole) / len(sole),
                                             sum(p.y for p in sole) / len(sole)]}
        return out
    finally:
        evaluated.to_mesh_clear()


def metrics(scene, rig, action):
    spear = bpy.data.objects["Byzantine_Right_Hand_Spear"]
    shield = bpy.data.objects["Byzantine_Left_Forearm_Shield"]
    band = bpy.data.objects["Shield_Leather_Forearm_Band"]
    sleeve = bpy.data.objects["Byzantine_Padded_Sleeve_L"]
    arm = bpy.data.objects["Male_Peasant_Arms"]
    feet = bpy.data.objects["Male_Peasant_Feet"]
    standing = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}
    standing_chest = standing["spine_02"].to_quaternion()
    prior_frame = scene.frame_current
    prior_action = rig.animation_data.action if rig.animation_data else None
    rig.animation_data_create().action = action
    rig.animation_data.action_slot = action.slots[0]
    items = []
    first_matrices = None
    try:
        for frame in range(LAST + 1):
            scene.frame_set(frame)
            bpy.context.view_layer.update()
            axis = (spear.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
            pose = {bone.name: bone.matrix.copy() for bone in rig.pose.bones}
            if frame == 0:
                first_matrices = pose
            seam = max(
                max(abs(a-b) for row_a, row_b in zip(first_matrices[n], pose[n]) for a, b in zip(row_a, row_b))
                for n in pose
            ) if frame == LAST else None
            items.append({
                "frame": frame,
                "foot_z": world_z_min(feet),
                "boots": boot_contacts(feet),
                "head_z": (rig.matrix_world @ rig.pose.bones["Head"].head).z,
                "pelvis_z": (rig.matrix_world @ rig.pose.bones["pelvis"].head).z,
                "chest_rotation_from_standing_degrees": degrees(
                    standing_chest.rotation_difference(rig.pose.bones["spine_02"].matrix_basis.to_quaternion()).angle
                ),
                "landmarks": {
                    name: list(rig.matrix_world @ rig.pose.bones[name].head)
                    for name in ("Head", "pelvis", "hand_r", "hand_l", "foot_l", "foot_r")
                },
                "spear_butt_z": world_z_min(spear),
                "spear_tilt_degrees": degrees(acos(max(-1.0, min(1.0, axis.z)))),
                "shield_sleeve_intersections": len(bvh(shield).overlap(bvh(sleeve))),
                "shield_arm_intersections": len(bvh(shield).overlap(bvh(arm))),
                "band_sleeve_intersections": len(bvh(band).overlap(bvh(sleeve))),
                "band_arm_intersections": len(bvh(band).overlap(bvh(arm))),
                "seam_error": seam,
            })
    finally:
        rig.animation_data.action = prior_action
        if prior_action:
            rig.animation_data.action_slot = prior_action.slots[0]
        scene.frame_set(prior_frame)
        if not prior_action:
            for bone in rig.pose.bones:
                bone.matrix_basis = standing[bone.name]
        bpy.context.view_layer.update()
    return items


def render_keys(scene, rig, action):
    REVIEW.mkdir(exist_ok=True)
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 540
    scene.render.resolution_y = 660
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.camera.location = Vector((-2.7, -5.0, 2.2))
    scene.camera.rotation_euler = (Vector((0, 0, 1.35)) - scene.camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera.data.ortho_scale = 3.30
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    for frame in (0, 4, 8, 12, 16, 20, 24, 28, 32):
        scene.frame_set(frame)
        scene.render.filepath = str(REVIEW / f"three_quarter_f{frame:02d}.png")
        bpy.ops.render.render(write_still=True)
        print("RENDER", scene.render.filepath)
    # Small sequence for loop review. Blender's own video encoder avoids any GUI.
    scene.render.resolution_x = 240
    scene.render.resolution_y = 300
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
    scene.frame_start = 0
    scene.frame_end = LAST - 1
    scene.render.fps = 30
    video_name = (
        "mixed_v2_walk_candidate.mp4" if REVIEW.name == "review_v2" else
        "mixed_ual1_ual2_walk_candidate.mp4" if REVIEW.name == "review_mixed" else
        "ual2_walk_candidate.mp4"
    )
    scene.render.filepath = str(REVIEW / video_name)
    bpy.ops.render.render(animation=True)
    print("VIDEO", scene.render.filepath)
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_x = 540
    scene.render.resolution_y = 660
    scene.frame_end = LAST


def main():
    assert APPROVED.is_file() and UAL2.is_file()
    bpy.ops.wm.open_mainfile(filepath=str(APPROVED))
    scene = bpy.context.scene
    rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
    assert not rig.animation_data or not rig.animation_data.action
    standing = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}
    standing_hand_orientation = rig.pose.bones["hand_r"].matrix.to_3x3().to_4x4()
    imported_before = set(bpy.data.objects)
    actions_before = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=str(UAL2))
    new_objects = set(bpy.data.objects) - imported_before
    new_actions = set(bpy.data.actions) - actions_before
    donor = next(obj for obj in new_objects if obj.type == "ARMATURE")
    assert len(donor.data.bones) == len(rig.data.bones) == 65
    assert {bone.name for bone in donor.data.bones} == {bone.name for bone in rig.data.bones}
    source = bpy.data.actions[SOURCE_NAME]
    assert source in new_actions and len(source.slots) == 1
    assert tuple(round(x) for x in source.frame_range) == (0, SOURCE_LAST)
    donor.animation_data_create().action = source
    donor.animation_data.action_slot = source.slots[0]
    donor_pose = {}
    for frame in range(LAST + 1):
        source_frame = frame * SOURCE_LAST / LAST
        whole = floor(source_frame)
        scene.frame_set(whole, subframe=source_frame - whole)
        donor_pose[frame] = {bone.name: bone.matrix_basis.copy() for bone in donor.pose.bones}
    donor.animation_data_clear()
    donor_reference = donor_pose[0]
    # Imported meshes and rig are not part of the adapted art file. Keep only
    # the original source action as provenance, plus the newly baked action.
    for obj in new_objects:
        bpy.data.objects.remove(obj, do_unlink=True)
    for action in new_actions:
        if action != source:
            bpy.data.actions.remove(action)
    source.use_fake_user = True

    action = bpy.data.actions.new(ACTION_NAME)
    action.use_fake_user = True
    rig.animation_data_create().action = action
    lift = 0.050
    for frame in range(LAST + 1):
        scene.frame_set(frame)
        src = donor_pose[0 if frame == LAST else frame]
        for bone in rig.pose.bones:
            name = bone.name
            weight = influence(name)
            delta = donor_reference[name].to_quaternion().inverted() @ src[name].to_quaternion()
            q = Quaternion((1, 0, 0, 0)).slerp(delta, weight)
            bone.matrix_basis = standing[name].copy()
            bone.rotation_quaternion = standing[name].to_quaternion() @ q
            if name == "pelvis":
                movement = src[name].to_translation() - donor_reference[name].to_translation()
                bone.location = standing[name].to_translation() + Vector((movement.x, movement.y, 0.0))
        bpy.context.view_layer.update()
        # The original carry clip includes a large vertical root arc. Ground
        # this game-art adaptation by the lowest evaluated boot sole instead.
        pelvis = rig.pose.bones["pelvis"]
        world_lift = -0.004 - world_z_min(bpy.data.objects["Male_Peasant_Feet"])
        armature_lift = rig.matrix_world.inverted().to_3x3() @ Vector((0, 0, world_lift))
        pelvis.matrix = Matrix.Translation(armature_lift) @ pelvis.matrix
        bpy.context.view_layer.update()
        assert abs(world_z_min(bpy.data.objects["Male_Peasant_Feet"]) + 0.004) < 1e-4, frame
        hand = rig.pose.bones["hand_r"]
        wrist_target = rig.matrix_world @ hand.head + Vector((0, 0, lift))
        aim_bone(rig, "lowerarm_r", wrist_target)
        hand.matrix = Matrix.Translation(hand.head) @ standing_hand_orientation
        bpy.context.view_layer.update()
        for bone in rig.pose.bones:
            bone.rotation_mode = "QUATERNION"
            bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)
            if bone.name == "pelvis":
                bone.keyframe_insert(data_path="location", frame=frame)
    rig.animation_data_clear()
    scene.frame_set(16)
    for bone in rig.pose.bones:
        bone.matrix_basis = standing[bone.name]
    bpy.context.view_layer.update()
    report = metrics(scene, rig, action)
    (HERE / "mechanical_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("WORST_FOOT_Z", min(x["foot_z"] for x in report))
    print("WORST_SPEAR_BUTT_Z", min(x["spear_butt_z"] for x in report))
    print("MAX_SPEAR_TILT", max(x["spear_tilt_degrees"] for x in report))
    print("MAX_COLLISIONS", {key: max(x[key] for x in report) for key in report[0] if key.endswith("intersections")})
    print("SEAM", report[-1]["seam_error"])
    assert report[-1]["seam_error"] < 1e-5
    scene["candidate_source"] = "UAL2 Standard Walk_Carry_Loop; donor frames 0..48 retimed to 0..32 at 30 fps"
    scene["candidate_status"] = "experimental; requires visual approval"
    scene["candidate_report"] = "mechanical_report.json"
    if "--quick" not in sys.argv:
        render_keys(scene, rig, action)
    rig.animation_data_clear()
    scene.frame_set(16)
    for bone in rig.pose.bones:
        bone.matrix_basis = standing[bone.name]
    bpy.context.view_layer.update()
    for image in bpy.data.images:
        if image.source == "FILE" and image.users and not image.packed_file:
            image.pack()
    bpy.context.preferences.filepaths.save_version = 0
    if "--quick" not in sys.argv:
        bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
        print("SAVED", OUTPUT)


if __name__ == "__main__":
    main()
