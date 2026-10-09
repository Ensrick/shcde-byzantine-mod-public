"""Fit usable Type XIV handle length to the preserved original fist, not its bbox center."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from probe import hand_surface
sys.path.insert(0, str(HERE.parents[1] / 'tools'))
import anim_cookbook as ac


def put(keys, path, value, frame):
    for i, v in enumerate(value):
        keys.setdefault((path, i), []).extend((frame, v))


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--probe', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--clearance', type=float, default=.012)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    assert .006 <= args.clearance <= .025
    args.out.mkdir(parents=True, exist_ok=False)
    assert sha(args.source) == 'a53628e87c4a8087726e0638833edc05fc14c8978f600893e6dab39bf2d9eb66'
    r2 = json.loads((args.source.parent / 'fit.json').read_text())
    probe = json.loads((args.probe / 'probe.json').read_text())
    bpy.ops.wm.open_mainfile(filepath=str(args.source))
    scene, rig = bpy.context.scene, bpy.data.objects['Templar']
    scene.frame_set(270)
    hand = rig.matrix_world @ rig.pose.bones['mixamorig:RightHand'].matrix
    axis = Vector(probe['grip_axis_in_hand'])
    hand_max = max(probe['hand_axis_range'])
    guard = next(p for p in probe['parts'] if p['name'].endswith('Box056'))
    delta = hand_max + args.clearance - guard['long_min']
    assert .06 < delta < .18, 'Unexpected scale or stale semantic selection'
    grip_info = next(p for p in probe['parts'] if p['name'].endswith('leather grip'))
    lo, hi = grip_info['long_min'], grip_info['long_max']
    pairs = []
    for g in r2['gear']:
        if g['object'] not in r2['sword_objects']:
            continue
        original = bpy.data.objects[g['object']]
        obj = original.copy()
        obj.data = original.data.copy()
        obj.name = original.name.replace('Foot R2', 'Foot R3')
        scene.collection.objects.link(obj)
        obj.animation_data_clear()
        mount = Matrix(g['mount'])
        if original.name.endswith(('blade015', 'Box056')):
            mount = Matrix.Translation(axis * delta) @ mount
        if original.name.endswith('leather grip'):
            # Lengthen only this editable grip; pommel seat, cross-section and blade shape stay fixed.
            inverse = mount.inverted()
            for vertex in obj.data.vertices:
                point = mount @ vertex.co
                t = (point.dot(axis) - lo) / (hi - lo)
                assert -.001 <= t <= 1.001
                vertex.co = inverse @ (point + axis * (delta * t))
            obj.data.update()
        original.hide_render = original.hide_viewport = True
        original.hide_set(True)
        obj.hide_render = obj.hide_viewport = False
        obj.hide_set(False)
        original.animation_data.action.use_fake_user = True
        pairs.append((obj, mount))
    keys, previous = {}, {}
    for i in range(151):
        frame = 270 + i / 2
        scene.frame_set(int(frame), subframe=frame % 1)
        hand = rig.matrix_world @ rig.pose.bones['mixamorig:RightHand'].matrix
        for obj, mount in pairs:
            obj.matrix_world = hand @ mount
            obj.rotation_mode = 'QUATERNION'
            q = obj.rotation_quaternion.copy()
            if obj.name in previous and q.dot(previous[obj.name]) < 0:
                q.negate()
            previous[obj.name] = q.copy()
            objkeys = keys.setdefault(obj.name, {})
            for path, values in [('location', obj.location), ('rotation_quaternion', q), ('scale', obj.scale)]:
                put(objkeys, path, values, frame)
    for obj, _ in pairs:
        ac.write_keys(obj.name + ' | original fist physical mount', obj, keys[obj.name])
    scene.frame_set(270)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.file.pack_all()
    file = args.out / 'foot_grip_r3.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(file), compress=True)
    receipt = dict(status='PROPOSED sword fit only; existing shield/cloth unresolved',
                   baseline_sha256=sha(args.source), candidate_sha256=sha(file),
                   blade_and_guard_axial_offset=delta, handle_longitudinal_scale=(hi - lo + delta) / (hi - lo),
                   proposed_guard_clearance=args.clearance, original_grip_axis_in_hand=list(axis),
                   blade_geometry_changes=0, guard_geometry_changes=0, palm_and_finger_changes=0,
                   original_rig_or_body_changes=0, grip_vertices_edited=6786,
                   pommel_seat_moved=False, brown_material_changed=False,
                   gear=[dict(object=o.name, bone='RightHand', mount=[list(row) for row in m]) for o,m in pairs],
                   frames=[270,345], samples=151,
                   limitations=['Source handle length change is a proposed equipment fitting, not author-approved proportions.',
                                'The inherited shield and frozen garments are not accepted.',
                                'No new combat actions, sprites or game installation.'])
    (args.out / 'fit.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print('SAVED', file.name, receipt['candidate_sha256'], 'guard shift', delta, flush=True)


if __name__ == '__main__':
    main()
