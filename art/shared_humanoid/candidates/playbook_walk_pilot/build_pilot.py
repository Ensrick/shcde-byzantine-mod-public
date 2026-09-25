"""Isolated, reproducible first pass through the animation playbook.

Run headlessly with shared_humanoid.blend as the input.  This never writes the
approved file.  The donor stays on a separate control rig; the tunic body's
65-bone deform rig receives a baked action after the contact pass.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parents[2]
sys.path.insert(0, str(ART / "tools"))
import anim_cookbook as ac  # noqa: E402

APPROVED = ART / "shared_humanoid" / "shared_humanoid.blend"
UAL1 = ART / "shared_humanoid" / "assets" / "UAL1_Standard.glb"
OUTPUT = HERE / "Playbook_Walk_Pilot_CANDIDATE.blend"
REPORT = HERE / "metrics.json"
RAW = "PILOT_Walk_RestAligned_Raw"
LAYERED = "PILOT_Walk_Upright_Layered"
CORRECTED = "PILOT_Walk_Contact_Control"
BAKED = "PILOT_Walk_Baked_Review"
FRAMES = tuple(range(33))
SAMPLE_FRAMES = tuple(range(32))  # 32 is an endpoint duplicate, not another display frame.
GROUND_Z = -0.004
SAFE_Z = GROUND_Z + 0.001
MAX_FOOT_LIFT = 0.022
GROUND_CALIBRATION_WORLD_Z = 0.010  # 10 mm of whole-leg lift, before contact correction.


def import_donor():
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(UAL1))
    imported = set(bpy.data.objects) - before
    src = next(obj for obj in imported if obj.type == "ARMATURE")
    src.name = "PILOT_UAL1_Donor"
    for obj in imported:
        obj.hide_render = True
        if obj.type == "MESH":
            obj.hide_set(True)
    return src, imported


def sample_basis(rig, action, span=32):
    ac.play(rig, action)
    result = []
    for frame in FRAMES:
        donor_time = frame * span / 32
        whole = math.floor(donor_time)
        bpy.context.scene.frame_set(whole, subframe=donor_time - whole)
        result.append({pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones})
    return result


def posture_layer(control, raw):
    """Upright chest offset while retaining 100% of donor motion everywhere."""
    # UAL1 Walk_Loop is 41 keys (0..40); retime the *whole* cycle to 33 keys.
    samples = sample_basis(control, raw, span=40)
    reference = samples[16]
    offsets = {"spine_02": -4.0, "spine_03": -4.0, "neck_01": 4.0}
    keys = {}
    for frame, pose in zip(FRAMES, samples):
        donor_time = frame * 40 / 32
        whole = math.floor(donor_time)
        bpy.context.scene.frame_set(whole, subframe=donor_time - whole)
        for name, matrix in pose.items():
            q_donor = matrix.to_quaternion()
            q_ref = reference[name].to_quaternion()
            degrees = offsets.get(name, 0.0)
            q_posture = Quaternion((1, 0, 0), math.radians(degrees)) @ q_ref
            q_final = ac.layered_rotation(q_posture, q_ref, q_donor, 1.0)
            path = f'pose.bones["{name}"].rotation_quaternion'
            for i in range(4):
                keys.setdefault((path, i), []).extend((frame, q_final[i]))
            if name in {"root", "pelvis"}:
                location = matrix.translation.copy()
                if name == "pelvis":
                    pb = control.pose.bones["pelvis"]
                    parent = pb.parent
                    rest_in_parent = parent.bone.matrix_local.inverted() @ pb.bone.matrix_local
                    basis = parent.matrix @ rest_in_parent
                    world_up = Vector((0, 0, GROUND_CALIBRATION_WORLD_Z))
                    location += basis.to_3x3().inverted() @ (
                        control.matrix_world.to_3x3().inverted() @ world_up)
                path = f'pose.bones["{name}"].location'
                for i in range(3):
                    keys.setdefault((path, i), []).extend((frame, location[i]))
    return ac.write_keys(LAYERED, control, keys)


def evaluated_boot_min(feet, side):
    evaluated = feet.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        assert len(mesh.vertices) == len(feet.data.vertices)
        sign = 1 if side == "l" else -1
        points = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices
                  if feet.data.vertices[vertex.index].co.x * sign > 0.015]
        lowest = min(p.z for p in points)
        nearby = [p for p in points if p.z <= lowest + 0.010]
        centre = Vector((sum(p.x for p in nearby) / len(nearby),
                         sum(p.y for p in nearby) / len(nearby), lowest))
        return lowest, centre
    finally:
        evaluated.to_mesh_clear()


def scan_feet(control, action, feet):
    ac.play(control, action)
    samples = []
    for frame in FRAMES:
        bpy.context.scene.frame_set(frame)
        row = {"frame": frame}
        for side in ("l", "r"):
            z, centre = evaluated_boot_min(feet, side)
            row[side] = {"min_z": z, "sole_center": list(centre)}
        samples.append(row)
    return samples


def aim_bone(rig, name, world_target):
    bone = rig.pose.bones[name]
    head = bone.head.copy()
    current = (bone.tail - head).normalized()
    target = rig.matrix_world.inverted().to_3x3() @ (Vector(world_target) - rig.matrix_world @ head)
    turn = current.rotation_difference(target.normalized())
    bone.matrix = (Matrix.Translation(head) @ turn.to_matrix().to_4x4()
                   @ Matrix.Translation(-head) @ bone.matrix)
    bpy.context.view_layer.update()


def solve_leg_up(rig, side, lift_world):
    """Two-bone ankle target solve; hold XY, knee plane, and foot orientation."""
    thigh = rig.pose.bones[f"thigh_{side}"]
    calf = rig.pose.bones[f"calf_{side}"]
    foot = rig.pose.bones[f"foot_{side}"]
    foot_orientation = foot.matrix.to_3x3().to_4x4()
    hip, knee, ankle = thigh.head.copy(), calf.head.copy(), calf.tail.copy()
    target = ankle + rig.matrix_world.inverted().to_3x3() @ Vector((0, 0, lift_world))
    upper, lower = (knee - hip).length, (ankle - knee).length
    distance = (target - hip).length
    if not abs(upper - lower) + 1e-5 < distance < upper + lower - 1e-5:
        return False
    direction = (target - hip).normalized()
    plane = (knee - hip) - direction * ((knee - hip).dot(direction))
    if plane.length <= 0.001:
        return False
    along = (upper * upper + distance * distance - lower * lower) / (2 * distance)
    outward = math.sqrt(max(0, upper * upper - along * along))
    knee_target = hip + along * direction + outward * plane.normalized()
    aim_bone(rig, thigh.name, rig.matrix_world @ knee_target)
    aim_bone(rig, calf.name, rig.matrix_world @ target)
    foot.matrix = Matrix.Translation(foot.head) @ foot_orientation
    bpy.context.view_layer.update()
    return True


def contact_pass(control, layered, feet):
    raw_scan = scan_feet(control, layered, feet)
    poses = sample_basis(control, layered)
    penetration = {side: [max(0.0, SAFE_Z - row[side]["min_z"])
                          for row in raw_scan[:32]] for side in ("l", "r")}
    applied = {side: [0.0] * 32 for side in ("l", "r")}
    omitted = []
    # Circular neighbour blending keeps the start/end correction continuous.
    for side in ("l", "r"):
        for i, value in enumerate(penetration[side]):
            smoothed = max(value, penetration[side][(i - 1) % 32] * 0.4,
                           penetration[side][(i + 1) % 32] * 0.4)
            if smoothed > MAX_FOOT_LIFT:
                omitted.append({"side": side, "frame": i, "reason": "above 22 mm ankle limit",
                                "needed_m": smoothed})
            else:
                applied[side][i] = smoothed
    control.animation_data.action = None
    keys = {}
    for frame in FRAMES:
        bpy.context.scene.frame_set(frame)
        index = frame % 32
        for pb in control.pose.bones:
            pb.matrix_basis = poses[index][pb.name].copy()
        bpy.context.view_layer.update()
        for side in ("l", "r"):
            if applied[side][index] > 0 and not solve_leg_up(control, side, applied[side][index]):
                omitted.append({"side": side, "frame": index, "reason": "two-bone target unreachable",
                                "needed_m": applied[side][index]})
                applied[side][index] = 0.0
        for pb in control.pose.bones:
            path = f'pose.bones["{pb.name}"].rotation_quaternion'
            q = pb.matrix_basis.to_quaternion()
            for i in range(4):
                keys.setdefault((path, i), []).extend((frame, q[i]))
            if pb.name in {"root", "pelvis"}:
                path = f'pose.bones["{pb.name}"].location'
                loc = pb.matrix_basis.translation
                for i in range(3):
                    keys.setdefault((path, i), []).extend((frame, loc[i]))
    action = ac.write_keys(CORRECTED, control, keys)
    return action, raw_scan, applied, omitted


def seam_metrics(rig):
    action = rig.animation_data.action
    ac.play(rig, action)
    poses = {}
    for frame in (0, 1, 31, 32):
        bpy.context.scene.frame_set(frame)
        poses[frame] = {name: (rig.matrix_world @ rig.pose.bones[name].head)
                        for name in ("pelvis", "Head", "foot_l", "foot_r")}
    return {name: {"pose_m": (poses[32][name] - poses[0][name]).length,
                   "velocity_jump_m_per_frame": ((poses[1][name] - poses[0][name])
                                                  - (poses[32][name] - poses[31][name])).length}
            for name in poses[0]}


def main():
    assert Path(bpy.data.filepath).resolve() == APPROVED.resolve(), bpy.data.filepath
    scene = bpy.context.scene
    scene.render.fps = 30
    source, imported = import_donor()
    donor_action = bpy.data.actions["Walk_Loop"]
    print("DONOR_RANGE", tuple(donor_action.frame_range))
    assert tuple(round(v) for v in donor_action.frame_range) == (0, 40)
    ac.play(source, donor_action)
    deform = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
    feet = bpy.data.objects["Male_Peasant_Feet"]
    control = deform.copy()
    control.data = deform.data.copy()
    control.name = "PILOT_Animation_Control_Rig"
    scene.collection.objects.link(control)
    control.animation_data_clear()
    control.hide_render = True
    raw = ac.retarget_action(source, control, range(41), RAW)
    raw.use_fake_user = True
    layered = posture_layer(control, raw)
    layered.use_fake_user = True
    deform.animation_data_clear()
    for pb in deform.pose.bones:
        constraint = pb.constraints.new("COPY_TRANSFORMS")
        constraint.target = control
        constraint.subtarget = pb.name
    corrected, before, applied, omitted = contact_pass(control, layered, feet)
    corrected.use_fake_user = True
    after = scan_feet(control, corrected, feet)
    ac.play(control, corrected)
    baked = ac.bake_to_action(deform, FRAMES, BAKED)
    baked.use_fake_user = True
    assert all(not pb.constraints for pb in deform.pose.bones)
    ac.play(deform, baked)
    scene.frame_start, scene.frame_end = 0, 32
    scene.frame_set(0)
    # The rebuilt control, layered and baked actions stay inspectable; the
    # imported donor meshes, 43 original actions and their textures do not
    # belong in this review file.  The source GLB remains in assets/.
    report = {"source": str(UAL1), "clip": "Walk_Loop", "license": "CC0 1.0 Universal",
              "frames": 33, "donor_frame_range": [0, 40], "display_frames_per_cycle": 32,
              "fps": 30, "retime": "linear source 0..40 to target 0..32",
              "ground_calibration_world_z_m": 0.010,
              "upright_edit_degrees_local_x": {"spine_02": -4, "spine_03": -4, "neck_01": 4},
              "contact_before": before, "contact_after": after,
              "ankle_lifts_m": applied, "contact_correction_omitted": omitted,
              "seam": seam_metrics(deform)}
    REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    for obj in imported:
        bpy.data.objects.remove(obj, do_unlink=True)
    keep_actions = {RAW, LAYERED, CORRECTED, BAKED}
    for action in list(bpy.data.actions):
        if action.name not in keep_actions:
            bpy.data.actions.remove(action)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT), compress=True)
    for side in ("l", "r"):
        print("BOOT", side,
              "before", min(row[side]["min_z"] for row in before),
              "after", min(row[side]["min_z"] for row in after),
              "max_lift", max(applied[side]))
    print("OMITTED_CORRECTIONS", len(omitted))
    print("SEAM", json.dumps(report["seam"]))
    print("SAVED", OUTPUT)


if __name__ == "__main__":
    main()
