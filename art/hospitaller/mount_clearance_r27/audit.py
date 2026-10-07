"""Fresh-open preservation, native contacts, angle and sampled surface checks."""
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
p.add_argument('--build', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
build = json.loads(a.build.read_text())
assert build['source_sha256'] == sha(a.source) and build['candidate_sha256'] == sha(a.candidate)
controls = build['controls']

def curve(name, frame):
    for (lo, x), (hi, y) in zip(controls[name], controls[name][1:]):
        if lo <= frame <= hi:
            t = (frame - lo) / (hi - lo)
            return x + (y - x) * t * t * (3 - 2 * t)
    return controls[name][0][1] if frame < controls[name][0][0] else controls[name][-1][1]

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()

def mesh(o):
    m = o.data
    return digest(dict(vertices=[list(v.co) for v in m.vertices], polygons=[list(f.vertices) for f in m.polygons],
        weights=[[(g.group, g.weight) for g in v.groups] for v in m.vertices],
        uv={u.name:[list(v.uv) for v in u.data] for u in m.uv_layers}))

def action(act):
    return digest([[f.data_path, f.array_index, [[list(k.co), k.interpolation, list(k.handle_left), list(k.handle_right)] for k in f.keyframe_points]]
        for layer in act.layers for strip in layer.strips for bag in strip.channelbags for f in bag.fcurves])

def rest(rig):
    return digest({b.name: dict(matrix=[list(row) for row in b.matrix_local], head=list(b.head_local), tail=list(b.tail_local),
                               parent=b.parent.name if b.parent else None) for b in rig.data.bones})

bpy.ops.wm.open_mainfile(filepath=str(a.source))
scene = bpy.context.scene
rig = bpy.data.objects['Templar']
original = dict(meshes={o.name:mesh(o) for o in scene.objects if o.type == 'MESH'}, actions={act.name:action(act) for act in bpy.data.actions}, rest=rest(rig))
fingers = [b.name for b in rig.pose.bones if 'Hand' in b.name and not b.name.endswith('Hand')]
contacts = ['mixamorig:' + side + part for side in ('Left', 'Right') for part in ('Hand', 'Foot')]
for o in scene.objects:
    if o.type == 'MESH':
        o.hide_viewport = True
        o.hide_set(True)
refs = {}
frames = np.arange(1, 144.001, .5).tolist()
for frame in frames:
    scene.frame_set(int(frame), subframe=frame % 1)
    fit.update()
    refs[frame] = dict(contacts={name: np.array(fit.world(rig, rig.pose.bones[name])) for name in contacts},
        fingers={name: np.array(rig.pose.bones[name].matrix_basis) for name in fingers})
for o in scene.objects:
    o.hide_viewport = False
    o.hide_set(False)
scene.frame_set(144)
fit.update()
carrier = bpy.data.objects['R21 | sheathed longsword carrier']
relative = fit.world(rig, rig.pose.bones['mixamorig:Hips']).inverted() @ carrier.matrix_world
bpy.ops.wm.open_mainfile(filepath=str(a.candidate))
scene = bpy.context.scene
rig = bpy.data.objects['Templar']
for o in scene.objects:
    o.hide_viewport = False
    o.hide_set(False)
preserved = dict(meshes=len(original['meshes']), actions=len(original['actions']), rest_bones=len(rig.data.bones))
for name, value in original['meshes'].items():
    assert mesh(bpy.data.objects[name]) == value, ('mesh/uv/weight', name)
for name, value in original['actions'].items():
    assert action(bpy.data.actions[name]) == value, ('original action', name)
assert rest(rig) == original['rest']
carrier = bpy.data.objects['R21 | sheathed longsword carrier']
props = [carrier, *list(carrier.children)]
targets = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render and o not in props]
max_contact = max_fingers = max_gap = max_angle = max_endpoint = max_step = 0
minimum_z = 10
last = None
rows = []
shift = np.array(controls['shield_pickup_shift_m'])
for frame in frames:
    scene.frame_set(int(frame), subframe=frame % 1)
    fit.update()
    ref = refs[frame]
    for name, expected in ref['contacts'].items():
        expected = expected.copy()
        if name.endswith('Hand'):
            expected[:3, 3] += shift * curve('shield_reach', frame)
        max_contact = max(max_contact, float(np.abs(np.array(fit.world(rig, rig.pose.bones[name])) - expected).max()))
    max_fingers = max(max_fingers, max(float(np.abs(np.array(rig.pose.bones[name].matrix_basis) - expected).max()) for name, expected in ref['fingers'].items()))
    for side in ('Left', 'Right'):
        for chain in (('Arm', 'ForeArm', 'Hand'), ('UpLeg', 'Leg', 'Foot')):
            for proximal, distal in zip(chain, chain[1:]):
                max_gap = max(max_gap, (fit.position(rig, rig.pose.bones['mixamorig:' + side + proximal], True)
                    - fit.position(rig, rig.pose.bones['mixamorig:' + side + distal])).length)
    hip = fit.world(rig, rig.pose.bones['mixamorig:Hips'])
    new_relative = hip.inverted() @ carrier.matrix_world
    max_angle = max(max_angle, float(np.abs(np.array(new_relative)[:3, :3] - np.array(relative)[:3, :3]).max()))
    if frame in (1, 144):
        max_endpoint = max(max_endpoint, float(np.abs(np.array(new_relative) - np.array(relative)).max()))
    q = {b.name: b.rotation_quaternion.copy() for b in rig.pose.bones}
    if last:
        max_step = max(max_step, max(math.degrees(2 * math.acos(min(1, abs(quat.normalized().dot(last[name].normalized()))))) for name, quat in q.items()))
    last = q
    if frame % 1:
        continue
    surfaces = [(o.name, *fit.evaluated(o)) for o in targets]
    trees = [(name, BVHTree.FromPolygons(pp, ff, all_triangles=True), pp, ff) for name, pp, ff in surfaces]
    hits = {}
    for prop in props:
        pp, pf = fit.evaluated(prop)
        minimum_z = min(minimum_z, min(v.z for v in pp))
        tree = BVHTree.FromPolygons(pp, pf, all_triangles=True)
        for name, target, tp, tf in trees:
            if tree.overlap(target):
                pairs = fit.crossings(pp, pf, tp, tf)
                if pairs:
                    hits[prop.name + ' / ' + name] = len(pairs)
    rows.append(dict(frame=frame, contacts=hits))
    if int(frame) % 24 == 0:
        print('CHECK', frame, sum(hits.values()), flush=True)
