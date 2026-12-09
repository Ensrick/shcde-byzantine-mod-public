"""Follow the outer geometry with the free cape over the baked thrust."""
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
from geometry import bounds_disjoint
from release_snag import adjacency, apply_samples, pins, protected_signature, smoothstep
from release_snag import smooth

SOURCE = '6450ccb1c39f6e9f3636ad3c5a1760eb7de040a7e3060e589ecd45f9ba06f16b'
CAPE = 'R39 | cloak'
MANTLE = 'R39 | mantle'
TIMES = np.arange(START, END+.01, .5)
BODY = 'Foot R1 | body'
SHEATH = 'Foot R1 | short sheath'


def equipped_surfaces(scene):
    return [obj for obj in scene.objects if obj.type == 'MESH' and not obj.hide_render and obj.name != CAPE]


def audit(points, triangles, obstacles, sewn=None):
    result = {}
    for name, surface in obstacles.items():
        pairs = [] if bounds_disjoint(points, surface[0]) else fit.crossings(points, triangles, *surface)
        result[name] = len(pairs)
        if sewn is not None and pairs:
            result[name+' | free'] = sum(not any(i in sewn for i in triangles[a]) for a, _ in pairs)
    result['self'] = len(self_pairs(points, triangles))
    return result


def totals(rows):
    labels = set().union(*(row.keys() for row in rows))
    labels.discard('phase')
    return {label: sum(row.get(label, 0) for row in rows) for label in sorted(labels)}


def snapshot(cape, objects, phase):
    frame(float(phase))
    matrix = cape.matrix_world.copy()
    surfaces = {obj.name: fit.evaluated(obj) for obj in objects}
    return matrix, surfaces


def ray_limits(sample, matrix, obstacles, margin):
    inverse = matrix.inverted()
    local = []
    for points, faces in obstacles.values():
        if not bounds_disjoint([matrix @ Vector(p) for p in sample], points, .12):
            local.append(([inverse @ p for p in points], np.array(faces)))
    if not local:
        return sample[:, 1].copy()
    vertices = []
    indices = []
    for points, faces in local:
        indices.extend((faces+len(vertices)).tolist())
        vertices.extend(points)
    tree = BVHTree.FromPolygons(vertices, indices, all_triangles=True)
    back = max(3.3, max(p.y for p in vertices)+.05)
    forward = min(-2., min(p.y for p in vertices)-.05)
    limit = sample[:, 1].copy()
    for i, (x, y, z) in enumerate(sample):
        # A narrow envelope follows the ridges on the outermost gear.
        for dx, dz in ((0, 0), (-.027, 0), (.027, 0), (0, .023), (0, -.023)):
            hit, _, _, _ = tree.ray_cast((x+dx, back, z+dz), (0., -1., 0.), back-forward)
            if hit is not None:
                limit[i] = max(limit[i], hit.y+margin)
    return limit


