"""Fit the animated mantle's left panel around the actual posed upper arm."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bake import END, START, coordinates, dump, fit, frame, sha
from feedback import self_pairs

SOURCE = 'b825add45a81ba6407dca92d525224bb9c17b964e8b8d047d723e3f99141ab00'
TARGETS = ('Helmet', 'R9 board | templar_heater', 'R39 | cloak')


def arm_faces(body, triangles):
    group_ids = {g.index for g in body.vertex_groups
                 if g.name in ('mixamorig:LeftShoulder', 'mixamorig:LeftArm', 'mixamorig:LeftForeArm')}
    upper_id = body.vertex_groups['mixamorig:LeftArm'].index
    weights = [sum(g.weight for g in v.groups if g.group in group_ids) for v in body.data.vertices]
    upper = [sum(g.weight for g in v.groups if g.group == upper_id) for v in body.data.vertices]
    selected = [f for f in triangles if max(weights[i] for i in f) > .32 and
                max(upper[i] for i in f) > .08]
    assert selected and len(selected) < len(triangles)
    return selected


def emblem_faces(mantle):
    lo, hi, bottom, top = .806, .955, .213, .788
    uv = mantle.data.uv_layers['Mantle emblem UV'].data
    faces = []
    for face in mantle.data.polygons:
        corner = [uv[i].uv for i in face.loop_indices]
        if (min(p.x for p in corner) <= hi and max(p.x for p in corner) >= lo
                and min(p.y for p in corner) <= top and max(p.y for p in corner) >= bottom):
            faces.append(tuple(face.vertices))
    assert 100 < len(faces) < 450, len(faces)
    return faces


def assess(mantle, arm, skin, glyph, check_context=False):
    surface = fit.evaluated(mantle)
    assert len(surface[0]) == len(mantle.data.vertices)
    result = dict(left_arm=len(fit.crossings(*surface, skin, arm)))
    result['emblem_arm'] = len(fit.crossings(surface[0], glyph, skin, arm))
    if check_context:
        for target in TARGETS:
            result[target] = len(fit.crossings(*surface, *fit.evaluated(bpy.data.objects[target])))
        result['self'] = len(self_pairs(*surface))
    return result


def solve(sample, matrix, glyph, skin, arm, patch, adjacency, margin, direction, coherence):
    # Move the decorated panel coherently and taper into the existing folds.
    outside = BVHTree.FromPolygons(skin, arm, all_triangles=True)
    points = [matrix @ Vector(point) for point in sample]
    selected = {i for face in glyph for i in face}
    result = np.zeros(len(points))
    for i in selected & patch:
        point = points[i]
        hit, _, _, _ = outside.ray_cast(point + direction*1.4, -direction, 1.5)
        if hit is not None:
            result[i] = max(0., (hit-point).dot(direction)+margin)
    for _ in range(28):
        required = result.copy()
        if coherence:
            outer = sorted(selected & patch)
            # A continuous shoulder panel keeps its motif from rippling
            # independently at every skin contact.
            required[outer] = np.maximum(required[outer], np.max(required[outer])*coherence)
            result = np.maximum(result, required)
        for _ in range(13):
            smoothed = result.copy()
            for i in patch:
                smoothed[i] = max(required[i], .44*result[i]+.56*np.mean(result[adjacency[i]]))
            result = smoothed
        candidate = [p + direction*float(offset) for p, offset in zip(points, result)]
        crossings = fit.crossings(candidate, glyph, skin, arm)
        if not crossings:
            break
        active = {i for a, _ in crossings for i in glyph[a]} & patch
        if not active:
            break
        result[list(active)] += .018
        result = np.minimum(result,.64)
    return result, len(crossings)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--margin', type=float, default=.038)
    parser.add_argument('--direction', nargs=3, type=float, default=(.42,.34,.84))
    parser.add_argument('--coherence', type=float, default=0.)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert .02 <= args.margin <= .07 and 0 <= args.coherence <= 1 and sha(args.source)==SOURCE
    recipe = json.loads(args.source.with_name('bake.json').read_text())
    bank = args.source.with_name('native_cloth.npz')
    assert sha(bank)==recipe['raw_samples_sha256']
    args.out.mkdir(parents=True, exist_ok=False)
    with np.load(bank) as data:
        raw = {role:data[role] for role in ('mantle','cloak')}
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    rig = bpy.data.objects['Templar']
    mantle = bpy.data.objects['R39 | mantle']
    body = bpy.data.objects['Foot R1 | body']
    assert rig.animation_data.action.name == recipe['action']
    frame(START)
    _, triangles = fit.evaluated(body)
    arm = arm_faces(body, triangles)
    glyph = emblem_faces(mantle)
    adjacency = [set() for _ in mantle.data.vertices]
    for edge in mantle.data.edges:
        i,j = edge.vertices
        adjacency[i].add(j)
        adjacency[j].add(i)
    pin = mantle.vertex_groups['Hard-sewn edge'].index
    hard = {v.index for v in mantle.data.vertices for g in v.groups if g.group == pin and g.weight > .99}
    assert len(hard)==123
    patch = {i for face in glyph for i in face}
    for _ in range(5):
        patch |= {j for i in patch for j in adjacency[i]}
    patch -= hard
    adjacency = [list(neighbors) for neighbors in adjacency]
    offsets, baseline = [], []
    direction = Vector(args.direction).normalized()
    local_direction = mantle.matrix_world.inverted().to_3x3() @ direction
    times = np.arange(START,END+.01,.5)
    for i, phase in enumerate(times):
        frame(float(phase))
        skin, _ = fit.evaluated(body)
        expected = raw['mantle'][i//2] if i%2==0 else (raw['mantle'][i//2]+raw['mantle'][i//2+1])*.5
        matrix = mantle.matrix_world.copy()
        before = assess(mantle, arm, skin, glyph, check_context=True)
        baseline.append(before)
        direction = (matrix.to_3x3() @ local_direction).normalized()
        offset, remaining = solve(expected,matrix,glyph,skin,arm,patch,adjacency,args.margin,direction,args.coherence)
        offsets.append(offset)
        if i%24 == 0:
            print('FIT',phase,before['emblem_arm'],remaining,round(float(offset.max()),4),flush=True)
    dump(args.out/'baseline.json',dict(phases=times.tolist(), rows=baseline, arm_faces=len(arm),source_sha256=SOURCE))
    assert baseline[0]['emblem_arm'] > 0, 'Shoulder defect not reproduced at the shown frame'
    offsets = np.asarray(offsets)
    phases = list(range(START,END+1))
    corrected = raw['mantle'].copy()
    keys = list(mantle.data.shape_keys.key_blocks)[-len(phases):]
    for i, key in enumerate(keys):
        # Envelope adjacent half-frames, using cyclic addressing at the join.
        ids = [(i*2+j) % (len(times)-1) for j in range(-2,3)]
        buffer = (offsets[ids] * np.array([.86,.96,1,.96,.86])[:,None]).max(axis=0)
        delta = np.asarray(local_direction)
        corrected[i] += buffer[:,None] * delta
    corrected[-1] = corrected[0]
    assert np.array_equal(corrected[:,sorted(hard)],raw['mantle'][:,sorted(hard)])
    for key,sample in zip(keys,corrected,strict=True):
        key.data.foreach_set('co',sample.ravel())
    mantle.data.update()
    results = []
    for phase in times:
        frame(float(phase))
        skin, _ = fit.evaluated(body)
        results.append(assess(mantle,arm,skin,glyph,check_context=True))
    moved = np.linalg.norm(corrected-raw['mantle'],axis=-1)
    stats = dict(arm_faces=len(arm), emblem_faces=len(glyph), hard_pins=len(hard), margin=args.margin,
                 direction=args.direction, coherence=args.coherence,
                 maximum_displacement=float(moved.max()),
                 changed_vertices=int(np.count_nonzero(np.max(moved,axis=0)>1e-6)),
                 baseline_peak=max(r['left_arm'] for r in baseline),
                 corrected_peak=max(r['left_arm'] for r in results),
                 baseline_emblem_peak=max(r['emblem_arm'] for r in baseline),
                 corrected_emblem_peak=max(r['emblem_arm'] for r in results),
                 start_before=baseline[0], start_after=results[0],
                 baseline_totals={k:sum(r[k] for r in baseline) for k in baseline[0]},
                 corrected_totals={k:sum(r[k] for r in results) for k in results[0]})
    dump(args.out/'fit.json',dict(source_sha256=SOURCE,phases=times.tolist(),before=baseline,after=results,stats=stats))
    print('FIT RESULT',json.dumps(stats),flush=True)
    frame(START)
    bpy.context.preferences.filepaths.save_version=0
    saved = args.out/'inspection_frozen.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(saved),compress=True)
    np.savez_compressed(args.out/'native_cloth.npz',mantle=corrected,cloak=raw['cloak'])
    recipe.update(candidate_sha256=sha(saved),raw_samples_sha256=sha(args.out/'native_cloth.npz'),
                  shoulder_fit=dict(source_sha256=SOURCE,**stats))
    dump(args.out/'bake.json',recipe)


if __name__ == '__main__':
    main()