result = dict(state='PROPOSED', source_sha256=sha(a.source), candidate_sha256=sha(a.candidate), preserved=preserved,
    half_frame_samples=len(frames), surface_samples=len(rows), contact_target_max_matrix_error=max_contact,
    finger_basis_max_matrix_error=max_fingers, connected_joint_max_gap_m=max_gap,
    standing_angle_max_matrix_error=max_angle, endpoint_mount_max_matrix_error=max_endpoint,
    native_control_max_half_frame_step_degrees=max_step, sheath_min_z_m=minimum_z,
    live_simulation=[(o.name, m.name) for o in scene.objects for m in o.modifiers if m.type in ('CLOTH', 'COLLISION') and (m.show_render or m.show_viewport)],
    contact_gate='FAIL' if any(row['contacts'] for row in rows) else 'PASS', contacts=rows,
    limitations=['Sampled triangle crossings only; no containment or continuous clearance certificate',
        'Original actions, base meshes/UV/weights and rest rig checked; materials, images and modified absolute cloth keys not fingerprinted here',
        'Native lengths/connectivity and motion steps are geometric diagnostics, not clinical anatomical limits',
        'Cloth checkpoint is rigid chest transport; no newly baked physics or whole-garment clearance certificate'])
a.out.write_text(json.dumps(result, indent=2))
print('AUDIT', json.dumps({k:v for k,v in result.items() if k != 'contacts'}), flush=True)
