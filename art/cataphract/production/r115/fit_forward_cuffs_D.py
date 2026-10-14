"""Fit the source's actual right wrist using the R114 section/harmonic method."""
from pathlib import Path
from collections import Counter
import bpy, json, sys
import numpy as np
H = Path(__file__).resolve().parent; R = H.parents[3]; W = H / '_work/forward_cuffs_D'
W.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [str(R / 'art/cataphract/review/relaxed_idle_r109'), str(R / 'art/cataphract/review/wrist_connection_r111'),
               str(R.parent / 'shcde-mameluke-design/art/mameluke/design_r101')]
import native as n
from wrist_metrics import surface
from glove_profile import section, hull
# Reuse the exact pure skin/radius helpers; do not import an executing builder.
import ast
module = ast.parse((R / 'art/cataphract/review/variant_fit_finish_r114/fit.py').read_text(encoding='utf8'))
helpers = [x for x in module.body if isinstance(x, ast.FunctionDef) and x.name in ['skin', 'radius']]
exec(compile(ast.Module(body=helpers, type_ignores=[]), 'R114 actual fitting helpers', 'exec'))
base = n.read(H / 'forward_cuff_B_receipt.json'); path = R / base['scene']; assert n.sha(path) == base['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(path)); s = bpy.context.scene; s.frame_set(0); bpy.context.view_layer.update()
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']; hand = bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']
before = n.protected(); hand_hash = n.c.mesh_hash(hand)
w = np.array(rig.matrix_world @ rig.pose.bones['hand_r'].head); e = np.array(rig.matrix_world @ rig.pose.bones['lowerarm_r'].head)
axis = w - e; axis /= np.linalg.norm(axis); u = np.cross(axis, [0, 0, 1.]); u /= np.linalg.norm(u)
basis = np.array([axis, u, np.cross(axis, u)]).T
hq, ht, hr, hw = surface(hand); hp = (hq - w) @ basis
local = set(np.flatnonzero((hp[:, 0] > -.13) & (hp[:, 0] < .12) & (np.linalg.norm(hp[:, 1:], axis=1) < .12)))
hand_tri = np.array([x for x in ht if all(int(i) in local for i in x)], np.int32); assert len(hand_tri) > 30
patches = {}
for role, station, clearance in [('Torso', -.010, .002), ('boots', .006, .004)]:
    ob = next(o for o in s.objects if o.name.endswith('Full_Original_' + role)); original = np.array([v.co[:] for v in ob.data.vertices], np.float32)
    q, t, raw, weights = surface(ob); p = (q - w) @ basis; rad = np.linalg.norm(p[:, 1:], axis=1)
    ids = {i for i, ws in enumerate(weights) if sum(ws.get(x, 0) for x in ['lowerarm_r', 'hand_r', 'CAT_R1_ARM_R_Twist']) > .65 and p[i, 0] > -.24 and rad[i] < .11}
    faces = np.array([x for x in t if all(int(i) in ids for i in x)], np.int32); assert len(faces) > 10
    mapping, xyz, rawsets, lookup = {}, [], [], {}
    for i in sorted(ids):
        key = tuple(np.round(q[i], 5))
        if key not in mapping: mapping[key] = len(xyz); xyz.append(q[i]); rawsets.append(set())
        k = mapping[key]; lookup[i] = k; rawsets[k].add(int(raw[i]))
    xyz = np.array(xyz); weld_faces = np.array([[lookup[int(i)] for i in x] for x in faces], np.int32)
    edges = Counter()
    for face in weld_faces:
        for a, b in zip(face, np.roll(face, -1)):
            if a != b: edges[tuple(sorted([int(a), int(b)]))] += 1
    boundary = {i: set() for i in range(len(xyz))}
    for (a, b), count in edges.items():
        if count == 1: boundary[a].add(b); boundary[b].add(a)
    remaining = {i for i in boundary if boundary[i]}; loops = []; diagnostic = []
    while remaining:
        seen = {remaining.pop()}; queue = list(seen)
        while queue:
            for j in boundary[queue.pop()] - seen: seen.add(j); remaining.discard(j); queue.append(j)
        values = (xyz[list(seen)] - w) @ basis
        diagnostic.append({'points': len(seen), 'station': [float(values[:, 0].min()), float(values[:, 0].max())],
                           'radius': [float(np.linalg.norm(values[:, 1:], axis=1).min()), float(np.linalg.norm(values[:, 1:], axis=1).max())],
                           'raw_ids': sorted(set().union(*(rawsets[i] for i in seen)))})
        if len(seen) > 5 and values[:, 0].max() > -.10: loops.append(sorted(seen))
    (W / (role + '_boundaries.json')).write_text(json.dumps({'boundaries': diagnostic, 'selected_actual_points': len(ids), 'faces': len(faces)}, indent=2) + '\n', encoding='utf8')
    assert len(loops) == 1, (role, 'actual distal loops', [len(x) for x in loops])
    rim = loops[0]; values = (xyz - w) @ basis
    points = section(hq, hand_tri, w, axis, station); assert len(points) > 15
    profile = hull(((points - w) @ basis)[:, 1:]); center = (profile.min(0) + profile.max(0)) / 2
    old_center = values[rim, 1:].mean(0); targets = {}
    for i in rim:
        ray = values[i, 1:] - old_center; ray /= np.linalg.norm(ray)
        targets[i] = w + basis @ np.r_[station, center + ray * (radius(profile, center, ray) + clearance)] - xyz[i]
    adj = {i: set() for i in range(len(xyz))}
    for face in weld_faces:
        for a, b in zip(face, np.roll(face, -1)):
            if a != b: adj[int(a)].add(int(b)); adj[int(b)].add(int(a))
    free = [i for i in range(len(xyz)) if values[i, 0] > -.11 and i not in targets and adj[i]]; free_lookup = {i: k for k, i in enumerate(free)}
    matrix = np.zeros((len(free), len(free))); rhs = np.zeros((len(free), 3))
    for i, k in free_lookup.items():
        for j in adj[i]:
            weight = 1 / max(np.linalg.norm(xyz[i] - xyz[j]), .001); matrix[k, k] += weight
            if j in free_lookup: matrix[k, free_lookup[j]] -= weight
            elif j in targets: rhs[k] += weight * targets[j]
    solved = np.linalg.solve(matrix, rhs); deltas = dict(targets); deltas.update({i: solved[k] for i, k in free_lookup.items()})
    for i, delta in deltas.items():
        for rid in rawsets[i]:
            m = skin(ob, ob.data.vertices[rid]); assert np.abs((m @ np.r_[original[rid], 1])[:3] - xyz[i]).max() < 3e-6
            ob.data.vertices[rid].co = (np.linalg.inv(m) @ np.r_[xyz[i] + delta, 1])[:3]
    ob.data.update(); bpy.context.view_layer.update()
    final = np.array([v.co[:] for v in ob.data.vertices], np.float32); changed = np.flatnonzero(np.any(final != original, axis=1))
    patches[ob.name] = {'changed_vertex_ids': changed.tolist(), 'original': original[changed].tolist(), 'final': final[changed].tolist(),
                        'original_rim_ids': sorted(set().union(*(rawsets[i] for i in rim)))}
