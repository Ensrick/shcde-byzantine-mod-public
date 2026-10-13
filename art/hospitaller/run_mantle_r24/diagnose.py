"""Actual run surfaces, both weighted upper arms, and shield containment."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'combat_ready_slash_r17'))
from common_r17 import fit, frame, sha, dump


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--mantle', required=True)
    p.add_argument('--native', required=True)
    p.add_argument('--step', type=float)
    p.add_argument('--frames', type=float, nargs='+', default=[121, 124, 128, 132, 136, 140, 144, 148, 151])
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert a.step is None or 0 < a.step <= 1
    bpy.ops.wm.open_mainfile(filepath=str(a.source), load_ui=False, use_scripts=False)
    recipe=json.loads(a.source.with_name('bake.json').read_text())
    assert recipe['candidate_sha256']==sha(a.source)
    garment=next(g for g in recipe['garments'] if g['role']=='mantle')
    assert (a.mantle,a.native)==(garment['display'],garment['object']),'Wrong garment identity for source recipe'
    visible = [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.hide_render]
    for o in visible:
        o.hide_viewport = False
        o.hide_set(False)
    mantle = bpy.data.objects[a.mantle]
    assert mantle in visible,'Selected mantle is not the rendered garment'
    body = bpy.data.objects['Foot R1 | body']
    groups = {g.index: g.name for g in body.vertex_groups}
    selections = {}
    for side in ('Left', 'Right'):
        ids = {v.index for v in body.data.vertices if any(
            groups[g.group] in (f'mixamorig:{side}Shoulder', f'mixamorig:{side}Arm')
            and g.weight > .05 for g in v.groups)}
        selections[side] = ids
        assert ids
    pins = mantle.vertex_groups['R21 | sewn collar and both front ends'].index
    hard = {v.index for v in mantle.data.vertices if any(g.group == pins and g.weight > .99 for g in v.groups)}
    native = bpy.data.objects[a.native]
    cloth = next(m for m in native.modifiers if m.type == 'CLOTH')
    mask_name = cloth.collision_settings.vertex_group_object_collisions
    mask_index = native.vertex_groups[mask_name].index
    excluded = {v.index for v in native.data.vertices if any(g.group == mask_index and g.weight > 0 for g in v.groups)}
    shield_objects = [o for o in visible if o.name.startswith(('R9 board |', 'R9 support |', 'R6 shield |'))]
    assert shield_objects
    rows = []
    phases = np.arange(121, 241.001, a.step) if a.step else a.frames
    for phase in phases:
        frame(float(phase))
        surface = fit.evaluated(mantle)
        skin = fit.evaluated(body)
        assert len(skin[0]) == len(body.data.vertices)
        pairs = fit.crossings(*surface, *skin)
        n = len(mantle.data.vertices)
        original_ids = [set(v % n for v in face) for face in surface[1]]
        sides = {}
        for side, ids in selections.items():
            faces = {i for i, face in enumerate(skin[1]) if any(v in ids for v in face)}
            contacts = [(m, b) for m, b in pairs if b in faces]
            sides[side] = dict(pairs=len(contacts),
                fully_sewn=sum(original_ids[m] <= hard for m, _ in contacts),
                old_excluded=sum(original_ids[m] <= excluded for m, _ in contacts),
                mantle_faces=sorted({m for m, _ in contacts}))
        shield = {}
        for obj in shield_objects:
            shield_pairs = fit.crossings(*surface, *fit.evaluated(obj))
            shield[obj.name] = dict(pairs=len(shield_pairs), mantle_faces=sorted({m for m, _ in shield_pairs}))
        board_points, board_faces = fit.evaluated(bpy.data.objects['R9 board | templar_heater'])
        board_tree = BVHTree.FromPolygons(board_points, board_faces, all_triangles=True)
        inside = []
        for i, point in enumerate(surface[0]):
            nearest, normal, _, distance = board_tree.find_nearest(point)
            signed = (point-nearest).dot(normal)
            if signed < -1e-5:
                inside.append(dict(vertex=i, signed_nearest=float(signed), distance=float(distance)))
        rows.append(dict(frame=float(phase), body_pairs=len(pairs), upper_arm_shoulders=sides,
            shield=shield, shield_signed_inside=inside))
        print('R24 CONTACT',float(phase),'upper', {s: v['pairs'] for s,v in sides.items()},
            'shield',sum(v['pairs'] for v in shield.values()),'signed-inside',len(inside),flush=True)
    result = dict(source=str(a.source), source_sha256=sha(a.source), mantle=a.mantle,native=a.native,garment_identity_verified=True,
        collision_mask=dict(group=mask_name, vertices=len(excluded), hard_pins=len(hard)),
        body_selections={s:len(v) for s,v in selections.items()}, rows=rows,
        contacts_clear=all(not x['body_pairs'] and all(not v['pairs'] for v in x['shield'].values()) for x in rows),
        upper_arm_and_shield_clear=all(all(not v['pairs'] for v in x['upper_arm_shoulders'].values())
            and all(not v['pairs'] for v in x['shield'].values()) and not x['shield_signed_inside'] for x in rows),
        limitations=['Weighted Shoulder/Arm triangles at >.05, both sides, no centroid window; not all torso/neck contacts.',
            'Shield signed-nearest containment is a conservative diagnostic on the actual closed board, not a global proof.',
            'Whole/half phases do not prove continuous-time contacts. Numerical clearance is not author acceptance.'])
    dump(a.out, result)
    print('R24 DIAGNOSTIC COMPLETE',result['upper_arm_and_shield_clear'],flush=True)


if __name__ == '__main__':
    main()
