"""Check actual native241..481 inputs against the restored original run1..241."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'combat_ready_slash_r17'))
from common_r17 import dump, fit, frame, sha

source = Path(sys.argv[sys.argv.index('--source') + 1])
out = Path(sys.argv[sys.argv.index('--out') + 1])
r = json.loads(source.with_name('bake.json').read_text())
assert sha(source) == r['candidate_sha256']
assert r['native_startup']['capture_verification']['samples'] == 481
bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
infos = r['mantle_correction']['closed_collision_inputs']
for name in {info[field] for info in infos for field in ('source', 'object')}:
    obj = bpy.data.objects[name]
    obj.hide_viewport = False
    obj.hide_set(False)
rows = []
for phase in np.arange(1, 241.001, .5):
    frame(float(phase))
    actuals = {name:np.array([list(point) for point in fit.evaluated(bpy.data.objects[name])[0]])
               for name in {info['source'] for info in infos}}
    native_phase = float(phase + 240)
    frame(native_phase)
    for info in infos:
        obj = bpy.data.objects[info['object']]
        keys = obj.data.shape_keys
        assert keys.use_relative
        index = round((native_phase-1)/info['phase_step'])+1
        active = {i:key.value for i, key in enumerate(keys.key_blocks) if i and key.value != 0}
        assert active == {index:1.}, (native_phase, obj.name, active)
        points, faces = fit.evaluated(obj)
        actual = actuals[info['source']]
        expected = actual[info['source_indices']]
        selected = actual[info['selection_indices']]
        if info.get('actual_closed_surface'):
            assert float(np.abs(expected[info['aliases']]-actual).max()) < 2e-6
            if info['centroid_support']:
                expected = np.concatenate((expected, np.array([expected[ids].mean(axis=0) for ids in info['centroid_support']])))
            assert [list(p.vertices) for p in obj.data.polygons] == info['topology_faces']
        else:
            radial = expected-selected.mean(axis=0)
            expected = expected + info['radial_padding']*radial/np.linalg.norm(radial, axis=1)[:, None]
        error = float(np.abs(np.array([list(point) for point in points])-expected).max())
        tree = BVHTree.FromPolygons(points, faces, all_triangles=True)
        outside = []
        for item in selected:
            point = Vector(item)
            near, normal, _, _ = tree.find_nearest(point)
            outside.append((point-near).dot(normal))
        volume = sum(points[a].dot(points[b].cross(points[c])) for a,b,c in faces)/6
        edges = {}
        for face in faces:
            for a,b in zip(face, face[1:]+face[:1]):
                edge = tuple(sorted((a,b)))
                edges[edge] = edges.get(edge, 0)+1
        assert all(value == 2 for value in edges.values()) and volume > 0
        rows.append(dict(source_frame=float(phase), native_frame=native_phase, object=obj.name,
            maximum_source_track_error=error, selected_skin_outside=max(outside), signed_volume=volume))
    if phase % 60 == 0:
        print('R25 CAPTURE INPUT', phase, flush=True)
report = dict(source_sha256=sha(source), rows=rows, samples=481,
    maximum_source_track_error=max(item['maximum_source_track_error'] for item in rows),
    maximum_selected_skin_outside=max(item['selected_skin_outside'] for item in rows),
    source_tracking_passed=all(item['maximum_source_track_error'] < 2e-6 for item in rows),
    coverage_passed=all(item['selected_skin_outside'] < .001 for item in rows),
    closed_outward=True, exact_active_weights_verified=True,
    old_preroll_repeat='Not applicable to deliberate initial60-frame dressing; actual capture is checked against original run.',
    scope='All481 integer/half captured phases, actual capped skin aliases/centroids and equipment witnesses; not global cloth or continuous-time proof.')
dump(out, report)
assert report['source_tracking_passed'] and report['coverage_passed'], 'Actual capture input gates failed; all rows preserved'
print('R25 CAPTURE INPUTS VERIFIED', report['maximum_source_track_error'], flush=True)
