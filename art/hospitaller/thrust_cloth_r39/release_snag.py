"""Inspect and release baked cloth caught around the arms on the thrust."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bake import END, START, dump, fit, frame, sha
from feedback import self_pairs
from bicep_fit import left_sleeve

SOURCE = 'ec0d0043ebc0a67b88a388fa8fe13e59bf98df7db58cf98198321dc0470cda20'
BOARD = 'R9 board | templar_heater'
ROLES = ('mantle', 'cloak')


def arm_faces(body, faces, side):
    prefix = f'mixamorig:{side}'
    names = ('Shoulder', 'Arm', 'ForeArm', 'Hand')
    groups = {group.index for group in body.vertex_groups
              if group.name in {prefix+name for name in names}
              or group.name.startswith(prefix+'Hand')}
    assert len(groups) >= 4
    weights = [sum(g.weight for g in v.groups if g.group in groups) for v in body.data.vertices]
    selected = [face for face in faces if max(weights[i] for i in face) > .28]
    assert 200 < len(selected) < len(faces)
    return selected


def collect(points, faces, obstacles):
    own = self_pairs(points, faces)
    return {'self': own, **{name: fit.crossings(points, faces, *surface)
                           for name, surface in obstacles.items()}}


def smoothstep(values, lower, upper):
    u = np.clip((values-lower)/(upper-lower), 0., 1.)
    return u*u*(3.-2.*u)


def pins(obj):
    group = obj.vertex_groups['Hard-sewn edge'].index
    return np.array([vertex.index for vertex in obj.data.vertices
                     if any(g.group == group and g.weight > .99 for g in vertex.groups)])


def adjacency(obj):
    links = [[] for _ in obj.data.vertices]
    for edge in obj.data.edges:
        a, b = edge.vertices
        links[a].append(b)
        links[b].append(a)
    n = max(map(len, links))
    weights = np.zeros((len(links), n, 1), dtype=np.float32)
    indices = np.zeros((len(links), n), dtype=np.int32)
    for index, neighbors in enumerate(links):
        indices[index, :len(neighbors)] = neighbors
        weights[index, :len(neighbors), 0] = 1/len(neighbors)
    return indices, weights


def smooth(sample, influence, neighbors, passes):
    """Relax short folds while retaining the panel's broad shape."""
    indices, weights = neighbors
    output = sample.copy()
    for _ in range(passes):
        for factor in (.48, -.43):
            mean = (output[indices]*weights).sum(axis=1)
            output += (mean-output)*(factor*influence[:, None])
    return output


def guides(cloth, raw):
    result = {}
    for role, obj in cloth.items():
        x, y, z = raw[role][0].T
        fixed = pins(obj)
        if role == 'mantle':
            left = smoothstep(x, .30, .77)
            right = smoothstep(-x, .24, .75)
        else:
            right = smoothstep(-x, .19, .66)*smoothstep(z, 1.9, 2.95)
            left = np.zeros_like(x)
        left[fixed] = right[fixed] = 0.
        result[role] = (left, right, adjacency(obj), fixed)
    return result


