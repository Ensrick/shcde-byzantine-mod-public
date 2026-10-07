"""Bounded cloth-only contact fitting on the frozen, unchanged R22 action."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent/'mounted_posture_r14'))
import fit
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SOURCE_SHA = '58f2db1c8520e47d74249030c5005c0e56732ab742f6cfc118eec3a72f1016a5'
SAMPLES_SHA = '5aefb902c6b5c818249089e4aeac4a470d43cbf3a7962b43b2a66311efd6db55'
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
p = argparse.ArgumentParser()
p.add_argument('--source', type=Path, required=True)
p.add_argument('--native-samples', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--frames', type=int, nargs='*')
p.add_argument('--iterations', type=int, default=10)
a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
assert sha(a.source) == SOURCE_SHA and sha(a.native_samples) == SAMPLES_SHA
a.out.mkdir(parents=True, exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(a.source))
scene = bpy.context.scene
for obj in scene.objects:
    obj.hide_viewport = False
    obj.hide_set(False)
bank = json.loads(scene['r12_bank'])
roles = ('back cape', 'shoulder mantle')
originals = {r: bpy.data.objects[bank['copies']['Hospitaller R11 | '+r]] for r in roles}
native = np.load(a.native_samples)
frames = np.array(a.frames or list(range(1, 145)), dtype=int)
arrays, rows, frozen = {}, [], {}
body = bpy.data.objects['R21 | transfer body and dependent drape']
rig = bpy.data.objects['Templar']
targets = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render and o not in originals.values()]
# All existing actual equipped geometry remains visible and untouched.
assert len(targets) > 25


def adjacency(mesh, n):
    edges = np.array([(e.vertices[0] % n, e.vertices[1] % n) for e in mesh.edges], dtype=int)
    edges = np.unique(np.sort(edges, axis=1), axis=0)
    edges = edges[edges[:, 0] != edges[:, 1]]
    src = np.r_[edges[:, 0], edges[:, 1]]
    dst = np.r_[edges[:, 1], edges[:, 0]]
    degree = np.bincount(dst, minlength=n)
    assert degree.min() > 0
    return src, dst, degree


def smooth(delta, adj, fixed, repeats=2):
    src, dst, degree = adj
    for _ in range(repeats):
        neighbor = np.zeros_like(delta)
        np.add.at(neighbor, dst, delta[src])
        delta = .65*delta+.35*neighbor/degree[:, None]
        delta[fixed] = 0
    return delta


def obstacle(obj):
    points, faces = fit.evaluated(obj)
    arr = np.array(points)
    axes = []
    if obj == body:
        names = ['Spine', 'Spine1', 'Spine2', 'Neck', 'Head']
        names += [side+part for side in ('Left', 'Right') for part in ('Arm', 'ForeArm', 'Hand', 'UpLeg', 'Leg')]
        axes = [(np.array(rig.matrix_world@rig.pose.bones['mixamorig:'+name].head),
                 np.array(rig.matrix_world@rig.pose.bones['mixamorig:'+name].tail)) for name in names]
    else:
        center = arr.mean(axis=0)
        _, _, basis = np.linalg.svd(arr-center, full_matrices=False)
        span = (arr-center)@basis[0]
        axes = [(center+basis[0]*span.min(), center+basis[0]*span.max())]
    face_axes = None
    if obj == body:
        face_axes = []
        for face in faces:
            weights = {}
            for index in face:
                for g in obj.data.vertices[index].groups:
                    name = obj.vertex_groups[g.group].name
                    if name.startswith('mixamorig:'):
                        weights[name] = weights.get(name, 0)+g.weight
            assert weights
            bone = rig.pose.bones[max(weights, key=weights.get)]
            face_axes.append((np.array(rig.matrix_world@bone.head), np.array(rig.matrix_world@bone.tail)))
    return dict(name=obj.name, points=points, faces=faces, face_axes=face_axes,
        tree=BVHTree.FromPolygons(points, faces, all_triangles=True), axes=axes)


def outward_normal(q, normal, axes):
    q = np.array(q)
    centers = []
    for start, end in axes:
        axis = end-start
        u = np.clip(np.dot(q-start, axis)/np.dot(axis, axis), 0, 1)
        centers.append(start+u*axis)
    centers = np.array(centers)
    center = centers[np.argmin(np.linalg.norm(centers-q, axis=1))]
    return -normal if np.dot(np.array(normal), q-center) < 0 else normal


def fitted_surface(role, points, faces, obstacles, fixed, adj, limit):
    n = len(points)//2
    base = np.array(points)
    current = base.copy()
    baseline = {o['name']: len(fit.crossings(points, faces, o['points'], o['faces'])) for o in obstacles}
    # Every shell pair receives the same shift: the existing thickness and paint
    # correspondence are protected, rather than independent inner/outer inflation.
    correction = np.zeros((n, 3))
    spine = rig.pose.bones['mixamorig:Spine2']
    spine_map = rig.matrix_world@spine.matrix@spine.bone.matrix_local.inverted()@rig.matrix_world.inverted()
    back = (spine_map.to_3x3()@Vector((0, 1, 0))).normalized()
    # The reference cloak's rearward direction is verified against its actual
    # surface. Arm-directed normals are inappropriate for the cape's back panel.
    center = rig.matrix_world@spine.head
    if (Vector(base[:n].mean(axis=0))-center).dot(back) < 0:
        back = -back
    body_axes = obstacles[0]['axes'][:11]
    directions = []
    for point in base[:n]:
        if role == 'back cape':
            direction = np.array(back)
        else:
            centers = []
            for start, end in body_axes:
                axis = end-start
                u = np.clip(np.dot(point-start, axis)/np.dot(axis, axis), 0, 1)
                centers.append(start+u*axis)
            centers = np.array(centers)
            closest = centers[np.argmin(np.linalg.norm(centers-point, axis=1))]
            direction = point-closest
            direction /= max(np.linalg.norm(direction), 1e-9)
        directions.append(direction)
    directions = np.array(directions)
    for iteration in range(a.iterations):
        step = np.zeros((n, 3))
        for obs in obstacles:
            tree = obs['tree']
            pairs = fit.crossings([Vector(v) for v in current], faces, obs['points'], obs['faces'])
            active = np.zeros(n)
            for first, second in pairs:
                active[np.array(faces[first]) % n] = 1
            contact_step = np.zeros((n, 3))
            contact_count = np.zeros(n)
            if obs.get('face_axes') is not None or obs['name'] == 'corrected back cape':
                for first, second in pairs:
                    triangle = [obs['points'][v] for v in obs['faces'][second]]
                    q = sum(triangle, Vector())/3
                    normal = (triangle[1]-triangle[0]).cross(triangle[2]-triangle[0]).normalized()
                    if obs.get('face_axes') is not None:
                        normal = outward_normal(q, normal, [obs['face_axes'][second]])
                    elif normal.dot(back) < 0:
                        normal = -normal
                    for index in faces[first]:
                        contact_step[index % n] += np.array(normal)*.006
                        contact_count[index % n] += 1
            src, dst, degree = adj
            for _ in range(6):
                ring = np.zeros(n)
                np.maximum.at(ring, dst, active[src]*.65)
                active = np.maximum(active, ring)
            for i in np.flatnonzero(active):
                if fixed[i]:
                    continue
                best = np.zeros(3)
                for index in (i, i+n):
                    point = Vector(current[index])
                    if obs.get('face_axes') is not None or obs['name'] == 'corrected back cape':
                        q, normal, face, distance = tree.find_nearest(point)
                        if face is None or distance > .105:
                            continue
                        if obs.get('face_axes') is not None:
                            normal = outward_normal(q, normal, [obs['face_axes'][face]])
                        elif normal.dot(back) < 0:
                            normal = -normal
                        signed = (point-q).dot(normal)
                        push = np.array(normal)*min(.04, max(0, .006-signed))*active[i]
                        if np.linalg.norm(push) > np.linalg.norm(best):
                            best = push
                        continue
                    direction = Vector(directions[i])
                    origin = point-direction*.16
                    advance = 0.0
                    # Use the outermost actual triangle along a bounded release
                    # ray, so inner shell normals cannot reverse layer ordering.
                    for _ in range(16):
                        q, normal, face, distance = tree.ray_cast(origin, direction, .30)
                        if face is None:
                            break
                        distance_from_point = (q-point).dot(direction)
                        if -.016 < distance_from_point < limit:
                            advance = max(advance, distance_from_point+.016)
                        origin = q+direction*.0001
                        if (origin-point).dot(direction) > limit:
                            break
                    push = directions[i]*min(.045, advance)*active[i]
                    if np.linalg.norm(push) > np.linalg.norm(best):
                        best = push
                step[i] += best
                if contact_count[i] and np.linalg.norm(best) < .006:
                    step[i] += contact_step[i]/contact_count[i]
        # Smooth the incremental release, not the accumulated fitted surface.
        # Repeatedly smoothing the latter erases already established clearance.
        correction += smooth(step, adj, fixed, repeats=3)
        size = np.linalg.norm(correction, axis=1)
        correction *= np.minimum(1, limit/np.maximum(size, 1e-9))[:, None]
        current = base+np.r_[correction, correction]
    final = {o['name']: len(fit.crossings([Vector(p) for p in current], faces, o['points'], o['faces'])) for o in obstacles}
    return current, dict(before=baseline, after=final,
        maximum_correction_m=float(np.linalg.norm(correction, axis=1).max()),
        corrected_surface_vertices=int((np.linalg.norm(correction, axis=1) > 1e-5).sum()),
        fixed_surface_vertices=int(fixed.sum()))


started = time.monotonic()
for role in roles:
    old = originals[role]
    n = len(old.data.vertices)//2
    indices = native[role+'::embedding_indices'][:n]
    weights = native[role+'::embedding_weights'][:n]
    top = 29 if role == 'shoulder mantle' else 41
    fixed = np.sum(weights*(indices < top), axis=1) > .999
    assert fixed.sum() > 20
    adj = adjacency(old.data, n)
    before, after = [], []
    for frame in frames:
        scene.frame_set(int(frame))
        points, faces = fit.evaluated(old)
        # Native body/back and sword contacts are corrected first. The mantle
        # then receives layer clearance against the already corrected cape.
        relevant = [body]+[o for o in targets if 'sheathed ' in o.name]
        if role == 'shoulder mantle':
            relevant += [o for o in targets if 'cataphract_kite_no_boss' in o.name]
        obstacles = [obstacle(o) for o in relevant]
        if role == 'shoulder mantle':
            cape = frozen['back cape']
            cp = cape['after'][list(frames).index(frame)]
            # The front of the outer mantle is outside the cape, whose upper
            # surface winding is retained; collision here is local, not global.
            obstacles.append(dict(name='corrected back cape', points=[Vector(v) for v in cp],
                faces=cape['faces'], tree=BVHTree.FromPolygons(cp.tolist(), cape['faces'], all_triangles=True),
                axes=[(np.array(rig.matrix_world@rig.pose.bones['mixamorig:Spine'].head),
                       np.array(rig.matrix_world@rig.pose.bones['mixamorig:Neck'].tail))]))
        fitted, metrics = fitted_surface(role, points, faces, obstacles, fixed, adj,
            limit=.10 if role == 'back cape' else .14)
        before.append(np.array(points))
        after.append(fitted)
        rows.append(dict(frame=int(frame), garment=role, **metrics))
        if frame == frames[0] or frame % 12 == 0:
            print('FIT', json.dumps(rows[-1]), 'elapsed', round(time.monotonic()-started), flush=True)
    before, after = np.array(before), np.array(after)
    correction = after-before
    if len(frames) == 144:
        # Filter only the correction, never the original native cloth motion.
        filtered = np.zeros_like(correction)
        for offset, weight in zip(range(-2, 3), np.array([1, 4, 6, 4, 1])/16):
            filtered += weight*correction[np.clip(np.arange(144)+offset, 0, 143)]
        after = before+filtered
    frozen[role] = dict(after=after, faces=faces)
    arrays[role+'::before'] = before.astype(np.float32)
    arrays[role+'::display'] = after.astype(np.float32)
    arrays[role+'::fixed'] = np.r_[fixed, fixed]
    arrays[role+'::embedding_indices'] = native[role+'::embedding_indices']
    arrays[role+'::embedding_weights'] = native[role+'::embedding_weights']
    obj = old.copy()
    obj.data = old.data.copy()
    scene.collection.objects.link(obj)
    obj.name = 'R23 cleanup '+role
    obj.animation_data_clear()
    obj.shape_key_clear()
    for mod in list(obj.modifiers):
        obj.modifiers.remove(mod)
    obj.data.vertices.foreach_set('co', after[0].astype(np.float32).ravel())
    obj.shape_key_add(name='Basis')
    obj.data.shape_keys.use_relative = False
    for frame, co in zip(frames, after):
        key = obj.shape_key_add(name=f'R23 cloth-only cleanup {frame:03d}')
        key.interpolation = 'KEY_LINEAR'
        key.data.foreach_set('co', co.astype(np.float32).ravel())
        obj.data.shape_keys.eval_time = key.frame
        obj.data.shape_keys.keyframe_insert('eval_time', frame=int(frame))
    action = obj.data.shape_keys.animation_data.action
    action.name = 'R23 | mount | frozen cleanup '+role
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for k in fc.keyframe_points:
                        k.interpolation = 'LINEAR'
    old.hide_render = True
    obj.hide_render = False
    bank['copies']['Hospitaller R11 | '+role] = obj.name
scene['r12_bank'] = json.dumps(bank)
scene['r23_cleanup'] = json.dumps(dict(source_sha256=SOURCE_SHA,
    method='bounded paired-shell display contact fitting on frozen R22 native cloth',
    protected='all source meshes, actions, fingers, rest rig, paint, materials, UVs, collar',
    frames=frames.tolist(), native_physics_rebaked=False))
scene.frame_set(1)
bpy.context.preferences.filepaths.save_version = 0
candidate = a.out/'crusader_mount_cleanup_r23.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate), compress=True)
samples = a.out/'cleanup_samples.npz'
np.savez_compressed(samples, frames=frames, **arrays)
(a.out/'fit.json').write_text(json.dumps(rows, indent=2))
(a.out/'build.json').write_text(json.dumps(dict(state='PROPOSED',
    source_sha256=SOURCE_SHA, candidate=candidate.name, candidate_sha256=sha(candidate),
    samples_sha256=sha(samples), frames=frames.tolist(), fps=24,
    method='authored local frozen display fit, not a new native cloth bake',
    limits_m={'back cape': .10, 'shoulder mantle': .14}, temporal_filter_frames=5,
    protected_collar=True, paired_shell_shift=True, source_actions_untouched=True,
    fit_report_sha256=sha(a.out/'fit.json'), full_reopened_contacts_pending=True), indent=2))
print('BUILD_DONE', candidate, flush=True)
