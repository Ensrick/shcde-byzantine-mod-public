"""Read-only baseline shield/torso gate and coupled forearm-roll audition."""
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
sys.path.insert(0, str(HERE.parent / 'mounted_posture_r14'))
import fit


def torso(body):
    groups = {g.index for g in body.vertex_groups if any(n in g.name for n in ('Spine', 'Hips'))}
    arms = {g.index for g in body.vertex_groups if any(n in g.name for n in ('Arm', 'Hand'))}
    ids = {v.index for v in body.data.vertices
           if sum(g.weight for g in v.groups if g.group in groups) > .5
           and sum(g.weight for g in v.groups if g.group in arms) < .35}
    points, faces = fit.evaluated(body)
    assert len(points) == len(body.data.vertices), 'Need evaluated-group transfer for changed topology'
    faces = [f for f in faces if set(f) <= ids]
    assert faces and len(ids) > 20, 'Empty selector cannot pass'
    return points, faces, len(ids)


def principal(points):
    a = np.array([tuple(p) for p in points])
    center = a.mean(axis=0)
    _, _, vt = np.linalg.svd(a - center, full_matrices=False)
    return center, vt


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source-root', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.out.mkdir(parents=True, exist_ok=False)
    source = args.source_root / 'foot_shield_frozen.blend'
    expected = '86c9876f022bf9a3a7439f0bbf0fd574d286c5f743a67ed5ec3c4a591e978fb3'
    assert hashlib.sha256(source.read_bytes()).hexdigest() == expected
    r = json.loads((args.source_root / 'build.json').read_text())
    bpy.ops.wm.open_mainfile(filepath=str(source))
    scene, rig = bpy.context.scene, bpy.data.objects['Templar']
    scene.frame_set(270)
    body = bpy.data.objects[r['body']]
    board = bpy.data.objects[r['gear'][0]['object']]
    forearm = rig.pose.bones['mixamorig:LeftForeArm']
    old = forearm.rotation_quaternion.copy()
    for degrees in range(-90, 91, 15):
        forearm.rotation_quaternion = old @ Quaternion((0, 1, 0), math.radians(degrees))
        fit.update()
        for g in r['gear']:
            if g['bone'] == 'LeftHand':
                bpy.data.objects[g['object']].matrix_world = rig.matrix_world @ rig.pose.bones['mixamorig:LeftHand'].matrix @ Matrix(g['mount'])
        fit.update()
        bp, bf, n = torso(body)
        sp, sf = fit.evaluated(board)
        center, axes = principal(sp)
        normal = axes[2]
        pairs = fit.crossings(sp, sf, bp, bf)
        print('ROLL', degrees, 'torso_crossings', len(pairs), 'normal', normal.tolist(), flush=True)
        if degrees == -90:
            rolls = []
        rolls.append(dict(degrees=degrees, torso_crossings=len(pairs), normal=normal.tolist(), center=center.tolist(),
                          torso_vertices=n, torso_faces=len(bf), shield_faces=len(sf)))
    scene.frame_set(270)
    fit.update()
    hand = rig.matrix_world @ rig.pose.bones['mixamorig:RightHand'].matrix
    sword = bpy.data.objects['Foot R1 | one-handed sword']
    points = [hand.inverted() @ p for p in fit.evaluated(sword)[0]]
    # Original component coordinates help identify the purchased handle/blade frame.
    neighbors = [set() for v in sword.data.vertices]
    for edge in sword.data.edges:
        a, b = edge.vertices
        neighbors[a].add(b)
        neighbors[b].add(a)
    remaining, parts = set(range(len(neighbors))), []
    while remaining:
        component, todo = set(), [min(remaining)]
        while todo:
            i = todo.pop()
            if i in component:
                continue
            component.add(i)
            todo.extend(neighbors[i] - component)
        remaining -= component
        a = np.array([tuple(points[i]) for i in component])
        parts.append(dict(vertices=len(component), hand_frame_bounds=[a.min(axis=0).tolist(), a.max(axis=0).tolist()]))
    report = dict(baseline_sha256=expected, roll_trials=rolls, source_sword_components=parts,
                  source_sword_hand_frame_vertices=[list(p) for p in points],
                  forearm_original_q=list(old), scope='Read-only frame270 fitting diagnosis; no candidate/approval.')
    (args.out / 'probe.json').write_text(json.dumps(report, indent=2) + '\n')
    print('SWORD_COMPONENTS', json.dumps(parts), flush=True)


if __name__ == '__main__':
    main()
