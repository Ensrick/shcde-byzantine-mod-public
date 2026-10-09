"""Reproduce actual R2 guard/glove contacts in the sword's source frame."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'mounted_posture_r14'))
import fit as contact


def hand_surface(body):
    group_ids = {g.index for g in body.vertex_groups if 'RightHand' in g.name}
    assert len(group_ids) >= 10, 'Palm AND original finger groups required'
    selection = {v.index for v in body.data.vertices
                 if sum(g.weight for g in v.groups if g.group in group_ids) > .5}
    points, faces = contact.evaluated(body)
    assert len(points) == len(body.data.vertices)
    chosen_faces = [f for f in faces if set(f) <= selection]
    assert len(selection) > 40 and len(chosen_faces) > 40
    return points, chosen_faces, selection


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.out.mkdir(parents=True, exist_ok=False)
    digest = hashlib.sha256(args.source.read_bytes()).hexdigest()
    assert digest == 'a53628e87c4a8087726e0638833edc05fc14c8978f600893e6dab39bf2d9eb66'
    bpy.ops.wm.open_mainfile(filepath=str(args.source))
    scene = bpy.context.scene
    scene.frame_set(270)
    rig, body = bpy.data.objects['Templar'], bpy.data.objects['Foot R1 | body']
    hand = rig.matrix_world @ rig.pose.bones['mixamorig:RightHand'].matrix
    hp, hf, selection = hand_surface(body)
    grip = bpy.data.objects['Foot R2 | Type XIV | leather grip']
    # The evaluation source is normalized blade-up along source world Z.
    config = json.loads((args.source.parent / 'fit.json').read_text())
    mount = next(g['mount'] for g in config['gear'] if g['object'] == grip.name)
    source_grip = Vector(config['source_grip_anchor'])
    target_grip = Vector(config['original_grip_anchor_in_hand'])
    # Recover the source normalized display frame through the fitted object's matrix.
    # A source-space coordinate has scale uniform_sword_scale in hand space.
    local_fit = hand.inverted() @ grip.matrix_world
    rotation = local_fit.to_3x3().normalized()
    axis = rotation.col[2].normalized()
    rows = []
    for obj in bpy.data.objects:
        if not obj.name.startswith('Foot R2 | Type XIV |'):
            continue
        pp, ff = contact.evaluated(obj)
        coords = np.array([tuple(hand.inverted() @ v) for v in pp])
        projection = coords @ np.array(axis)
        rows.append(dict(name=obj.name, vertices=len(pp), faces=len(ff),
                         guard_hand_crossings=len(contact.crossings(pp, ff, hp, hf)),
                         long_min=float(projection.min()), long_max=float(projection.max()),
                         hand_space_min=coords.min(axis=0).tolist(), hand_space_max=coords.max(axis=0).tolist()))
    hand_coords = np.array([tuple(hand.inverted() @ hp[i]) for i in sorted(selection)])
    old = bpy.data.objects['Foot R1 | one-handed sword']
    neighbors = [set() for _ in old.data.vertices]
    for edge in old.data.edges:
        a,b = edge.vertices
        neighbors[a].add(b)
        neighbors[b].add(a)
    remaining, old_grip = set(range(len(neighbors))), None
    while remaining:
        todo, part = [min(remaining)], set()
        while todo:
            i = todo.pop()
            if i in part:
                continue
            part.add(i)
            todo.extend(neighbors[i]-part)
        remaining -= part
        if len(part) == 80:
            old_grip = sorted(part)
    assert old_grip
    old_points = np.array([tuple(hand.inverted() @ old.matrix_world @ old.data.vertices[i].co) for i in old_grip])
    # Use the actual long axis and an orthonormal radial basis in the hand frame.
    radial_x = rotation.col[0].normalized()
    radial_y = axis.cross(radial_x).normalized()
    basis = np.array([tuple(radial_x),tuple(radial_y),tuple(axis)])
    new_grip_coords = np.array([tuple(hand.inverted() @ v) for v in contact.evaluated(grip)[0]])
    old_profile, new_profile = old_points @ basis.T, new_grip_coords @ basis.T
    report = dict(source_sha256=digest, frame=270, right_hand_vertices=len(selection), right_hand_faces=len(hf),
                  grip_axis_in_hand=list(axis), hand_axis_range=(hand_coords @ np.array(axis)).tolist(), parts=rows,
                  hand_bounds=[hand_coords.min(axis=0).tolist(), hand_coords.max(axis=0).tolist()],
                  original_80_vertex_grip_basis_bounds=[old_profile.min(axis=0).tolist(),old_profile.max(axis=0).tolist()],
                  new_grip_basis_bounds=[new_profile.min(axis=0).tolist(),new_profile.max(axis=0).tolist()],
                  basis_in_hand=basis.tolist(),
                  status='Baseline reproduction; hand excluded from R2 audit, not a passing fitting check')
    (args.out / 'probe.json').write_text(json.dumps(report, indent=2) + '\n')
    np.savez_compressed(args.out / 'surfaces.npz', hand=hand_coords,
                        original_grip=old_points,
                        **{r['name'].split(' | ')[-1]: np.array([tuple(hand.inverted() @ v) for v in contact.evaluated(bpy.data.objects[r['name']])[0]]) for r in rows})
    print(json.dumps({k:v for k,v in report.items() if k != 'hand_axis_range'}, indent=2))


if __name__ == '__main__':
    main()