def adjusted(raw, guide, parameters):
    passes, left_lift, right_lift, right_back, cape_back = parameters
    result = {}
    for role in ROLES:
        left, right, neighbors, fixed = guide[role]
        samples = []
        for sample in raw[role]:
            if role == 'mantle':
                points = smooth(sample, np.maximum(left, right), neighbors, passes)
                points += left[:, None] * np.array([.045, 0., left_lift], dtype=np.float32)
                points += right[:, None] * np.array([-.06, right_back, right_lift], dtype=np.float32)
            else:
                points = smooth(sample, right, neighbors, max(1, passes//2))
                points += right[:, None] * np.array([.035, cape_back, 0.], dtype=np.float32)
            samples.append(points)
        samples = np.asarray(samples)
        correction = samples - raw[role]
        live = correction[:-1]
        correction[:-1] = (.50*live + .19*(np.roll(live, 1, axis=0)+np.roll(live, -1, axis=0)) +
                           .06*(np.roll(live, 2, axis=0)+np.roll(live, -2, axis=0)))
        correction[-1] = correction[0]
        samples = raw[role]+correction
        assert np.array_equal(samples[:, fixed], raw[role][:, fixed])
        assert np.array_equal(samples[0], samples[-1])
        result[role] = samples
    return result


# Bounded alternatives for the smooth shoulder drape and the cape's free edge.
TRIALS = {
    'relax': (13, .055, .13, .10, .22),
    'drape': (24, .095, .22, .14, .32),
    'raised': (31, .14, .32, .09, .41),
    'aft': (28, .12, .18, .36, .56),
    'soft': (50, .10, .26, .24, .43),
}


def collision_counts(world, faces, obstacles):
    mantle = collect(world['mantle'], faces['mantle'], {**obstacles, 'layers': (world['cloak'], faces['cloak'])})
    cloak = collect(world['cloak'], faces['cloak'], obstacles)
    return {role: {label: len(pairs) for label, pairs in entries.items()}
            for role, entries in (('mantle', mantle), ('cloak', cloak))}


def totals(rows):
    return {role: {label: sum(row[role][label] for row in rows)
                   for label in rows[0][role]} for role in ROLES}


def pose_obstacles(body, regions):
    skin, _ = fit.evaluated(body)
    return {**{side: (skin, region) for side, region in regions.items()},
            **{name: fit.evaluated(bpy.data.objects[name]) for name in (BOARD, 'Helmet')}}


def probe(cloth, faces, body, regions, raw, out):
    guide = guides(cloth, raw)
    banks = {name: adjusted(raw, guide, params) for name, params in TRIALS.items()}
    banks['baseline'] = raw
    rows = {name: [] for name in banks}
    for phase in (121, 127, 133, 139, 145, 153, 157, 163, 169, 174, 177, 180, 184, 189):
        frame(phase)
        obstacles = pose_obstacles(body, regions)
        for name, bank in banks.items():
            world = {role: [cloth[role].matrix_world @ Vector(p) for p in bank[role][phase-START]]
                     for role in ROLES}
            rows[name].append(dict(phase=phase, **collision_counts(world, faces, obstacles)))
    results = {name: totals(samples) for name, samples in rows.items()}
    dump(out/'probe.json', dict(trials=TRIALS, totals=results, rows=rows))
    print('PROBE', json.dumps(results), flush=True)


def release_panel(sample, matrix, faces, surface, allowed, neighbors, aim):
    points = [matrix @ Vector(p) for p in sample]
    current = points
    direction = (matrix.to_3x3() @ Vector(aim)).normalized()
    obstacle = BVHTree.FromPolygons(*surface, all_triangles=True)
    indices, weights = neighbors
    offsets = np.zeros((len(sample), 1), dtype=np.float32)
    fixed = np.array(sorted(set(range(len(sample)))-allowed))
    for _ in range(19):
        pairs = fit.crossings(current, faces, *surface)
        active = {i for face, _ in pairs for i in faces[face]} & allowed
        if not active:
            break
        for i in active:
            point = points[i]
            hit, _, _, _ = obstacle.ray_cast(point+direction*.75, -direction, .78)
            lift = (hit-point).dot(direction)+.015 if hit is not None else 0.
            offsets[i, 0] = min(.42, max(lift, offsets[i, 0]+.018))
        floor = offsets.copy()
        for _ in range(7):
            average = (offsets[indices]*weights).sum(axis=1)
            offsets = np.maximum(floor, .46*offsets+.54*average)
            offsets[fixed] = 0.
        current = [p + direction*float(offset) for p, offset in zip(points, offsets[:, 0], strict=True)]
    return offsets


def authored_correction(cloth, faces, body, regions, raw):
    guide = guides(cloth, raw)
    samples = adjusted(raw, guide, TRIALS['drape'])
    times = np.arange(START, END+.01, .5)
    baseline = []
    # Keep the shaped left panel clear as the sword-side layers move back.
    panels = (
        ('mantle', 'Right', (-.46, .02, 1.), guide['mantle'][1]),
        ('cloak', 'Right', (.15, 1., .32), guide['cloak'][1]),
        ('mantle', 'Left', (.19, .43, .88), guide['mantle'][0]),
    )
    corrections = [[] for _ in panels]
    for role, side, _, _ in panels:
        print('Panel', role, side, flush=True)
    allowed = [set(np.where(influence > .005)[0]) for _, _, _, influence in panels]
    for index, phase in enumerate(times):
        frame(float(phase))
        obstacles = pose_obstacles(body, regions)
        baseline.append(dict(phase=phase, **collision_counts(
            {role: fit.evaluated(obj)[0] for role, obj in cloth.items()}, faces, obstacles)))
        for i, (role, side, aim, _) in enumerate(panels):
            obj = cloth[role]
            bank = samples[role]
            sample = bank[index//2] if index % 2 == 0 else (bank[index//2]+bank[index//2+1])*.5
            corrections[i].append(release_panel(sample, obj.matrix_world, faces[role], obstacles[side],
                                                allowed[i], guide[role][2], aim))
    # Reserve clearance at the intervening poses while keeping the generated
    # correction coherent on either side of the loop seam.
    for (role, _, aim, _), offsets in zip(panels, corrections, strict=True):
        bank = samples[role]
        offsets = np.asarray(offsets)
        for index in range(len(bank)):
            neighbors = [(2*index+delta)%(len(times)-1) for delta in range(-3, 4)]
            taper = np.array([.47, .75, .96, 1., .96, .75, .47], dtype=np.float32)
            shift = np.max(offsets[neighbors]*taper[:, None, None], axis=0)
            bank[index] += shift*np.asarray(aim, dtype=np.float32)/np.linalg.norm(aim)
    # The original right side already swings clear during the follow-through.
    # Fade the release back in for recovery so it cannot fold that free swing.
    phase = np.arange(START, END+1)
    weight = smoothstep(phase, 158., 162.)*(1.-smoothstep(phase, 166., 170.))
    for role, bank in samples.items():
        right = (np.ones_like(guide[role][1]) if role == 'cloak'
                 else smoothstep(-raw[role][0, :, 0], .05, .25))
        bank += (raw[role]-bank)*weight[:, None, None]*right[None, :, None]
        bank[-1] = bank[0]
        fixed = guide[role][3]
        assert np.array_equal(bank[:, fixed], raw[role][:, fixed])
    return samples, baseline


def apply_samples(cloth, samples):
    for role, obj in cloth.items():
        bank = samples[role]
        keys = list(obj.data.shape_keys.key_blocks)[-len(bank):]
        for key, sample in zip(keys, bank, strict=True):
            key.data.foreach_set('co', sample.ravel())
        obj.data.update()


def audit(cloth, faces, body, regions):
    rows = []
    for phase in np.arange(START, END+.01, .5):
        frame(float(phase))
        rows.append(dict(phase=phase, **collision_counts(
            {role: fit.evaluated(obj)[0] for role, obj in cloth.items()},
            faces, pose_obstacles(body, regions))))
    return rows


def protected_signature(cloth):
    signature = hashlib.sha256()
    rig = bpy.data.objects['Templar']
    mesh = bpy.data.objects['Foot R1 | body']
    visible = sorted((obj for obj in bpy.context.scene.objects
                     if obj.type == 'MESH' and not obj.hide_render), key=lambda obj: obj.name)
    signature.update(repr([obj.name for obj in visible]).encode())
    for obj in cloth.values():
        signature.update(repr([mat.name for mat in obj.data.materials]).encode())
        signature.update(repr([tuple(p.vertices) for p in obj.data.polygons]).encode())
        for layer in obj.data.uv_layers:
            signature.update(layer.name.encode())
            signature.update(np.asarray([tuple(point.uv) for point in layer.data]).tobytes())
    for phase in np.arange(START, END+.01, .5):
        frame(float(phase))
        matrices = [rig.matrix_world @ bone.matrix for bone in rig.pose.bones]
        matrices.extend(obj.matrix_world for obj in visible)
        signature.update(np.asarray(matrices).tobytes())
        signature.update(np.asarray(fit.evaluated(mesh)[0], dtype=np.float32).tobytes())
    return signature.hexdigest()


def save(args, raw, cloth, faces, body, regions):
    protected = protected_signature(cloth)
    samples, before = authored_correction(cloth, faces, body, regions, raw)
    apply_samples(cloth, samples)
    after = audit(cloth, faces, body, regions)
    old, new = totals(before), totals(after)
    dump(args.out/'fit.json', dict(before=before, after=after, baseline_totals=old, candidate_totals=new))
    print('FIT', json.dumps({'before': old, 'after': new}), flush=True)
    for role in ROLES:
        assert not any(new[role][name] for name in ('Left', 'Bicep', BOARD))
        assert new[role]['Right'] < old[role]['Right']*.2
    assert new['mantle']['self'] < old['mantle']['self']*.4
    assert new['mantle']['layers'] <= old['mantle']['layers']
    assert new['cloak']['self'] < old['cloak']['self']*1.5
    frame(START)
    bpy.context.preferences.filepaths.save_version = 0
    target = args.out/'inspection_frozen.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
    bank = args.out/'native_cloth.npz'
    np.savez_compressed(bank, **samples)
    receipt = json.loads(args.source.with_name('bake.json').read_text(encoding='utf-8'))
    receipt.update(candidate_sha256=sha(target), raw_samples_sha256=sha(bank),
                   snag_fit=dict(source_sha256=SOURCE, trial='drape', samples=len(after),
                                 baseline_totals=old, candidate_totals=new, protected_signature=protected,
                                 pins={role: len(pins(obj)) for role, obj in cloth.items()}))
    dump(args.out/'bake.json', receipt)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--mode', choices=('inspect', 'probe', 'fit', 'verify'), default='inspect')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    recipe = json.loads(args.source.with_name('bake.json').read_text(encoding='utf-8'))
    assert sha(args.source) == (recipe['candidate_sha256'] if args.mode == 'verify' else SOURCE)
    args.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    objects = bpy.data.objects
    cloth = {role: objects['R39 | '+role] for role in ROLES}
    faces = {role: [tuple(p.vertices) for p in obj.data.polygons] for role, obj in cloth.items()}
    frame(START)
    body = objects['Foot R1 | body']
    _, body_faces = fit.evaluated(body)
    regions = {side: arm_faces(body, body_faces, side) for side in ('Left', 'Right')}
    regions['Bicep'] = left_sleeve(body, body_faces)
    if args.mode == 'verify':
        snag = recipe['snag_fit']
        assert protected_signature(cloth) == snag['protected_signature']
        rows = audit(cloth, faces, body, regions)
        assert totals(rows) == snag['candidate_totals']
        assert len(rows) == snag['samples']
        for role, obj in cloth.items():
            keys = list(obj.data.shape_keys.key_blocks)[-int(END-START+1):]
            assert all(a.co == b.co for a, b in zip(keys[0].data, keys[-1].data, strict=True))
        dump(args.out/'readback.json', dict(scene_sha256=recipe['candidate_sha256'],
             protected_exact=True, matched_cloth_samples=True, rows=rows))
        print('VERIFIED', len(rows), json.dumps(totals(rows)), flush=True)
        return
    if args.mode != 'inspect':
        bank = args.source.with_name('native_cloth.npz')
        assert sha(bank) == json.loads(args.source.with_name('bake.json').read_text())['raw_samples_sha256']
        with np.load(bank) as data:
            raw = {role: data[role] for role in ROLES}
        if args.mode == 'fit':
            save(args, raw, cloth, faces, body, regions)
        else:
            probe(cloth, faces, body, regions, raw, args.out)
        return
    rows = []
    for phase in range(START, END+1):
        frame(phase)
        skin, _ = fit.evaluated(body)
        surfaces = {role: fit.evaluated(obj) for role, obj in cloth.items()}
        obstacles = {side: (skin, region) for side, region in regions.items()}
        obstacles[BOARD] = fit.evaluated(objects[BOARD])
        obstacles['Helmet'] = fit.evaluated(objects['Helmet'])
        row = {}
        for role, other in (('mantle', 'cloak'), ('cloak', 'mantle')):
            contacts = collect(*surfaces[role], {**obstacles, other: surfaces[other]})
            base = cloth[role].matrix_world.inverted()
            touched = {}
            for name, pairs in contacts.items():
                active = {i for a, _ in pairs for i in faces[role][a]}
                if name == 'self':
                    active |= {i for _, b in pairs for i in faces[role][b]}
                center = (sum((base @ surfaces[role][0][i] for i in active), Vector())/len(active)
                          if active else None)
                touched[name] = dict(pairs=len(pairs), vertices=sorted(active),
                                     centroid=list(center) if center is not None else None)
            row[role] = touched
        rows.append(dict(phase=phase, **row))
        if phase % 6 == 1:
            print(phase, {role: {key: item['pairs'] for key, item in row[role].items()} for role in ROLES},
                  flush=True)
    dump(args.out/'contacts.json', dict(source_sha256=SOURCE, rows=rows,
         triangle_counts={side: len(region) for side, region in regions.items()}))


if __name__ == '__main__':
    main()