def shape_bank(cape, objects, triangles, raw, out):
    neighbors, weights = adjacency(cape)
    weights = weights[:, :, 0]
    sewn = set(pins(cape).tolist())
    assert len(sewn) == 41
    fixed = np.array(sorted(sewn))
    # The first two rows are the overlap beneath the mantle. Feather the
    # correction away from that attachment and support the hanging fabric.
    seam_distance = np.arange(len(raw[0]))//41
    influence = smoothstep(seam_distance, 1.0, 5.0)
    influence[fixed] = 0.
    shifts = []
    baseline = []
    for index, phase in enumerate(TIMES):
        matrix, obstacles = snapshot(cape, objects, phase)
        sample = raw[index//2] if index % 2 == 0 else (raw[index//2]+raw[index//2+1])*.5
        points = [matrix @ Vector(p) for p in sample]
        baseline.append(dict(phase=phase, **audit(points, triangles, obstacles, sewn)))
        supports = {name: surface for name, surface in obstacles.items() if name != MANTLE}
        limit = ray_limits(sample, matrix, supports, .055)
        floor = np.clip(limit-sample[:, 1], 0., .60)*influence
        direction = floor.copy()
        for _ in range(22):
            mean = (direction[neighbors]*weights).sum(axis=1)
            direction = np.maximum(floor, (.45*direction+.55*mean)*np.where(influence > 0, 1., 0.))
        shifts.append(direction)
        if index % 36 == 0:
            print('BASE', phase, {k:v for k,v in baseline[-1].items() if v}, flush=True)
    shifts = np.asarray(shifts, dtype=np.float32)
    samples = raw.copy()
    delays = np.arange(-5, 6)
    taper = np.exp(-.062*delays**2)
    for i, sample in enumerate(samples):
        around = (2*i+delays)%(len(TIMES)-1)
        sample[:, 1] += np.max(shifts[around]*taper[:, None], axis=0)
    samples[-1] = samples[0]
    assert np.array_equal(samples[:, fixed], raw[:, fixed])
    return samples, baseline


def scan(cape, objects, triangles):
    rows = []
    sewn = set(pins(cape).tolist())
    for phase in TIMES:
        _, obstacles = snapshot(cape, objects, phase)
        points, actual = fit.evaluated(cape)
        assert actual == triangles
        rows.append(dict(phase=phase, **audit(points, triangles, obstacles, sewn)))
    return rows


def hang(raw, cape, strength, below, shift, side):
    row, column = np.indices((33, 41)).reshape(2, -1)
    top = smoothstep(row, 0., 3.)*(1.-smoothstep(row, 9., 23.))
    right = 1.-smoothstep(column, 5., 18.)
    # Use the released, hanging ready shape as a guide for the free panel.
    # The lower half still follows its baked action.
    blend = top*(.20+.80*right)*strength
    samples = raw+(raw[0]-raw)*blend[None, :, None]
    high = smoothstep(samples[:, :, 2] - raw[0, :, 2], .04, .46)
    samples[:, :, 2] -= below*high*top*right
    samples[:, :, 1] += shift*top*right
    samples[:, :, 0] -= side*top*right
    weights = top*(.35+.65*right)
    links = adjacency(cape)
    for a in samples:
        a[:] = smooth(a, weights, links, 12)
    samples[:, pins(cape)] = raw[:, pins(cape)]
    samples[-1] = samples[0]
    return samples


HANG_TRIALS = {
    'anchored': (.75, .19, .06, .05),
    'longer': (.9, .30, .14, .025),
    'side': (.82, .21, .05, .23),
    'back': (.88, .24, .27, .025),
    'loose': (.50, .18, .03, .16),
    'guided': (1., .22, .12, .17),
}


def gathered_drape(raw, cape, sweep, width, depth, motion):
    row, column = np.indices((33, 41)).reshape(2, -1)
    transition = smoothstep(row, 0., 13.)
    edge = smoothstep(np.abs(column-20), 5., 19.)
    carry = smoothstep(row, 0., 5.)
    # Keep the existing broad folds and subdue their transient lift. Roll
    # each free edge around the torso on a radial arc so it stays outside
    # the scabbard instead of crossing its path as it moves aft.
    samples = raw+(raw[0]-raw)*carry[None,:,None]*(1.-motion)
    x = samples[:, :, 0]
    y = samples[:, :, 1]-.22
    angle = np.arctan2(x, y)
    radius = np.hypot(x, y)
    influence = transition*edge
    reduced = angle*(1.-sweep*influence)
    x_goal = (radius+width*influence)*np.sin(reduced)
    y_goal = (radius+width*influence)*np.cos(reduced)+.22
    samples[:, :, 0] = x_goal
    samples[:, :, 1] = y_goal + depth*transition
    links = adjacency(cape)
    for sample in samples:
        sample[:] = smooth(sample, carry, links, 9)
    fixed = pins(cape)
    samples[:, fixed] = raw[:, fixed]
    samples[-1] = samples[0]
    return samples


def drop_shoulder_lift(samples, original, cape):
    row, column = np.indices((33, 41)).reshape(2, -1)
    band = smoothstep(row, 0., 2.)*(1.-smoothstep(row, 8., 19.))
    sword_side = 1.-smoothstep(column, 4., 17.)
    lift = np.maximum(0., samples[:, :, 2] - original[0, :, 2]-.025)
    samples[:, :, 2] -= .70*lift*(sword_side*band)[None, :]
    fixed = pins(cape)
    samples[:, fixed] = original[:, fixed]
    samples[-1] = samples[0]
    return samples


GATHERED_TRIALS = {
    'easy': (.28, .045, .03, .52),
    'wrapped': (.38, .09, .02, .38),
    'fuller': (.33, .19, .08, .38),
    'long_drape': (.40, .15, .06, .27),
    'gentle': (.22, .10, .04, .66),
    'close_hang': (.32, .075, -.03, .22),
    'fall': (.34, .24, .08, .42),
}


def probe(cape, objects, triangles, raw, out):
    trial = {name: gathered_drape(raw, cape, *settings) for name, settings in GATHERED_TRIALS.items()}
    trial['baseline'] = raw
    trial['fall'] = drop_shoulder_lift(trial['fall'], raw, cape)
    sewn = set(pins(cape).tolist())
    selected = [obj for obj in objects if obj.name in (BODY, MANTLE, SHEATH)]
    rows = {name: [] for name in trial}
    snag_vertices = {}
    for phase in range(START, END+1, 3):
        matrix, obstacles = snapshot(cape, selected, phase)
        for name, samples in trial.items():
            points = [matrix @ Vector(p) for p in samples[phase-START]]
            rows[name].append(dict(phase=phase, **audit(points, triangles, obstacles, sewn)))
            if name == 'baseline':
                pairs = fit.crossings(points, triangles, *obstacles[BODY])
                snag_vertices[phase] = sorted({i for a, _ in pairs for i in triangles[a]})
    results = {name: totals(samples) for name, samples in rows.items()}
    dump(out/'probe.json', dict(trials=GATHERED_TRIALS, rows=rows, totals=results,
                               baseline_body_vertices=snag_vertices))
    print('PROBE', json.dumps(results), flush=True)


def keys_hash(obj):
    signature = hashlib.sha256()
    values = np.empty(len(obj.data.vertices)*3, dtype=np.float32)
    for key in obj.data.shape_keys.key_blocks:
        key.data.foreach_get('co', values)
        signature.update(values.tobytes())
    return signature.hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--verify', action='store_true')
    parser.add_argument('--probe', action='store_true')
    parser.add_argument('--drape', choices=(*HANG_TRIALS, *GATHERED_TRIALS))
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    recipe = json.loads(args.source.with_name('bake.json').read_text(encoding='utf-8'))
    assert sha(args.source) == (recipe['candidate_sha256'] if args.verify else SOURCE)
    args.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    cloth = {role: bpy.data.objects[name] for role, name in (('mantle', MANTLE), ('cloak', CAPE))}
    cape = cloth['cloak']
    objects = equipped_surfaces(bpy.context.scene)
    assert len(objects) == 18
    frame(START)
    _, triangles = fit.evaluated(cape)
    assert all(len(face) == 3 for face in triangles)
    if args.probe:
        bank = args.source.with_name('native_cloth.npz')
        assert sha(bank) == recipe['raw_samples_sha256']
        with np.load(bank) as data:
            probe(cape, objects, triangles, data['cloak'], args.out)
        return
    protected = dict(actor_and_uv=protected_signature(cloth), mantle_keys=keys_hash(cloth['mantle']))
    if args.verify:
        record = recipe['cape_drape']
        rows = scan(cape, objects, triangles)
        assert record['protected'] == protected and record['after'] == totals(rows)
        keys = list(cape.data.shape_keys.key_blocks)[-int(END-START+1):]
        assert all(a.co == b.co for a, b in zip(keys[0].data, keys[-1].data, strict=True))
        dump(args.out/'readback.json', dict(rows=rows, scene_sha256=recipe['candidate_sha256'],
                                          protected=protected))
        print('READBACK', json.dumps(totals(rows)), flush=True)
        return
    bank = args.source.with_name('native_cloth.npz')
    assert sha(bank) == recipe['raw_samples_sha256']
    with np.load(bank) as data:
        raw, mantle = data['cloak'], data['mantle']
    if args.drape:
        before = scan(cape, objects, triangles)
        if args.drape in GATHERED_TRIALS:
            samples = gathered_drape(raw, cape, *GATHERED_TRIALS[args.drape])
            if args.drape == 'fall':
                samples = drop_shoulder_lift(samples, raw, cape)
        else:
            samples = hang(raw, cape, *HANG_TRIALS[args.drape])
    else:
        samples, before = shape_bank(cape, objects, triangles, raw, args.out)
    apply_samples({'cloak': cape}, {'cloak': samples})
    after = scan(cape, objects, triangles)
    old, new = totals(before), totals(after)
    dump(args.out/'contact_report.json', dict(before=before, after=after, old=old, new=new))
    print('RESULT', json.dumps(dict(old=old,new=new)), flush=True)
    assert new['Foot R1 | body'] < old['Foot R1 | body']
    assert new.get('Foot R1 | short sheath', 0) <= old.get('Foot R1 | short sheath', 0)
    assert new['self'] <= old['self']*1.5
    frame(START)
    bpy.context.preferences.filepaths.save_version = 0
    target = args.out/'inspection_frozen.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
    output_bank = args.out/'native_cloth.npz'
    np.savez_compressed(output_bank, mantle=mantle, cloak=samples)
    recipe.update(candidate_sha256=sha(target), raw_samples_sha256=sha(output_bank),
                  cape_drape=dict(source_sha256=SOURCE, drape=args.drape, before=old, after=new,
                                  samples=len(after), protected=protected, sewn_pins=41))
    dump(args.out/'bake.json', recipe)


if __name__ == '__main__':
    main()
