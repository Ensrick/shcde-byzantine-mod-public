"""Fit the new sword and first heater to existing physical hand frames, not new poses."""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from components import components
sys.path.insert(0, str(HERE.parents[1] / 'tools'))
import anim_cookbook as ac
spec = importlib.util.spec_from_file_location('r4_hand_probe', HERE.parent / 'foot_grip_r3/probe.py')
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


def principal(points):
    a = np.array([tuple(p) for p in points])
    center = a.mean(0)
    _, _, axes = np.linalg.svd(a - center, full_matrices=False)
    return Vector(center), [Vector(a) for a in axes]


def points(obj):
    return [obj.matrix_world @ v.co for v in obj.data.vertices]


def append(source, names):
    with bpy.data.libraries.load(str(source), link=False) as (available, loaded):
        loaded.objects = list(names)
    for obj in loaded.objects:
        bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    return loaded.objects


def put(keys, path, value, frame):
    for i, v in enumerate(value):
        keys.setdefault((path, i), []).extend((frame, v))


def sha(path):
    return hashlib.file_digest(path.open('rb'), 'sha256').hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--sword', type=Path, required=True)
    p.add_argument('--shields', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.out.mkdir(parents=True, exist_ok=False)
    assert sha(args.source) == 'a35af77d931d99ab4f94b78b760b5be8aaf71bac54fe3b8b683ecc6cd0490cb2'
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    scene, rig = bpy.context.scene, bpy.data.objects['Templar']
    scene.frame_set(270)
    right = rig.matrix_world @ rig.pose.bones['mixamorig:RightHand'].matrix
    old = bpy.data.objects['Foot R1 | one-handed sword']
    groups = {len(g): g for g in components(old.data)}
    assert set(groups) == {80, 78, 49, 16}
    old_mount = right.inverted() @ old.matrix_world
    old_grip = [old_mount @ old.data.vertices[i].co for i in groups[80]]
    old_blade = [old_mount @ old.data.vertices[i].co for i in groups[49]]
    old_coords = np.array([tuple(p) for p in old_grip])
    anchor = Vector((old_coords.min(0) + old_coords.max(0)) / 2)
    _, axes = principal(old_grip)
    axis = axes[0]
    if axis.dot(principal(old_blade)[0] - anchor) < 0:
        axis.negate()
    normal = principal(old_blade)[1][2]
    normal -= axis * normal.dot(axis)
    normal.normalize()
    if normal.z < 0:
        normal.negate()
    width = normal.cross(axis).normalized()
    rotation = Matrix((width, normal, axis)).transposed().to_4x4()
    old_extent = max((old_mount @ v.co).dot(axis) for v in old.data.vertices) - min((old_mount @ v.co).dot(axis) for v in old.data.vertices)
    parts = append(args.sword, ['Blade_low', 'Guard_low', 'Hild_low', 'R4 | Arming Sword D octagonal pommel'])
    grip = parts[2]
    pp = np.array([tuple(v) for v in points(grip)])
    source_anchor = Vector((pp.min(0) + pp.max(0)) / 2)
    transform = Matrix.Translation(anchor) @ rotation @ Matrix.Scale(old_extent, 4) @ Matrix.Translation(-source_anchor)
    mounts = {obj: transform @ obj.matrix_world for obj in parts}
    hp, hf, selected = probe.hand_surface(bpy.data.objects['Foot R1 | body'])
    hand_max = max((right.inverted() @ hp[i]).dot(axis) for i in selected)
    guard_min = min((mounts[parts[1]] @ v.co).dot(axis) for v in parts[1].data.vertices)
    offset = max(0, hand_max + .012 - guard_min)
    assert offset < .10, 'Unexpected grasp; do not relocate the weapon far outside the palm'
    for obj in parts:
        mounts[obj] = Matrix.Translation(axis * offset) @ mounts[obj]
        obj.name = 'Foot R4 | ' + obj.name
        obj.hide_render = obj.hide_viewport = False
        obj.hide_set(False)
    hand_min = min((right.inverted() @ hp[i]).dot(axis) for i in selected)
    pommel = parts[3]
    pommel_top = max((mounts[pommel] @ v.co).dot(axis) for v in pommel.data.vertices)
    pommel_shift = max(0, pommel_top - hand_min + .012)
    assert pommel_shift < .20, 'Inspect an unexpectedly large grip extension before proceeding'
    grip_coords = [mounts[grip] @ v.co for v in grip.data.vertices]
    lo, hi = min(p.dot(axis) for p in grip_coords), max(p.dot(axis) for p in grip_coords)
    inverse = mounts[grip].inverted()
    grip.data = grip.data.copy()
    for vertex, point in zip(grip.data.vertices, grip_coords):
        t = (hi - point.dot(axis)) / (hi - lo)
        vertex.co = inverse @ (point - axis * (pommel_shift * t))
    grip.data.update()
    mounts[pommel] = Matrix.Translation(-axis * pommel_shift) @ mounts[pommel]
    for obj in scene.objects:
        if obj.name.startswith(('Foot R2 | Type XIV', 'Foot R3 | Type XIV')):
            obj.hide_render = obj.hide_viewport = True
            obj.hide_set(True)
    shield_receipt = json.loads((args.shields.parent / 'shields.json').read_text())
    record = shield_receipt['shapes']['templar_heater']
    shield_parts = append(args.shields, record['objects'])
    board = shield_parts[0]
    authored_handle = next(o for o in shield_parts if o.name.endswith('| Handle'))
    ids = max(components(authored_handle.data), key=len)
    handle_points = [authored_handle.matrix_world @ authored_handle.data.vertices[i].co for i in ids]
    source_center, source_axes = principal(handle_points)
    source_z = source_axes[0]
    if source_z.z < 0:
        source_z.negate()
    source_y = Vector((0, 1, 0))
    source_z -= source_y * source_z.dot(source_y)
    source_z.normalize()
    source_basis = Matrix((source_y.cross(source_z).normalized(), source_y, source_z)).transposed()
    native_handle = bpy.data.objects['Foot R1 | heater fixed palm grip']
    target_center, target_axes = principal(points(native_handle))
    old_board = bpy.data.objects['Foot R1 | clean mounted heater']
    target_y = -old_board.matrix_world.to_3x3().col[1].normalized()
    target_z = target_axes[0]
    if target_z.dot(old_board.matrix_world.to_3x3().col[2]) < 0:
        target_z.negate()
    target_z -= target_y * target_z.dot(target_y)
    target_z.normalize()
    target_basis = Matrix((target_y.cross(target_z).normalized(), target_y, target_z)).transposed()
    old_board_points = np.array([tuple(v.co) for v in old_board.data.vertices])
    old_height = np.ptp(old_board_points[:, 2]) * old_board.matrix_world.to_scale().z
    shield_scale = old_height / record['height']
    shield_fit = Matrix.Translation(target_center) @ (target_basis @ source_basis.transposed()).to_4x4() @ Matrix.Scale(shield_scale, 4) @ Matrix.Translation(-source_center)
    left = rig.matrix_world @ rig.pose.bones['mixamorig:LeftHand'].matrix
    for obj in shield_parts:
        mounts[obj] = left.inverted() @ shield_fit @ obj.matrix_world
        obj.hide_render = obj.hide_viewport = False
        obj.hide_set(False)
    hidden_shields = []
    for obj in list(scene.objects):
        if obj.name.startswith('Foot R1 |') and ('heater' in obj.name.lower()):
            obj.hide_render = obj.hide_viewport = True
            obj.hide_set(True)
            hidden_shields.append(obj.name)
    gear = [(o, 'RightHand') for o in parts] + [(o, 'LeftHand') for o in shield_parts]
    keys, previous = {}, {}
    for i in range(151):
        frame = 270 + i / 2
        scene.frame_set(int(frame), subframe=frame % 1)
        for obj, bone in gear:
            obj.matrix_world = rig.matrix_world @ rig.pose.bones['mixamorig:' + bone].matrix @ mounts[obj]
            obj.rotation_mode = 'QUATERNION'
            q = obj.rotation_quaternion.copy()
            if obj.name in previous and q.dot(previous[obj.name]) < 0:
                q.negate()
            previous[obj.name] = q.copy()
            channels = keys.setdefault(obj.name, {})
            for path, values in [('location', obj.location), ('rotation_quaternion', q), ('scale', obj.scale)]:
                put(channels, path, values, frame)
    for obj, _ in gear:
        ac.write_keys(obj.name + ' | original physical hand mount', obj, keys[obj.name])
    scene.frame_set(270)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.file.pack_all()
    saved = args.out / 'foot_equipment_r4.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(saved), compress=True)
    receipt = dict(status='PROPOSED ready-idle equipment review; not full-action approval',
        source_sha256=sha(args.source), sword_sha256=sha(args.sword), shields_sha256=sha(args.shields), candidate_sha256=sha(saved),
        sword_scale=old_extent, sword_grip_axial_offset=offset, original_grip_anchor_in_hand=list(anchor),
        pommel_seat_axial_shift=-pommel_shift, grip_longitudinal_scale=(hi - lo + pommel_shift) / (hi - lo),
        grip_vertices_edited=len(grip.data.vertices), blade_and_guard_vertices_edited=0,
        sword_axis_in_hand=list(axis), sword_objects=[o.name for o in parts],
        shield='templar_heater', shield_scale=shield_scale, shield_handle_source_vertices=len(ids),
        shield_handle_alignment='Authored wooden handle principal frame aligned to existing palm-grip frame',
        shield_objects=[o.name for o in shield_parts], hidden_original_shields=hidden_shields,
        gear=[dict(object=o.name, bone=bone, mount=[list(row) for row in mounts[o]]) for o, bone in gear],
        samples=151, frames=[270, 345], body_or_finger_edits=0,
        limitations=['Other three shield shapes painted in the source bank; individual hand fitting follows selection review.',
                    'Inherited cloth remains frozen, not rebaked for changed equipment.',
                    'No attack changes, sprites, runtime menus or installation.'])
    (args.out / 'fit.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print('FITTED', json.dumps(receipt), flush=True)


if __name__ == '__main__':
    main()
