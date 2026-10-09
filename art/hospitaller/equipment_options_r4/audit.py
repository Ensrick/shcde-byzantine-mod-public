"""Fresh-open source preservation and actual hand/metal separation in ready idle."""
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
spec = importlib.util.spec_from_file_location('r4_actual_hand', HERE.parent / 'foot_grip_r3/probe.py')
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


def signature(obj):
    mesh = obj.data
    a = np.array([tuple(v.co) for v in mesh.vertices], dtype='<f4').tobytes()
    b = np.array([tuple(d.uv) for layer in mesh.uv_layers for d in layer.data], dtype='<f4').tobytes()
    return hashlib.sha256(a + b + json.dumps([list(p.vertices) for p in mesh.polygons]).encode()).hexdigest()


def poses(rig):
    return np.array([list(b.matrix_basis) for b in rig.pose.bones], dtype=np.float64)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--root', type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    r = json.loads((args.root / 'fit.json').read_text())
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    source_meshes = {o.name: signature(o) for o in bpy.data.objects if o.type == 'MESH'}
    actions = set(bpy.data.actions.keys())
    action = bpy.data.objects['Templar'].animation_data.action.name
    reference = []
    for i in range(151):
        frame = 270 + i / 2
        bpy.context.scene.frame_set(int(frame), subframe=frame % 1)
        reference.append(poses(bpy.data.objects['Templar']))
    bpy.ops.wm.open_mainfile(filepath=str(args.root / 'foot_equipment_r4.blend'), load_ui=False, use_scripts=False)
    changed = [name for name, sig in source_meshes.items() if signature(bpy.data.objects[name]) != sig]
    lost_actions = sorted(actions - set(bpy.data.actions.keys()))
    rig, body = bpy.data.objects['Templar'], bpy.data.objects['Foot R1 | body']
    axis = Vector(r['sword_axis_in_hand'])
    max_pose = max_mount = 0
    minimum_gap = float('inf')
    minimum_pommel_gap = float('inf')
    contacts = []
    for i in range(151):
        frame = 270 + i / 2
        bpy.context.scene.frame_set(int(frame), subframe=frame % 1)
        max_pose = max(max_pose, float(np.max(np.abs(reference[i] - poses(rig)))))
        for gear in r['gear']:
            expected = rig.matrix_world @ rig.pose.bones['mixamorig:' + gear['bone']].matrix @ Matrix(gear['mount'])
            actual = bpy.data.objects[gear['object']].matrix_world
            max_mount = max(max_mount, float(np.max(np.abs(np.array(expected) - np.array(actual)))))
        if i % 10 != 0:
            continue
        right = rig.matrix_world @ rig.pose.bones['mixamorig:RightHand'].matrix
        inverse = right.inverted()
        hp, hf, chosen = probe.hand_surface(body)
        hand_max = max((inverse @ hp[j]).dot(axis) for j in chosen)
        hand_min = min((inverse @ hp[j]).dot(axis) for j in chosen)
        crossing = {}
        for name in r['sword_objects']:
            if name.endswith('Hild_low'):
                continue
            pp, pf = probe.contact.evaluated(bpy.data.objects[name])
            crossing[name] = len(probe.contact.crossings(pp, pf, hp, hf))
            if name.endswith('Guard_low'):
                gap = min((inverse @ v).dot(axis) for v in pp) - hand_max
                minimum_gap = min(minimum_gap, gap)
            if 'octagonal pommel' in name:
                minimum_pommel_gap = min(minimum_pommel_gap, hand_min - max((inverse @ v).dot(axis) for v in pp))
        contacts.append(dict(frame=frame, hand_vertices=len(chosen), hand_faces=len(hf), metal_hand_crossings=crossing))
    report = dict(status='PROPOSED; rendered review and author verdict remain necessary', original_meshes_changed=changed,
        lost_source_actions=lost_actions, rig_action_unchanged=rig.animation_data.action.name == action,
        half_frame_pose_and_mount_samples=151, actual_hand_contact_phases=len(contacts), contacts=contacts,
        max_rig_basis_error=max_pose, max_physical_mount_error=max_mount, minimum_guard_plane_gap=minimum_gap,
        minimum_pommel_plane_gap=minimum_pommel_gap,
        maximum_metal_hand_crossings=max(max(row['metal_hand_crossings'].values()) for row in contacts),
        coverage_limits=['No cloth rebake or full-action acceptance.', 'Other three shapes are paint-bank choices, not hand-fit approvals.',
                         'Shield/body contact needs separate rendered fitting review.'])
    passed = not changed and not lost_actions and report['rig_action_unchanged'] and max_pose < 1e-7 and max_mount < 1e-4 and minimum_gap > .006 and minimum_pommel_gap > .006 and report['maximum_metal_hand_crossings'] == 0
    report['bounded_sword_hand_gate'] = 'PASS' if passed else 'FAIL'
    (args.root / 'audit.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k != 'contacts'}), flush=True)
    assert passed, 'Preserve this candidate; inspect the failed gate before claiming a fit'


if __name__ == '__main__':
    main()
