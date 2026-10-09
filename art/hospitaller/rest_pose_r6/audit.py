"""Fresh-open preservation, actual posed surfaces, grip mounts and helmet clearance."""
import argparse
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('native_fit', HERE.parent / 'mounted_posture_r14/fit.py')
fit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fit)
P = 'mixamorig:'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def signature(obj):
    mesh = obj.data
    record = dict(vertices=[list(v.co) for v in mesh.vertices], edges=[list(e.vertices) for e in mesh.edges],
        polygons=[list(p.vertices) for p in mesh.polygons], slots=[m.name if m else None for m in mesh.materials],
        material_indices=[p.material_index for p in mesh.polygons],
        uv={u.name: [list(d.uv) for d in u.data] for u in mesh.uv_layers})
    return hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()


def selection(body, terms, threshold=.5):
    groups = {g.index for g in body.vertex_groups if any(t in g.name for t in terms)}
    ids = {v.index for v in body.data.vertices if any(g.group in groups and g.weight > threshold for g in v.groups)}
    points, faces = fit.evaluated(body)
    triangles = [f for f in faces if set(f) <= ids]
    assert ids and triangles, (terms, len(ids), len(triangles))
    return points, triangles, dict(vertices=len(ids), triangles=len(triangles))


def head_gaps(shield, helmet):
    high = [p for p in shield if p.z > min(h.z for h in helmet)-.05]
    gaps = []
    for angle in (0,45):
        ca,sa = math.cos(math.radians(angle)),math.sin(math.radians(angle))
        hx = [p.x*ca+p.y*sa for p in helmet]
        sx = [p.x*ca+p.y*sa for p in high]
        gaps.append(1 if not sx else max(min(sx)-max(hx),min(hx)-max(sx)))
    return gaps


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.out.mkdir(parents=True, exist_ok=False)
    receipt = json.loads((args.candidate.parent / 'fit.json').read_text())
    assert sha(args.baseline) == receipt['source_sha256']
    assert sha(args.candidate) == receipt['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(args.baseline), load_ui=False, use_scripts=False)
    bpy.context.scene.frame_set(270)
    baseline_receipt = json.loads((args.baseline.parent/'fit.json').read_text())
    old_sp,old_sf = fit.evaluated(bpy.data.objects[baseline_receipt['shield_objects'][0]])
    old_hp,old_hf = fit.evaluated(bpy.data.objects['Helmet'])
    baseline_head = dict(projected_gaps=head_gaps(old_sp,old_hp),
        actual_crossings=len(fit.crossings(old_sp,old_sf,old_hp,old_hf)))
    protected = {o.name: signature(o) for o in bpy.data.objects if o.type == 'MESH'}
    original_actions = {a.name for a in bpy.data.actions}
    rig = bpy.data.objects['Templar']
    rest = {b.name: np.array(b.matrix_local) for b in rig.data.bones}
    fists = {b.name: np.array(b.rotation_quaternion) for b in rig.pose.bones
             if 'Hand' in b.name and not b.name.endswith('Hand')}
    bpy.ops.wm.open_mainfile(filepath=str(args.candidate), load_ui=False, use_scripts=False)
    scene, rig = bpy.context.scene, bpy.data.objects['Templar']
    scene.frame_set(270)
    assert all(n in bpy.data.objects and signature(bpy.data.objects[n]) == s for n,s in protected.items())
    assert all(np.array_equal(rest[b.name], np.array(b.matrix_local)) for b in rig.data.bones)
    assert original_actions <= {a.name for a in bpy.data.actions}
    assert all(np.max(np.abs(q-np.array(rig.pose.bones[n].rotation_quaternion))) < 1e-6 for n,q in fists.items())
    mount_errors = {}
    sword_ratios = {}
    for gear in receipt['gear']:
        obj = bpy.data.objects[gear['object']]
        assert signature(obj) == protected[gear['source']]
        desired = fit.world(rig, rig.pose.bones[P + gear['bone']]) @ Matrix(gear['mount'])
        mount_errors[obj.name] = float(np.max(np.abs(np.array(obj.matrix_world)-np.array(desired))))
        if gear['bone']=='RightHand':
            old = next(g for g in baseline_receipt['gear'] if g['object']==gear['source'])
            sword_ratios[obj.name] = [a/b for a,b in zip(Matrix(gear['mount']).to_scale(),Matrix(old['mount']).to_scale())]
    assert max(mount_errors.values()) < 2e-5
    body = bpy.data.objects['Foot R1 | body']
    bp, bf = fit.evaluated(body)
    hp, hf = fit.evaluated(bpy.data.objects['Helmet'])
    board_name = next(g['object'] for g in receipt['gear'] if g['object'].endswith('Shield_Main'))
    board = bpy.data.objects[board_name]
    sp, sf = fit.evaluated(board)
    contacts = dict(shield_helmet=len(fit.crossings(sp,sf,hp,hf)), shield_body=len(fit.crossings(sp,sf,bp,bf)))
    helmet_tree = BVHTree.FromPolygons(hp, hf, all_triangles=True)
    distances = [helmet_tree.find_nearest(p)[3] for p in sp]
    contacts['shield_vertex_to_helmet_min'] = min(distances)
    contacts['shield_top_z'] = max(p.z for p in sp)
    contacts['helmet_bottom_z'] = min(p.z for p in hp)
    projected_gaps = head_gaps(sp,hp)
    contacts['front_and_game_oblique_high_shield_gaps'] = projected_gaps
    hand, hand_faces, hand_counts = selection(body, ['RightHand'])
    sword_contacts = {}
    sword_bottom = math.inf
    for gear in receipt['gear']:
        if gear['bone'] != 'RightHand':
            continue
        obj = bpy.data.objects[gear['object']]
        p, f = fit.evaluated(obj)
        sword_bottom = min(sword_bottom, min(v.z for v in p))
        sword_contacts[obj.name] = dict(body=len(fit.crossings(p,f,bp,bf)),
            glove=len(fit.crossings(p,f,hand,hand_faces)), grip_expected='Hild_low' in obj.name)
    limbs = {}
    for side in ('Right', 'Left'):
        upper, lower, hand_bone = [rig.pose.bones[P+side+n] for n in ('Arm','ForeArm','Hand')]
        forearm = (fit.position(rig,lower,True)-fit.position(rig,lower)).normalized()
        hand_axis = (fit.position(rig,hand_bone,True)-fit.position(rig,hand_bone)).normalized()
        limbs[side] = dict(socket_gap=max((fit.position(rig,upper,True)-fit.position(rig,lower)).length,
            (fit.position(rig,lower,True)-fit.position(rig,hand_bone)).length),
            wrist_axis_angle=math.degrees(forearm.angle(hand_axis)),
            shoulder=list(fit.position(rig,upper)), elbow=list(fit.position(rig,lower)), wrist=list(fit.position(rig,hand_bone)))
    arm_regions = {}
    torso, torso_faces, torso_counts = selection(body, ['Spine', 'Hips'], .7)
    for side in ('Right', 'Left'):
        arm, arm_faces, counts = selection(body, [side+'ForeArm'], .65)
        arm_regions[side] = dict(**counts, torso_triangles=len(torso_faces),
            forearm_torso_crossings=len(fit.crossings(arm,arm_faces,torso,torso_faces)))
    garments = {}
    for role in ('mantle', 'cloak'):
        obj = bpy.data.objects.get('R6 | fitted static '+role) or bpy.data.objects.get('R6 | settled '+role)
        if obj:
            p, f = fit.evaluated(obj)
            garments[role] = dict(vertices=len(p), triangles=len(f),
                body_crossings=len(fit.crossings(p,f,bp,bf)), helmet_crossings=len(fit.crossings(p,f,hp,hf)),
                shield_crossings=len(fit.crossings(p,f,sp,sf)), live_cloth=any(m.type=='CLOTH' for m in obj.modifiers))
    result = dict(baseline_sha256=sha(args.baseline), candidate_sha256=sha(args.candidate),
        protected_meshes=len(protected), protected_rest_bones=len(rest), preserved_finger_bones=len(fists),
        preserved_source_actions=len(original_actions), rigid_mount_max_error=max(mount_errors.values()),
        whole_sword_scale_from_r5=receipt['whole_sword_factor_from_r5'], right_glove_selector=hand_counts,
        actual_entire_sword_scale_ratios=sword_ratios,baseline_helmet_coverage=baseline_head,
        contacts=contacts, sword_contacts=sword_contacts, sword_lowest_z=sword_bottom,
        limbs=limbs, forearm_torso_selectors=arm_regions, garment_surfaces=garments,
        scope='one static rest pose, not motion, all-shield variants, sprite export or author acceptance')
    (args.out / 'audit.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result), flush=True)
    assert contacts['shield_helmet'] == 0 and contacts['shield_vertex_to_helmet_min'] > .04
    assert all(abs(value-1.10)<1e-5 for ratios in sword_ratios.values() for value in ratios)
    assert min(projected_gaps) > .08
    assert contacts['shield_body'] == 0
    assert sword_bottom > .03
    assert all(row['grip_expected'] or (row['body'] == 0 and row['glove'] == 0) for row in sword_contacts.values())
    assert all(row['socket_gap'] < 2e-5 and row['wrist_axis_angle'] <= 31 for row in limbs.values())
    assert all(row['forearm_torso_crossings'] == 0 for row in arm_regions.values())


if __name__ == '__main__':
    main()
