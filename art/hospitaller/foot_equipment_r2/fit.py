"""Fit the selected Type XIV to the original grasp and audition coupled shield roll."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
sys.path.insert(0, str(ART / 'tools'))
import anim_cookbook as ac
sys.path.insert(0, str(HERE))
from probe_fit import principal, torso


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def put(keys, path, value, frame):
    for i, v in enumerate(value):
        keys.setdefault((path, i), []).extend((frame, v))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source-root', type=Path, required=True)
    p.add_argument('--sword-scene', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--roll', type=float, default=45)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    assert -60 <= args.roll <= 60, 'This bounded audition is not a clinical joint-limit certification.'
    args.out.mkdir(parents=True, exist_ok=False)
    source = args.source_root / 'foot_shield_frozen.blend'
    baseline = '86c9876f022bf9a3a7439f0bbf0fd574d286c5f743a67ed5ec3c4a591e978fb3'
    assert sha(source) == baseline
    r = json.loads((args.source_root / 'build.json').read_text())
    bpy.ops.wm.open_mainfile(filepath=str(source))
    scene, rig = bpy.context.scene, bpy.data.objects['Templar']
    scene.frame_set(270)
    rig_source_action = rig.animation_data.action
    rig_source_slot = rig.animation_data.action_slot
    rig_source_action.use_fake_user = True
    names = ['blade015', 'Box056', 'Box057', 'Cylinder018', 'Cylinder019']
    with bpy.data.libraries.load(str(args.sword_scene), link=False) as (available, appended):
        assert set(names) <= set(available.objects)
        appended.objects = list(names)
    sword_parts = appended.objects
    for obj, name in zip(sword_parts, names):
        scene.collection.objects.link(obj)
        obj.name = 'Foot R2 | Type XIV | ' + ('leather grip' if name == 'Box057' else name)
        obj.parent = None
        obj.animation_data_clear()
        obj.hide_render = obj.hide_viewport = False
        obj.hide_set(False)
    bpy.context.view_layer.update()
    imported_points = np.array([tuple(o.matrix_world @ v.co) for o in sword_parts for v in o.data.vertices])
    assert abs(np.ptp(imported_points[:, 2]) - 1) < 1e-4, 'Selected display scene must retain normalized world transforms'
    assert len(next(o for o in sword_parts if 'leather grip' in o.name).data.vertices) == 6786
    # Original disconnected purchased-sword components were identified in probe_fit.py.
    old_sword = bpy.data.objects['Foot R1 | one-handed sword']
    old_points = old_sword.data.vertices
    neighbors = [set() for v in old_points]
    for edge in old_sword.data.edges:
        a, b = edge.vertices
        neighbors[a].add(b)
        neighbors[b].add(a)
    remaining, components = set(range(len(neighbors))), {}
    while remaining:
        todo, part = [min(remaining)], set()
        while todo:
            i = todo.pop()
            if i in part:
                continue
            part.add(i)
            todo.extend(neighbors[i] - part)
        remaining -= part
        assert len(part) not in components
        components[len(part)] = sorted(part)
    assert set(components) == {80, 78, 49, 16}
    hand_world = rig.matrix_world @ rig.pose.bones['mixamorig:RightHand'].matrix
    old_local = hand_world.inverted() @ old_sword.matrix_world
    old_grip = [old_local @ old_points[i].co for i in components[80]]
    old_blade = [old_local @ old_points[i].co for i in components[49]]
    _, grip_axes = principal(old_grip)
    _, blade_axes = principal(old_blade)
    a = np.array([tuple(p) for p in old_grip])
    anchor = Vector((a.min(axis=0) + a.max(axis=0)) / 2)
    long_axis = Vector(grip_axes[0])
    if (Vector(np.mean(old_blade, axis=0)) - anchor).dot(long_axis) < 0:
        long_axis.negate()
    normal = Vector(blade_axes[2])
    normal -= long_axis * normal.dot(long_axis)
    normal.normalize()
    if normal.z < 0:
        normal.negate()
    width = normal.cross(long_axis).normalized()
    rotation = Matrix((width, normal, long_axis)).transposed().to_4x4()
    all_old = [old_local @ v.co for v in old_points]
    old_extent = max(p.dot(long_axis) for p in all_old) - min(p.dot(long_axis) for p in all_old)
    new_grip = next(o for o in sword_parts if 'leather grip' in o.name)
    new_points = np.array([tuple(new_grip.matrix_world @ v.co) for v in new_grip.data.vertices])
    new_anchor = Vector((new_points.min(axis=0) + new_points.max(axis=0)) / 2)
    grip_anchor_in_object = new_grip.matrix_world.inverted() @ new_anchor
    local_fit = Matrix.Translation(anchor) @ rotation @ Matrix.Scale(old_extent, 4) @ Matrix.Translation(-new_anchor)
    new_mounts = {o.name: local_fit @ o.matrix_world for o in sword_parts}
    old_sword.hide_render = old_sword.hide_viewport = True
    old_sword.hide_set(True)
    keys, gear_keys, previous = {}, {}, {}
    gear = [(bpy.data.objects[g['object']], g['bone'], Matrix(g['mount']))
            for g in r['gear'] if g['bone'] == 'LeftHand']
    for obj, _, _ in gear:
        if obj.animation_data and obj.animation_data.action:
            obj.animation_data.action.use_fake_user = True
    gear += [(o, 'RightHand', new_mounts[o.name]) for o in sword_parts]
    source_poses, contacts = [], []
    # Existing frame clocks, body and recovery are retained. Only forearm pronation changes.
    for i in range(151):
        frame = 270 + i / 2
        rig.animation_data.action = rig_source_action
        rig.animation_data.action_slot = rig_source_slot
        scene.frame_set(int(frame), subframe=frame % 1)
        source_poses.append({b.name: list(b.rotation_quaternion) for b in rig.pose.bones})
        forearm = rig.pose.bones['mixamorig:LeftForeArm']
        forearm.rotation_quaternion = forearm.rotation_quaternion @ Quaternion((0, 1, 0), math.radians(args.roll))
        bpy.context.view_layer.update()
        for pb in rig.pose.bones:
            q = pb.rotation_quaternion.copy()
            if pb.name in previous and q.dot(previous[pb.name]) < 0:
                q.negate()
            previous[pb.name] = q.copy()
            path = f'pose.bones["{pb.name}"]'
            put(keys, path + '.rotation_quaternion', q, frame)
            put(keys, path + '.location', pb.location, frame)
            put(keys, path + '.scale', pb.scale, frame)
        for obj, bone, mount in gear:
            obj.matrix_world = rig.matrix_world @ rig.pose.bones['mixamorig:' + bone].matrix @ mount
            obj.rotation_mode = 'QUATERNION'
            bpy.context.view_layer.update()
            q = obj.rotation_quaternion.copy()
            if obj.name in previous and q.dot(previous[obj.name]) < 0:
                q.negate()
            previous[obj.name] = q.copy()
            objkeys = gear_keys.setdefault(obj.name, {})
            for path, value in [('location', obj.location), ('rotation_quaternion', q), ('scale', obj.scale)]:
                put(objkeys, path, value, frame)
    ac.write_keys('Foot R2 | ready idle | coupled forearm roll', rig, keys)
    for obj, _, _ in gear:
        ac.write_keys(obj.name + ' | physical hand mount', obj, gear_keys[obj.name])
    scene.frame_set(270)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.file.pack_all()
    target = args.out / 'foot_equipment_r2.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
    np.savez_compressed(args.out / 'source_pose_reference.npz',
                        quaternions=np.array([[p[b.name] for b in rig.pose.bones] for p in source_poses]),
                        bones=np.array([b.name for b in rig.pose.bones]))
    receipt = dict(status='PROPOSED EQUIPMENT FIT; inherited frozen cloth and full-action visual review pending',
                   baseline_sha256=baseline, candidate_sha256=sha(target), sword_source_sha256=sha(args.sword_scene),
                   original_grip_component_vertices=80, original_blade_component_vertices=49,
                   original_grip_anchor_in_hand=list(anchor), source_grip_anchor=list(new_anchor),
                   grip_anchor_in_object=list(grip_anchor_in_object),
                   uniform_sword_scale=old_extent, forearm_roll_degrees=args.roll,
                   imported_display_extent=float(np.ptp(imported_points[:, 2])),
                   geometry_changes=0, original_finger_local_changes=0,
                   sword_objects=[o.name for o in sword_parts], frames=[270, 345], half_frame_samples=151,
                   gear=[dict(object=o.name, bone=b, mount=[list(row) for row in m]) for o, b, m in gear],
                   brown_grip_srgb='4a2816', limitations=['Inherited R1 frozen garments were not rebaked for changed forearm.',
                   'Existing cloth loop/contacts still OPEN.', 'Not a new attack or certified joint-limit solver.',
                   'No export or game installation.'])
    (args.out / 'fit.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print('FITTED', target.name, receipt['candidate_sha256'], 'uniform length', old_extent, flush=True)


if __name__ == '__main__':
    main()
