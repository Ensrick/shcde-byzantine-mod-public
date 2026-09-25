"""Rig the original Hoplite A-pose without modifying its source Blender file.

Run in Blender 4.4 background mode after ``build_hoplite.py``::

    blender --background -t 2 --factory-startup --python art/hoplite/rig_hoplite.py

The script reads ``hoplite.blend`` and writes ``hoplite_rig.blend``. The old
nearest-region groups are useful semantic labels, but are not deformation
weights: they are replaced by normalized blends around the actual joints.
``-- --validate-only`` opens the rigged file and repeats the numeric checks.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Quaternion, Vector


HERE = Path(__file__).resolve().parent
SOURCE_BLEND = HERE / "hoplite.blend"
RIG_BLEND = HERE / "hoplite_rig.blend"
MESH_NAMES = ("Body", "Mail", "Coat", "Armor", "Belt", "Helmet", "Boots")


def load_source_definitions():
    """Read the author's current body landmarks, without running its main()."""
    spec = importlib.util.spec_from_file_location("hoplite_builder_definitions", HERE / "build_hoplite.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.skeleton("rest"), module.REGIONS


def make_bone(arm, name, head, tail, parent=None, deform=True):
    b = arm.edit_bones.new(name)
    b.head = Vector(head)
    b.tail = Vector(tail)
    b.use_deform = deform
    if parent:
        b.parent = arm.edit_bones[parent]
        # The hips and clavicles attach at anatomical pivots, which need not be
        # the parent bone's tail. Keep the authored joint position unchanged.
        b.use_connect = False
    return b


def create_armature(joints):
    col = bpy.data.collections.new("Hoplite_Rig")
    bpy.context.scene.collection.children.link(col)
    arm = bpy.data.armatures.new("Hoplite_Armature")
    rig = bpy.data.objects.new("Hoplite_Rig", arm)
    col.objects.link(rig)
    rig.show_in_front = True
    arm.display_type = "STICK"

    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    J = joints
    make_bone(arm, "root", (0, 0, 0), J["pelvis"], deform=False)
    make_bone(arm, "pelvis", J["pelvis"], J["spine"], "root")
    make_bone(arm, "spine", J["spine"], J["chest"], "pelvis")
    make_bone(arm, "chest", J["chest"], J["upperchest"], "spine")
    make_bone(arm, "neck", J["upperchest"], J["neck_top"], "chest")
    make_bone(arm, "head", J["neck_top"], (0, 0, 1.80), "neck")
    for side in ("L", "R"):
        make_bone(arm, f"clavicle.{side}", J["upperchest"], J[f"shoulder.{side}"], "chest")
        make_bone(arm, f"upper_arm.{side}", J[f"shoulder.{side}"], J[f"elbow.{side}"], f"clavicle.{side}")
        make_bone(arm, f"forearm.{side}", J[f"elbow.{side}"], J[f"wrist.{side}"], f"upper_arm.{side}")
        make_bone(arm, f"hand.{side}", J[f"wrist.{side}"], J[f"knuckle.{side}"], f"forearm.{side}")
        make_bone(arm, f"thigh.{side}", J[f"hip.{side}"], J[f"knee.{side}"], "pelvis")
        make_bone(arm, f"shin.{side}", J[f"knee.{side}"], J[f"ankle.{side}"], f"thigh.{side}")
        make_bone(arm, f"foot.{side}", J[f"ankle.{side}"], J[f"ball.{side}"], f"shin.{side}")
        make_bone(arm, f"toe.{side}", J[f"ball.{side}"], J[f"toe.{side}"], f"foot.{side}")
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.select_set(False)
    return rig


def smoothstep01(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def joint_rules(J):
    """Each radius is the three-dimensional influence area around a joint."""
    rules = [
        ("pelvis", "spine", J["spine"], 0.14),
        ("spine", "chest", J["chest"], 0.14),
        ("chest", "neck", J["upperchest"], 0.12),
        ("neck", "head", J["neck_top"], 0.10),
    ]
    for side in ("L", "R"):
        rules.extend((
            ("chest", f"clavicle.{side}", J["upperchest"], 0.18),
            (f"clavicle.{side}", f"upper_arm.{side}", J[f"shoulder.{side}"], 0.18),
            (f"upper_arm.{side}", f"forearm.{side}", J[f"elbow.{side}"], 0.14),
            (f"forearm.{side}", f"hand.{side}", J[f"wrist.{side}"], 0.10),
            ("pelvis", f"thigh.{side}", J[f"hip.{side}"], 0.18),
            (f"thigh.{side}", f"shin.{side}", J[f"knee.{side}"], 0.15),
            (f"shin.{side}", f"foot.{side}", J[f"ankle.{side}"], 0.10),
            (f"foot.{side}", f"toe.{side}", J[f"ball.{side}"], 0.07),
        ))
    return rules


def primary_regions(ob):
    """Capture the semantic starter group before discarding its hard weights."""
    names = {g.index: g.name for g in ob.vertex_groups}
    result = []
    for v in ob.data.vertices:
        if not v.groups:
            raise ValueError(f"{ob.name} has an unlabelled vertex {v.index}")
        group = max(v.groups, key=lambda item: item.weight)
        result.append(names[group.group])
    return result


def region_to_bone(name):
    if name.startswith("shoulder."):
        return name.replace("shoulder.", "clavicle.")
    if name.startswith("thumb."):
        return name.replace("thumb.", "hand.")
    return name


def soft_weights(anchor, point, rules):
    """Blend only anatomical neighbours of the source mesh's semantic region.

    Restricting candidates to neighbouring bones prevents a forearm near the
    torso, or a thigh near the other thigh, from inheriting unrelated motion.
    The smooth, normalized transition is deliberate; nearest-segment hard
    weights collapse visually when an elbow or knee bends.
    """
    values = {anchor: 1.0}
    for a, b, joint, radius in rules:
        if anchor != a and anchor != b:
            continue
        other = b if anchor == a else a
        distance = (point - joint).length
        if distance >= radius:
            continue
        neighbour = 1.0 - smoothstep01(distance / radius)
        values[other] = values.get(other, 0.0) + neighbour
    total = sum(values.values())
    return {name: value / total for name, value in values.items() if value / total > 1e-5}


def bind_mesh(ob, rig, rules, known_regions):
    labels = primary_regions(ob)
    for group in list(ob.vertex_groups):
        ob.vertex_groups.remove(group)
    names = {b.name for b in rig.data.bones if b.use_deform}
    groups = {name: ob.vertex_groups.new(name=name) for name in sorted(names)}
    assignments = {name: [] for name in names}
    blended = 0
    for v, label in zip(ob.data.vertices, labels):
        if label not in known_regions:
            raise ValueError(f"Unknown source region {label!r} on {ob.name}")
        anchor = region_to_bone(label)
        if anchor not in names:
            raise ValueError(f"Missing deform bone {anchor!r} for {ob.name}")
        weights = soft_weights(anchor, ob.matrix_world @ v.co, rules)
        blended += len(weights) > 1
        for name, value in weights.items():
            assignments[name].append((v.index, value))
    for name, items in assignments.items():
        for vertex_index, weight in items:
            groups[name].add([vertex_index], weight, "REPLACE")
    old = ob.modifiers.get("Hoplite_Skin")
    if old:
        ob.modifiers.remove(old)
    mod = ob.modifiers.new("Hoplite_Skin", "ARMATURE")
    mod.object = rig
    mod.use_vertex_groups = True
    mod.use_bone_envelopes = False
    mod.use_deform_preserve_volume = True
    ob.parent = rig
    print(f"bound {ob.name}: {len(ob.data.vertices)} vertices, {blended} blended")


def bind_mail_panels(ob):
    """Ease each skirt panel onto its thigh without ever following the shin.

    Top rings stay with the pelvis; lower rings get increasing thigh motion so
    the front/back slits can open in a stride. The two panels have independent
    seam vertices in the source mesh and therefore can move separately.
    """
    left_end = int(ob["left_panel_end"])
    groups = {name: ob.vertex_groups[name] for name in ("pelvis", "thigh.L", "thigh.R")}
    for v in ob.data.vertices:
        for group in ob.vertex_groups:
            group.remove([v.index])
        t = max(0.0, min(1.0, (0.88 - v.co.z) / 0.37))
        thigh_weight = 0.70 * smoothstep01(t)
        groups["pelvis"].add([v.index], 1.0 - thigh_weight, "REPLACE")
        if thigh_weight > 1e-6:
            side = "L" if v.index < left_end else "R"
            groups["thigh." + side].add([v.index], thigh_weight, "REPLACE")


QA_POSES = (
    # frame, description, bone rotations in armature-space degrees.
    (1, "neutral", {}),
    (8, "right_elbow", {"forearm.R": ((1, 0, 0), -70)}),
    (16, "left_knee", {"shin.L": ((1, 0, 0), 70)}),
    (24, "neutral", {}),
    (32, "left_shoulder", {"upper_arm.L": ((0, 1, 0), -60)}),
    (40, "neutral", {}),
    # Flex the thigh forward, then bend the knee the other way to keep the
    # lower leg roughly upright instead of driving a straight leg through the
    # mail skirt. This is a stride stress pose, not an authored walk frame.
    (48, "left_hip_stride", {"thigh.L": ((1, 0, 0), -45),
                            "shin.L": ((1, 0, 0), 45)}),
    (56, "neutral", {}),
    (64, "right_wrist", {"hand.R": ((1, 0, 0), -30)}),
    (72, "neutral", {}),
)


def bone_space_rotation(pb, armature_axis, degrees):
    """Express an anatomical armature-space axis in this bone's rest basis."""
    local_axis = pb.bone.matrix_local.to_3x3().inverted() @ Vector(armature_axis)
    return Quaternion(local_axis.normalized(), math.radians(degrees))


def create_bend_action(rig):
    """Save isolated, anatomically directed bend tests with neutral resets."""
    names = ("forearm.R", "shin.L", "upper_arm.L", "thigh.L", "hand.R")
    bones = {name: rig.pose.bones[name] for name in names}
    for pb in bones.values():
        pb.rotation_mode = "QUATERNION"
    bpy.context.scene.frame_start = QA_POSES[0][0]
    bpy.context.scene.frame_end = QA_POSES[-1][0]
    for frame, _label, rotations in QA_POSES:
        for name, pb in bones.items():
            axis_angle = rotations.get(name)
            pb.rotation_quaternion = (bone_space_rotation(pb, *axis_angle)
                                      if axis_angle else Quaternion((1, 0, 0, 0)))
            pb.keyframe_insert(data_path="rotation_quaternion", frame=frame,
                               group="Joint bend QA")
    rig.animation_data.action.name = "Hoplite_Joint_Bend_QA"
    bpy.context.scene.frame_set(1)


def validate_weights(ob, rig):
    deform_bones = {b.name for b in rig.data.bones if b.use_deform}
    index_to_name = {g.index: g.name for g in ob.vertex_groups}
    max_error = 0.0
    blended = 0
    for vertex in ob.data.vertices:
        weights = [(index_to_name[g.group], g.weight) for g in vertex.groups if g.weight > 1e-6]
        total = sum(weight for _, weight in weights)
        max_error = max(max_error, abs(total - 1.0))
        if abs(total - 1.0) > 1e-4:
            raise AssertionError(f"{ob.name} vertex {vertex.index} weight sum {total}")
        if any(name not in deform_bones for name, _ in weights):
            raise AssertionError(f"{ob.name} vertex {vertex.index} uses a non-deform group")
        blended += len(weights) > 1
    if not any(m.type == "ARMATURE" and m.object == rig for m in ob.modifiers):
        raise AssertionError(f"{ob.name} has no Hoplite armature modifier")
    return {"vertices": len(ob.data.vertices), "blended_vertices": blended,
            "max_weight_sum_error": round(max_error, 8)}


def evaluated_positions(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    eval_ob = ob.evaluated_get(dg)
    mesh = eval_ob.to_mesh()
    try:
        return [tuple(v.co) for v in mesh.vertices]
    finally:
        eval_ob.to_mesh_clear()


def validate_deformation(body, coat, mail, rig):
    if rig.animation_data is None or rig.animation_data.action is None:
        raise AssertionError("Missing bend QA action")
    scene = bpy.context.scene
    scene.frame_set(1)
    neutral = {ob.name: evaluated_positions(ob) for ob in (body, coat, mail)}
    checks = {}
    for label, frame, ob in (("right_elbow", 8, body),
                             ("left_knee", 16, body),
                             ("left_shoulder", 32, coat),
                             ("left_hip_stride", 48, body),
                             ("left_hip_mail_panel", 48, mail),
                             ("right_wrist", 64, body)):
        scene.frame_set(frame)
        posed = evaluated_positions(ob)
        if len(posed) != len(neutral[ob.name]):
            raise AssertionError(f"Armature evaluation changed {ob.name} topology")
        shifts = [math.dist(a, b) for a, b in zip(neutral[ob.name], posed)]
        maximum = max(shifts)
        moving = sum(shift > 1e-3 for shift in shifts)
        if maximum < 0.02 or moving < 10:
            raise AssertionError(f"{label} did not deform {ob.name} (max {maximum:.5f} m)")
        checks[label] = {"frame": frame, "mesh": ob.name,
                         "max_vertex_shift_m": round(maximum, 5), "moving_vertices": moving}
    scene.frame_set(16)
    knee_skirt_shift = max(math.dist(a, b) for a, b in
                           zip(neutral[mail.name], evaluated_positions(mail)))
    if knee_skirt_shift > 0.005:
        raise AssertionError(f"Knee-only pose dragged mail skirt {knee_skirt_shift:.5f} m")
    checks["knee_skirt_isolation"] = {"frame": 16, "mesh": mail.name,
                                       "max_vertex_shift_m": round(knee_skirt_shift, 5)}
    scene.frame_set(1)
    return checks


def validate_all(rig):
    col = bpy.data.collections.get("Hoplite")
    if col is None:
        raise AssertionError("Missing main Hoplite collection")
    meshes = {ob.name: ob for ob in col.objects if ob.type == "MESH"}
    if set(meshes) != set(MESH_NAMES):
        raise AssertionError(f"Hoplite mesh set differs: {sorted(meshes)}")
    report = {"meshes": {name: validate_weights(meshes[name], rig) for name in MESH_NAMES}}
    report["deformation"] = validate_deformation(meshes["Body"], meshes["Coat"],
                                                  meshes["Mail"], rig)
    if report["meshes"]["Body"]["blended_vertices"] < 20:
        raise AssertionError("Body joint blends are unexpectedly sparse")
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=SOURCE_BLEND)
    parser.add_argument("--output", type=Path, default=RIG_BLEND)
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

    blend = args.output if args.validate_only else args.input
    if not blend.is_file():
        raise FileNotFoundError(blend)
    bpy.ops.wm.open_mainfile(filepath=str(blend.resolve()))
    J, regions = load_source_definitions()
    if args.validate_only:
        rig = bpy.data.objects.get("Hoplite_Rig")
        if rig is None:
            raise AssertionError("No Hoplite_Rig in saved rig file")
    else:
        if bpy.data.objects.get("Hoplite_Rig") is not None:
            raise AssertionError("Input already contains Hoplite_Rig; use the source hoplite.blend")
        rig = create_armature(J)
        col = bpy.data.collections["Hoplite"]
        meshes = {ob.name: ob for ob in col.objects if ob.type == "MESH"}
        if set(meshes) != set(MESH_NAMES):
            raise AssertionError(f"Unexpected source meshes: {sorted(meshes)}")
        rules = joint_rules(J)
        for name in MESH_NAMES:
            bind_mesh(meshes[name], rig, rules, regions)
        bind_mail_panels(meshes["Mail"])
        create_bend_action(rig)
    report = validate_all(rig)
    print("HOPLITE_RIG_VALIDATION=" + json.dumps(report, sort_keys=True))
    if not args.validate_only:
        bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()), compress=True)
        print("saved", args.output.resolve())


if __name__ == "__main__":
    main()