assert n.c.mesh_hash(hand) == hand_hash
after = n.protected()
for key, values in before.items(): assert all(after[key].get(name) == val for name, val in values.items() if key != 'meshes' or name not in patches), key
dest = W / 'Cataphract_Forward_Actual_Wrist_Cuffs_D.blend'; assert not dest.exists()
bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
record = dict(base, scene=dest.relative_to(R).as_posix(), scene_sha256=n.sha(dest), source_actual_right_patch=patches,
              actual_right_source=base['scene'], actual_right_source_sha256=base['scene_sha256'],
              scope='Source-specific actual right-hand section/hull and smooth existing cuff fit, original weights/UVs/fist/actions preserved; B left fitting retained. Complete saved-motion and visual gates pending.')
# Existing left/right gate validates coordinates listed in the union record.
for name, patch in patches.items():
    old = record['parts'][name]; union = sorted(set(old['changed_vertex_ids']) | set(patch['changed_vertex_ids']))
    co = {i: c for i, c in zip(old['changed_vertex_ids'], old['original'])}; co.update({i: c for i, c in zip(patch['changed_vertex_ids'], patch['original']) if i not in co})
    ob = bpy.data.objects[name]; old['changed_vertex_ids'] = union; old['original'] = [co[i] for i in union]; old['final'] = [list(ob.data.vertices[i].co) for i in union]
(H / 'forward_cuff_D_receipt.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf8')
print('## R115 actual source wrist D saved', n.sha(dest), flush=True)
