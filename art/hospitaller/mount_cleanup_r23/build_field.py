"""Common measured limb/prop release field on both frozen R22 garments."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent/'mounted_posture_r14'))
import fit
sys.path.insert(0, str(Path(__file__).resolve().parent))
from local_search import solve
import bpy
import numpy as np
from mathutils import Vector

sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
p = argparse.ArgumentParser()
p.add_argument('--source', type=Path, required=True)
p.add_argument('--native-samples', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--frames', type=int, nargs='*')
p.add_argument('--search', action='store_true')
a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
assert sha(a.source) == '58f2db1c8520e47d74249030c5005c0e56732ab742f6cfc118eec3a72f1016a5'
assert sha(a.native_samples) == '5aefb902c6b5c818249089e4aeac4a470d43cbf3a7962b43b2a66311efd6db55'
a.out.mkdir(parents=True, exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(a.source))
scene = bpy.context.scene
for obj in scene.objects:
    obj.hide_viewport = False
    obj.hide_set(False)
bank = json.loads(scene['r12_bank'])
roles = ('back cape', 'shoulder mantle')
old = {r: bpy.data.objects[bank['copies']['Hospitaller R11 | '+r]] for r in roles}
body = bpy.data.objects['R21 | transfer body and dependent drape']
rig = bpy.data.objects['Templar']
native = np.load(a.native_samples)
frames = np.array(a.frames or list(range(1, 145)))
fixed = {}
for role, obj in old.items():
    ix = native[role+'::embedding_indices']
    wt = native[role+'::embedding_weights']
    fixed[role] = np.sum(wt*(ix < (29 if role == 'shoulder mantle' else 41)), axis=1) > .999
    assert fixed[role].sum() > 40
body_names = [g.name for g in body.vertex_groups]
dominant = []
for vertex in body.data.vertices:
    groups = [g for g in vertex.groups if body_names[g.group].startswith('mixamorig:')]
    assert groups
    dominant.append(body_names[max(groups, key=lambda g: g.weight).group])
dominant = np.array(dominant)
anatomy = {}
for region in ('legs', 'Left_arm', 'Right_arm', 'Left_hand', 'Right_hand'):
    group = body.vertex_groups.get('R14 REGION '+region)
    if group is not None:
        anatomy[region] = np.array([any(g.group == group.index and g.weight > .99 for g in v.groups)
            for v in body.data.vertices])
assert anatomy['legs'].sum() > 300
named_regions = {g.name.removeprefix('R14 REGION '):
    {v.index for v in body.data.vertices if any(w.group == g.index and w.weight > .99 for w in v.groups)}
    for g in body.vertex_groups if g.name.startswith('R14 REGION ')}
weapons = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render and 'sheathed ' in o.name]
assert {o.name for o in weapons} == {'R21 | sheathed longsword carrier',
    'R21 | sheathed SwordBlade_low', 'R21 | sheathed SwordGrip_low',
    'R21 | sheathed SwordGuard_low', 'R21 | sheathed SwordPommel_low'}
before = {r: [] for r in roles}
after = {r: [] for r in roles}
reports = []


def region_field(points, start, end, measured, padding=.008):
    axis = end-start
    length2 = np.dot(axis, axis)
    assert length2 > 1e-8
    t = np.clip((points-start)@axis/length2, 0, 1)
    center = start+t[:, None]*axis
    radial = points-center
    distance = np.linalg.norm(radial, axis=1)
    mt = np.clip((measured-start)@axis/length2, 0, 1)
    mr = np.linalg.norm(measured-(start+mt[:, None]*axis), axis=1)
    # Radius profile comes from the currently displayed region, not a generic
    # inflated anatomy capsule. Keep its measured slices and limited influence.
    knots = np.linspace(0, 1, 13)
    radii = []
    for k in knots:
        selected = mr[np.abs(mt-k) < .13]
        if not len(selected):
            selected = mr[[np.argmin(np.abs(mt-k))]]
        radii.append(float(selected.max()))
    radius = np.interp(t, knots, radii)+padding
    reach = .09
    penetration = np.maximum(radius-distance, 0)
    outer = np.clip(1-(distance-radius)/reach, 0, 1)
    shift = np.where(distance < radius, penetration+.009,
        .009*outer*outer*(3-2*outer))
    shift = np.minimum(shift, .12)
    delta = radial/np.maximum(distance, 1e-9)[:, None]*shift[:, None]
    return delta, dict(measured_vertices=len(measured), radius_profile_m=radii,
        maximum_field_shift_m=float(shift.max()))


for frame in frames:
    scene.frame_set(int(frame))
    bp, bf = fit.evaluated(body)
    bp_arr = np.array(bp)
    surfaces = {r: fit.evaluated(o) for r, o in old.items()}
    if a.search:
        regions = {name: [face for face in bf if set(face) <= ids] for name, ids in named_regions.items()}
        assert all(len(regions[n]) > 100 for n in ('legs', 'Right_arm', 'Left_arm'))
        obstacles = [fit.evaluated(o) for o in weapons]
        shield = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render and 'cataphract_kite_no_boss' in o.name]
        obstacles += [fit.evaluated(o) for o in shield]
        corrected, metrics = solve(surfaces, bp, bf, regions, fixed, obstacles)
        for role in roles:
            before[role].append(np.array(surfaces[role][0]))
            after[role].append(corrected[role])
        reports.append(dict(frame=int(frame), **metrics))
        print('SCORED_FIELD', frame, metrics['before'], metrics['after'], flush=True)
        continue
    corrected = {r: np.array(s[0]) for r, s in surfaces.items()}
    crossed = set()
    contacts_before = {}
    for role, (points, faces) in surfaces.items():
        pairs = fit.crossings(points, faces, bp, bf)
        contacts_before[role] = len(pairs)
        for first, second in pairs:
            crossed.update(dominant[list(bf[second])])
    fields = []
    for name in sorted(crossed):
        selected = dominant == name
        if any(part in name for part in ('UpLeg', 'Leg', 'Foot', 'ToeBase')):
            selected &= anatomy['legs']
        elif 'Arm' in name:
            selected &= anatomy['Left_arm' if 'Left' in name else 'Right_arm']
        ids = np.flatnonzero(selected)
        if len(ids) < 8:
            continue
        bone = rig.pose.bones[name]
        start = np.array(rig.matrix_world@bone.head)
        end = np.array(rig.matrix_world@bone.tail)
        for role in roles:
            delta, metrics = region_field(corrected[role], start, end, bp_arr[ids])
            delta[fixed[role]] = 0
            corrected[role] += delta
        fields.append(dict(bone=name, **metrics))
    # The same radial field reaches both cloth layers around the actual sheath
    # assembly; no independent garment normal can reverse their ordering.
    carrier = bpy.data.objects['R21 | sheathed longsword carrier']
    cp, cf = fit.evaluated(carrier)
    wp = np.array(cp)
    center = np.array(cp).mean(axis=0)
    _, _, basis = np.linalg.svd(np.array(cp)-center, full_matrices=False)
    span = (np.array(cp)-center)@basis[0]
    start, end = center+basis[0]*span.min(), center+basis[0]*span.max()
    if any(fit.crossings([Vector(v) for v in corrected[r]], surfaces[r][1], *fit.evaluated(o)) for r in roles for o in weapons):
        for role in roles:
            delta, metrics = region_field(corrected[role], start, end, wp, padding=.010)
            delta[fixed[role]] = 0
            corrected[role] += delta
        fields.append(dict(prop='sheathed longsword assembly', **metrics))
    contacts_after = {r: len(fit.crossings([Vector(v) for v in corrected[r]], surfaces[r][1], bp, bf)) for r in roles}
    layer_before = len(fit.crossings(*surfaces['back cape'], *surfaces['shoulder mantle']))
    layer_after = len(fit.crossings([Vector(v) for v in corrected['back cape']], surfaces['back cape'][1],
        [Vector(v) for v in corrected['shoulder mantle']], surfaces['shoulder mantle'][1]))
    for role in roles:
        before[role].append(np.array(surfaces[role][0]))
        after[role].append(corrected[role])
    reports.append(dict(frame=int(frame), body_before=contacts_before, body_after=contacts_after,
        layer_before=layer_before, layer_after=layer_after, measured_fields=fields))
    print('COMMON_FIELD', frame, contacts_before, contacts_after, 'layers', layer_before, layer_after, flush=True)

arrays = dict(frames=frames)
for role in roles:
    source = np.array(before[role])
    posed = np.array(after[role])
    delta = posed-source
    if len(frames) == 144:
        filtered = np.zeros_like(delta)
        for offset, weight in zip(range(-2, 3), np.array([1, 4, 6, 4, 1])/16):
            filtered += weight*delta[np.clip(np.arange(144)+offset, 0, 143)]
        posed = source+filtered
    arrays[role+'::before'] = source.astype(np.float32)
    arrays[role+'::display'] = posed.astype(np.float32)
    arrays[role+'::fixed'] = fixed[role]
    for suffix in ('embedding_indices', 'embedding_weights'):
        arrays[role+'::'+suffix] = native[role+'::'+suffix]
    obj = old[role].copy()
    obj.data = old[role].data.copy()
    scene.collection.objects.link(obj)
    obj.name = 'R23 common-field '+role
    obj.animation_data_clear()
    obj.shape_key_clear()
    for modifier in list(obj.modifiers):
        obj.modifiers.remove(modifier)
    obj.data.vertices.foreach_set('co', posed[0].astype(np.float32).ravel())
    obj.shape_key_add(name='Basis')
    obj.data.shape_keys.use_relative = False
    for frame, co in zip(frames, posed):
        key = obj.shape_key_add(name=f'R23 contact release {frame:03d}')
        key.interpolation = 'KEY_LINEAR'
        key.data.foreach_set('co', co.astype(np.float32).ravel())
        obj.data.shape_keys.eval_time = key.frame
        obj.data.shape_keys.keyframe_insert('eval_time', frame=int(frame))
    action = obj.data.shape_keys.animation_data.action
    action.name = 'R23 | mount | common cloth release '+role
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for key in fc.keyframe_points:
                        key.interpolation = 'LINEAR'
    old[role].hide_render = True
    obj.hide_render = False
    bank['copies']['Hospitaller R11 | '+role] = obj.name
scene['r12_bank'] = json.dumps(bank)
scene['r23_cleanup'] = json.dumps(dict(method='contact-scored common local translation fields' if a.search else 'common measured local limb/prop release fields',
    physics_rebaked=False, protected='source geometry/actions, UV/material/paint, sewn collars',
    frames=frames.tolist(), contact_review_pending=True))
scene.frame_set(1)
bpy.context.preferences.filepaths.save_version = 0
candidate = a.out/'crusader_mount_cleanup_r23.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate), compress=True)
np.savez_compressed(a.out/'cleanup_samples.npz', **arrays)
(a.out/'fit.json').write_text(json.dumps(reports, indent=2))
(a.out/'build.json').write_text(json.dumps(dict(state='PROPOSED', candidate=candidate.name,
    candidate_sha256=sha(candidate), source_sha256=sha(a.source), frames=frames.tolist(), fps=24,
    samples_sha256=sha(a.out/'cleanup_samples.npz'), fit_sha256=sha(a.out/'fit.json'),
    method='contact-scored shared local release; frozen display, not native physics' if a.search else 'common measured release fields, frozen authored display correction; not native physics',
    temporal_filter_frames=5 if len(frames) == 144 else 0, source_actions_untouched=True), indent=2))
print('BUILD_DONE', candidate, flush=True)
