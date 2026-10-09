"""Reopen source/candidate: actual hand-metal contact, positive separation and preservation."""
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
from probe import hand_surface, contact


def signature(obj):
    mesh = obj.data
    points = np.array([tuple(v.co) for v in mesh.vertices], dtype=np.float32)
    uv = np.array([tuple(d.uv) for layer in mesh.uv_layers for d in layer.data], dtype=np.float32)
    return hashlib.sha256(points.tobytes() + uv.tobytes() + json.dumps([list(p.vertices) for p in mesh.polygons]).encode()).hexdigest()


def poses(rig):
    return np.array([list(b.matrix_basis) for b in rig.pose.bones], dtype=np.float64)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--root', type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    r = json.loads((args.root / 'fit.json').read_text())
    candidate = args.root / 'foot_grip_r3.blend'
    assert hashlib.sha256(args.source.read_bytes()).hexdigest() == r['baseline_sha256']
    assert hashlib.sha256(candidate.read_bytes()).hexdigest() == r['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(args.source))
    source_meshes = {o.name:signature(o) for o in bpy.data.objects if o.type == 'MESH'}
    source_actions = set(bpy.data.actions.keys())
    source_action = bpy.data.objects['Templar'].animation_data.action.name
    base, baseline_metal = [], []
    for i in range(151):
        frame = 270 + i / 2
        bpy.context.scene.frame_set(int(frame), subframe=frame % 1)
        base.append(poses(bpy.data.objects['Templar']))
        if i % 10 == 0:
            hp,hf,selected = hand_surface(bpy.data.objects['Foot R1 | body'])
            counts = {}
            for suffix in ('blade015', 'Box056', 'Cylinder018', 'Cylinder019'):
                pp,pf = contact.evaluated(bpy.data.objects['Foot R2 | Type XIV | ' + suffix])
                counts[suffix] = len(contact.crossings(pp,pf,hp,hf))
            baseline_metal.append(dict(frame=frame, right_hand_vertices=len(selected), right_hand_faces=len(hf), crossings=counts))
    bpy.ops.wm.open_mainfile(filepath=str(candidate))
    rig,body = bpy.data.objects['Templar'],bpy.data.objects['Foot R1 | body']
    changes = [n for n,d in source_meshes.items() if signature(bpy.data.objects[n]) != d]
    lost = sorted(source_actions - set(bpy.data.actions.keys()))
    assert rig.animation_data.action.name == source_action
    pose_error = mount_error = 0
    minimum_gap = float('inf')
    contacts = []
    axis = Vector(r['original_grip_axis_in_hand'])
    groups = {g.index for g in body.vertex_groups if 'Hand' in g.name}
    nonhand = {v.index for v in body.data.vertices if sum(g.weight for g in v.groups if g.group in groups) < .1}
    for i in range(151):
        frame = 270 + i / 2
        bpy.context.scene.frame_set(int(frame), subframe=frame % 1)
        pose_error = max(pose_error,float(np.max(np.abs(base[i] - poses(rig)))))
        hand = rig.matrix_world @ rig.pose.bones['mixamorig:RightHand'].matrix
        inverse = hand.inverted()
        hp,hf,selected = hand_surface(body)
        hand_max = max((inverse @ hp[j]).dot(axis) for j in selected)
        guard = bpy.data.objects['Foot R3 | Type XIV | Box056']
        gp,gf = contact.evaluated(guard)
        gap = min((inverse @ v).dot(axis) for v in gp) - hand_max
        minimum_gap = min(minimum_gap,gap)
        for g in r['gear']:
            actual = bpy.data.objects[g['object']].matrix_world
            expected = hand @ Matrix(g['mount'])
            mount_error = max(mount_error,float(np.max(np.abs(np.array(actual)-np.array(expected)))))
        if i % 10 == 0:
            bp,bf = contact.evaluated(body)
            other = [f for f in bf if set(f) <= nonhand]
            assert other
            metal_hand, nonhand_contacts = {}, {}
            for suffix in ('blade015','Box056','Cylinder018','Cylinder019','leather grip'):
                pp,pf = contact.evaluated(bpy.data.objects['Foot R3 | Type XIV | ' + suffix])
                if suffix != 'leather grip':
                    metal_hand[suffix] = len(contact.crossings(pp,pf,hp,hf))
                nonhand_contacts[suffix] = len(contact.crossings(pp,pf,bp,other))
            grip,gripf = contact.evaluated(bpy.data.objects['Foot R3 | Type XIV | leather grip'])
            contacts.append(dict(frame=frame, right_hand_vertices=len(selected), right_hand_faces=len(hf),
                                 metal_hand_crossings=metal_hand, sword_nonhand_crossings=nonhand_contacts,
                                 grip_skin_surface_pairs=len(contact.crossings(grip,gripf,hp,hf)),
                                 guard_separating_plane_gap=gap))
    result = dict(status='PROPOSED partial equipment fitting, author review pending',
                  candidate_sha256=r['candidate_sha256'], half_frame_pose_and_guard_samples=151,
                  actual_contact_phases=len(contacts), baseline=baseline_metal, candidate=contacts,
                  baseline_max_guard_hand_crossings=max(c['crossings']['Box056'] for c in baseline_metal),
                  baseline_max_blade_hand_crossings=max(c['crossings']['blade015'] for c in baseline_metal),
                  candidate_max_metal_hand_crossings=max(max(c['metal_hand_crossings'].values()) for c in contacts),
                  candidate_max_nonhand_crossings=max(max(c['sword_nonhand_crossings'].values()) for c in contacts),
                  minimum_guard_plane_gap=minimum_gap, actual_rig_basis_error=pose_error,
                  actual_hand_mount_error=mount_error, original_mesh_changes=changes, actions_lost=lost,
                  unchanged_rig_action=source_action,
                  limits=['Skin/leather contacts are reported separately; grasp compression/anatomical fit still requires rendered review.',
                          'Positive metal/hand separating plane checks containment of guard against actual selected hand, not every garment.',
                          'Existing shield and frozen cloth remain unresolved; no complete action approval.'])
    passed = (result['baseline_max_guard_hand_crossings'] > 0 and not changes and not lost and pose_error < 1e-7
              and mount_error < 1e-4 and minimum_gap > .006 and result['candidate_max_metal_hand_crossings'] == 0
              and result['candidate_max_nonhand_crossings'] == 0)
    result['bounded_hand_metal_gate'] = 'PASS' if passed else 'FAIL'
    (args.root / 'audit.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('baseline','candidate')}, indent=2), flush=True)
    assert passed, 'Retain failed candidate and inspect actual contacts; do not publish it as corrected'


if __name__ == '__main__':
    main()
