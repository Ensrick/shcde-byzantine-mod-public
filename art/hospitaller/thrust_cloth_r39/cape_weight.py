"""Give the thrust cape a gravity-aligned drape with a smaller, delayed swing."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cape_drape import BODY, CAPE, MANTLE, SHEATH, audit, equipped_surfaces, keys_hash, scan, snapshot, totals
from bake import END, START, dump, fit, frame, sha
from release_snag import adjacency, apply_samples, pins, protected_signature, smooth, smoothstep

SOURCE = '248410b8b6fc777a9bed0ca06c4ed79478b19b38e5764db2a5b0f6927ac9629f'
VARIANTS = {
    'weighted': (.24, .66, .09, .12, 0., 0.),
    'soft': (.28, .27, .12, .10, .68, .06),
    'loose': (.26, .40, .15, .11, .78, .12),
    'low': (.26, .46, .10, .14, .90, .13),
    'lagged': (.22, .38, .20, .11, .78, .19),
    'quiet': (.18, .35, .14, .10, 1., .14),
}


def drape(raw, cape, rotations, settings):
    movement, gravity_follow, edge_release, fall, shoulder_support, outboard = settings
    rows, cols = np.indices((33, 41)).reshape(2, -1)
    free = smoothstep(rows, 0., 5.)
    hem = smoothstep(rows, 3., 27.)
    rim = smoothstep(np.abs(cols-20), 11., 20.)
    top_edge = smoothstep(rows, 0., 2.)*(1.-smoothstep(rows, 6., 14.))*(1.-smoothstep(cols, 4., 15.))
    swing = free*(1.-shoulder_support*top_edge)
    sewn = pins(cape)
    assert len(sewn) == 41 and not np.any(free[sewn])
    neighbors = adjacency(cape)

    ready = smooth(raw[0], free, neighbors, 7)
    ready[:, 2] -= fall*hem
    ready[:, 1] += edge_release*rim*smoothstep(rows, 6., 29.)
    ready[:, 0] -= outboard*top_edge
    ready[:, 1] += outboard*.55*top_edge
    ready[sewn] = raw[0, sewn]
    delta = raw[:-1]-raw[0]
    # Cyclic filter with a short lag. Keep the initial body pose while the
    # free fabric follows later and more quietly, then settles into the loop.
    delays = (-1, 0, 1, 2, 3, 4, 5)
    weights = (.04, .09, .16, .23, .23, .17, .08)
    delayed = sum(weight*np.roll(delta, delay, axis=0)
                  for delay, weight in zip(delays, weights, strict=True))
    delayed -= delayed[0].copy()
    down = Vector((0., 0., -1.))
    rest_down = rotations[0].inverted() @ down
    anchor = ready[cols, :]
    from_anchor = ready-anchor
    result = raw.copy()
    for i, rotation in enumerate(rotations[:-1]):
        pose_down = rotation.inverted() @ down
        align = rest_down.rotation_difference(pose_down)
        aligned = from_anchor @ np.asarray(align.to_matrix()).T
        result[i] = (ready+gravity_follow*swing[:, None]*(aligned-from_anchor)
                     +movement*free[:, None]*delayed[i]
                     +shoulder_support*.84*top_edge[:, None]*delta[i])
    result[-1] = result[0]
    result[:, sewn] = raw[:, sewn]
    assert np.array_equal(result[0], result[-1])
    return result


def motion_metrics(source, samples, rotations):
    hem = np.arange(len(source[0]))//41 >= 25
    edge = (np.arange(len(source[0]))%41 <= 5) & (np.arange(len(source[0]))//41 >= 4)

    def measure(bank):
        # Rigid torso translation and rotation are excluded from flutter.
        delta = bank-bank[0]
        local_motion = np.linalg.norm(delta[:, hem], axis=2)
        lag_speed = np.linalg.norm(np.diff(bank[:, hem], axis=0), axis=2)
        # Check how far the sword-side cloth rises relative to its ready pose.
        upward = delta[:, edge, 2]
        # Compare rear-of-collar geometry in world orientation. Metric is
        # the downward direction of the mean lower cape, not vertex drift.
        mean_hem = bank[:, hem].mean(axis=1)-bank[:, :41].mean(axis=1)
        vertical = []
        for v, rotation in zip(mean_hem, rotations, strict=True):
            axis = rotation @ Vector(v)
            vertical.append(-axis.z/axis.length)
        return dict(peak_local_hem_excursion=float(local_motion.max()),
                    p95_local_hem_speed=float(np.percentile(lag_speed, 95)),
                    peak_sword_side_rise=float(upward.max()),
                    minimum_world_down_alignment=float(min(vertical)))

    return dict(source=measure(source), candidate=measure(samples))


def check_trial(cape, objects, triangles, samples, phases):
    sewn = set(pins(cape).tolist())
    rows = []
    for phase in phases:
        matrix, surfaces = snapshot(cape, objects, phase)
        index = int(phase)-START
        sample = samples[index] if phase == int(phase) else (samples[index]+samples[index+1])*.5
        world = [matrix @ Vector(p) for p in sample]
        rows.append(dict(phase=float(phase), **audit(world, triangles, surfaces, sewn)))
    return rows


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--preset', choices=VARIANTS, default='weighted')
    p.add_argument('--probe', action='store_true')
    p.add_argument('--verify', action='store_true')
    p.add_argument('--capture', type=Path)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    recipe = json.loads(a.source.with_name('bake.json').read_text(encoding='utf-8'))
    assert sha(a.source) == (recipe['candidate_sha256'] if a.verify else SOURCE)
    a.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(a.source), load_ui=False, use_scripts=False)
    if a.probe:
        # This diagnostic evaluates geometry only. Preserve image datablocks
        # but evict their decoded buffers from this disposable Blender process.
        for image in bpy.data.images:
            image.buffers_free()
    cloth = dict(cloak=bpy.data.objects[CAPE], mantle=bpy.data.objects[MANTLE])
    cape = cloth['cloak']
    objects = equipped_surfaces(bpy.context.scene)
    assert len(objects) == 18
    frame(START)
    _, triangles = fit.evaluated(cape)
    if a.verify:
        evidence = recipe['cape_weight']
        assert evidence['protected'] == [protected_signature(cloth), keys_hash(cloth['mantle'])]
        rows = scan(cape, objects, triangles)
        assert totals(rows) == evidence['contacts']
        keys = list(cape.data.shape_keys.key_blocks)[-int(END-START+1):]
        assert all(x.co == y.co for x,y in zip(keys[0].data, keys[-1].data, strict=True))
        dump(a.out/'readback.json', dict(scene_sha256=sha(a.source), frozen_endpoint_match=True, rows=rows))
        return
    bank = a.source.with_name('native_cloth.npz')
    assert sha(bank) == recipe['raw_samples_sha256']
    with np.load(bank) as data:
        raw, mantle = data['cloak'], data['mantle']
    rotations = []
    for phase in range(START, END+1):
        frame(phase)
        rotations.append(cape.matrix_world.to_quaternion())
    if a.capture:
        a.capture.mkdir(parents=True, exist_ok=False)
        np.savez_compressed(a.capture/'geometry.npz', cloak=raw,
                            rotations=np.asarray([tuple(q) for q in rotations], dtype=np.float32),
                            edges=np.asarray([e.vertices[:] for e in cape.data.edges]),
                            pins=pins(cape), faces=np.asarray(triangles))
    if a.probe:
        selected = [obj for obj in objects if obj.name in (BODY, SHEATH, MANTLE)]
        phases = np.arange(START, END+1, 4)
        report = {}
        for name in ('baseline', *VARIANTS):
            samples = raw if name == 'baseline' else drape(raw, cape, rotations, VARIANTS[name])
            rows = check_trial(cape, selected, triangles, samples, phases)
            report[name] = dict(contacts=totals(rows), motion=motion_metrics(raw, samples, rotations), rows=rows)
            print('PROBE', name, json.dumps(report[name]['contacts']), flush=True)
        dump(a.out/'probe.json', report)
        return
    protected = [protected_signature(cloth), keys_hash(cloth['mantle'])]
    samples = drape(raw, cape, rotations, VARIANTS[a.preset])
    apply_samples({'cloak': cape}, {'cloak': samples})
    rows = scan(cape, objects, triangles)
    counts = totals(rows)
    motion = motion_metrics(raw, samples, rotations)
    dump(a.out/'fit.json', dict(rows=rows, totals=counts, motion=motion, settings=VARIANTS[a.preset]))
    print('FIT', json.dumps(counts), json.dumps(motion), flush=True)
    last = recipe['cape_drape']['after']
    assert all(counts[name] == 0 for name in counts if name not in
               ('self', BODY, BODY+' | free', MANTLE, MANTLE+' | free'))
    assert counts.get(BODY+' | free', 0) <= last[BODY+' | free']
    assert counts['self'] <= last['self']
    frame(START)
    bpy.context.preferences.filepaths.save_version = 0
    target = a.out/'inspection_frozen.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
    bank = a.out/'native_cloth.npz'
    np.savez_compressed(bank, mantle=mantle, cloak=samples)
    recipe.update(candidate_sha256=sha(target), raw_samples_sha256=sha(bank),
                  cape_weight=dict(source_sha256=SOURCE, preset=a.preset, contacts=counts, motion=motion,
                                   protected=protected, fixed_pins=len(pins(cape)), samples=len(rows)))
    dump(a.out/'bake.json', recipe)


if __name__ == '__main__':
    main()
