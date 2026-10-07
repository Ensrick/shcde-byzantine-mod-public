"""Fresh reopen: bounded motion preservation, storage support and body crossings."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'mounted_posture_r14'))
import fit
p = argparse.ArgumentParser()
p.add_argument('--source', type=Path, required=True)
p.add_argument('--candidate', type=Path, required=True)
p.add_argument('--pickup', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--poses-only', action='store_true')
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
pickup = json.loads(a.pickup.read_text())
assert pickup['candidate_sha256'] == sha(a.candidate)
changed = set(pickup['changed_bones'])

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()

def mesh(obj):
    m = obj.data
    result = dict(vertices=[list(v.co) for v in m.vertices], polygons=[list(f.vertices) for f in m.polygons],
                  weights=[[(g.group, g.weight) for g in v.groups] for v in m.vertices],
                  uv={u.name: [list(v.uv) for v in u.data] for u in m.uv_layers})
    if m.shape_keys:
        result['shape_keys'] = {}
        for key in m.shape_keys.key_blocks:
            co = np.empty(len(key.data) * 3, dtype=np.float32)
            key.data.foreach_get('co', co)
            result['shape_keys'][key.name] = hashlib.sha256(co.tobytes()).hexdigest()
    return digest(result)

def action(act):
    return digest([[f.data_path, f.array_index, [[list(k.co), k.interpolation, list(k.handle_left), list(k.handle_right)] for k in f.keyframe_points]]
        for layer in act.layers for strip in layer.strips for bag in strip.channelbags for f in bag.fcurves])

def rest(rig):
    return digest({b.name: dict(matrix=[list(r) for r in b.matrix_local], parent=b.parent.name if b.parent else None)
                   for b in rig.data.bones})

bpy.ops.wm.open_mainfile(filepath=str(a.source))
scene = bpy.context.scene
rig = bpy.data.objects['Templar']
original = dict(meshes={o.name: mesh(o) for o in scene.objects if o.type == 'MESH'},
                actions={act.name: action(act) for act in bpy.data.actions}, rest=rest(rig))
fingers = [b.name for b in rig.pose.bones if 'Hand' in b.name and not b.name.endswith('Hand')]
for o in scene.objects:
    if o.type == 'MESH':
        o.hide_viewport = True
        o.hide_set(True)
for name in ('R21 | sheathed longsword carrier', 'R21 transfer | Mounted lance shaft',
             'R21 transfer | R20 | enlarged mounted cataphract_kite_no_boss'):
    bpy.data.objects[name].hide_viewport = False
    bpy.data.objects[name].hide_set(False)
times = np.arange(1, 144.001, .5).tolist()
refs = {}
for time in times:
    scene.frame_set(int(time), subframe=time % 1)
    fit.update()
    refs[time] = dict(basis={b.name: np.array(b.matrix_basis) for b in rig.pose.bones},
                     carrier=np.array(bpy.data.objects['R21 | sheathed longsword carrier'].matrix_world),
                     lance=np.array(bpy.data.objects['R21 transfer | Mounted lance shaft'].matrix_world),
                     shield=np.array(bpy.data.objects['R21 transfer | R20 | enlarged mounted cataphract_kite_no_boss'].matrix_world))
assert float(np.abs(refs[1]['lance']-refs[144]['lance']).max()) > .01, 'Source prop evaluation is stale'
assert float(np.abs(refs[1]['shield']-refs[144]['shield']).max()) > .01, 'Source prop evaluation is stale'
bpy.ops.wm.open_mainfile(filepath=str(a.candidate))
scene = bpy.context.scene
rig = bpy.data.objects['Templar']
for o in scene.objects:
    o.hide_viewport = False
    o.hide_set(False)
for name, value in original['meshes'].items():
    assert mesh(bpy.data.objects[name]) == value, ('Mesh, UV, weights or frozen keys changed', name)
for name, value in original['actions'].items():
    assert action(bpy.data.actions[name]) == value, ('Original action modified', name)
assert rest(rig) == original['rest']
board = bpy.data.objects['R21 transfer | R20 | enlarged mounted cataphract_kite_no_boss']
targets = [bpy.data.objects[n] for n in ('R21 | transfer body and dependent drape',
           'R24 chest-carried shoulder mantle', 'R24 chest-carried back cape')]
max_protected = max_finger = max_scale_location = max_carrier = max_lance = max_endpoint = max_gap = max_step = max_stationary = 0
last = None
rows = []
scene.frame_set(1)
fit.update()
stored = np.array(board.matrix_world)
for time in times:
    scene.frame_set(int(time), subframe=time % 1)
    fit.update()
    for bone in rig.pose.bones:
        expected = refs[time]['basis'][bone.name]
        actual = np.array(bone.matrix_basis)
        difference = float(np.abs(expected - actual).max())
        if bone.name not in changed or not (83 < time < 111):
            max_protected = max(max_protected, difference)
        if bone.name in fingers:
            max_finger = max(max_finger, difference)
        max_scale_location = max(max_scale_location, float(np.abs(expected[:3,3] - actual[:3,3]).max()),
                                float(np.abs(np.linalg.norm(expected[:3,:3], axis=0) - np.linalg.norm(actual[:3,:3], axis=0)).max()))
    max_carrier = max(max_carrier, float(np.abs(refs[time]['carrier'] - np.array(bpy.data.objects['R21 | sheathed longsword carrier'].matrix_world)).max()))
    max_lance = max(max_lance, float(np.abs(refs[time]['lance'] - np.array(bpy.data.objects['R21 transfer | Mounted lance shaft'].matrix_world)).max()))
    if time >= 111:
        max_endpoint = max(max_endpoint, float(np.abs(refs[time]['shield'] - np.array(board.matrix_world)).max()))
    if time <= 101:
        max_stationary = max(max_stationary, float(np.abs(stored - np.array(board.matrix_world)).max()))
    for side in ('Left', 'Right'):
        for chain in (('Arm', 'ForeArm', 'Hand'), ('UpLeg', 'Leg', 'Foot')):
            for x, y in zip(chain, chain[1:]):
                max_gap = max(max_gap, (fit.position(rig, rig.pose.bones['mixamorig:'+side+x], True) - fit.position(rig, rig.pose.bones['mixamorig:'+side+y])).length)
    current = {name: rig.pose.bones[name].rotation_quaternion.copy() for name in changed}
    if last:
        max_step = max(max_step, max(math.degrees(2 * math.acos(min(1, abs(q.normalized().dot(last[name].normalized()))))) for name, q in current.items()))
    last = current
    if time % 1 or a.poses_only:
        continue
    pp, pf = fit.evaluated(board)
    shield_tree = BVHTree.FromPolygons(pp, pf, all_triangles=True)
    hits = {}
    for target in targets:
        tp, tf = fit.evaluated(target)
        if shield_tree.overlap(BVHTree.FromPolygons(tp, tf, all_triangles=True)):
            pairs = fit.crossings(pp, pf, tp, tf)
            if pairs:
                hits[target.name] = len(pairs)
    rows.append(dict(frame=int(time), shield_body_surface_pairs=hits))
    if time % 24 == 0:
        print('CHECK', time, flush=True)
report = dict(state='PROPOSED', source_sha256=sha(a.source), candidate_sha256=sha(a.candidate),
    preserved=dict(meshes=len(original['meshes']), original_actions=len(original['actions']), rest_bones=len(rig.data.bones), frozen_cloth_keys=True),
    pose_sample_count=len(times), surface_sample_count=len(rows), max_protected_basis_difference=max_protected,
    max_finger_basis_difference=max_finger, max_bone_location_scale_difference=max_scale_location,
    max_sword_carrier_world_difference=max_carrier, max_lance_world_difference=max_lance,
    max_held_endpoint_world_difference=max_endpoint, max_chain_gap_m=max_gap,
    max_left_chain_half_frame_step_degrees=max_step, max_stored_stationarity_difference=max_stationary,
    source_lance_first_last_difference=float(np.abs(refs[1]['lance']-refs[144]['lance']).max()),
    source_shield_first_last_difference=float(np.abs(refs[1]['shield']-refs[144]['shield']).max()),
    shield_body_contact_phases=sum(bool(row['shield_body_surface_pairs']) for row in rows), surfaces=rows,
    limitations=['Triangle crossings do not prove containment-free or margin-safe geometry',
                 'Intentional rim hand contact is included in the body intersections; regions not excluded',
                 'Frozen mantle/cape are inherited, not newly simulated or fitted',
                 'Sampled native continuity is not a universal anatomical range or visual approval'])
a.out.write_text(json.dumps(report, indent=2))
print('AUDIT', json.dumps({k:v for k,v in report.items() if k != 'surfaces'}), flush=True)
assert max_protected < 2e-5 and max_finger < 2e-5 and max_scale_location < 2e-5
assert max_carrier < 2e-5 and max_lance < 2e-5 and max_endpoint < 2e-5 and max_gap < 2e-5 and max_stationary < 2e-5
