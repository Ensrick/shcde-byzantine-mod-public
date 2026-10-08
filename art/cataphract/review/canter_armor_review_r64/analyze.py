"""R64: inside-the-horse tests on dumped render geometry. Plain Python (scipy).

A point is inside when the generalized winding number of any one horse shell exceeds 0.5 (candidates: nearest-face
side negative or within 10 mm). R6/R7 render points are split rigid / hanging by their nearest simulation vertex at
the same phase (actual original R53 hard-pin mask). Horse region of an inside point = limb when its nearest horse
triangle has a limb-weighted vertex. The inherited 46 mm fitting-distance heuristic is reported independently,
including failures on the unchanged original canter; it is not a universal native cloth acceptance threshold.

    py -3 art/cataphract/review/canter_armor_review_r64/analyze.py gait=canter
Writes verify_<gait>_<which>.json here.
"""
import json, sys
import numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import common_r57 as C

ARGS = dict(a.split('=', 1) for a in sys.argv[1:])
LIFT_LIMIT_MM = 32 + 4 + 10       # fitted offset + 4 mm shell + 10 mm tolerance
gait = ARGS['gait']; which = ARGS.get('which', 'candidate')
d = np.load(C.W / f'verify_dump_{gait}_{which}.npz'); B = json.loads((H / f'verify_{gait}_{which}_blender.json').read_text())
part = np.load(C.W / f'partition_{gait}.npz')
T = d['horse_tris'].astype(np.int64); limb = d['limb']; comp = C.components(len(limb), T); tcomp = comp[T[:, 0]]; ncomp = int(comp.max()) + 1
reuse=ARGS.get('reuse');old_rows=None
if reuse:
    assert reuse=='attempt_105' and which=='candidate' and gait=='canter'
    old=json.loads((H/reuse/f'verify_{gait}_{which}.json').read_text());old_b=json.loads((H/reuse/f'verify_{gait}_{which}_blender.json').read_text())
    assert old['summary']['sha256']==old_b['sha256']=='b4b953ea2a9ecba52a46bdbae9f0402bc98ed2ea36609f70b74336c7fc27338c'
    old_d=np.load(C.W/reuse/f'verify_dump_{gait}_{which}.npz')
    keys=['horse','horse_tris','limb']+[k for k in d.files if k.startswith(('R6','R7','R8','t|R6','t|R7','t|R8'))]
    assert all(np.array_equal(d[k],old_d[k]) for k in keys),'attempt reuse requires exact completed geometry equality'
    old_rows=old['phases'];assert len(old_rows)==33
    (H/'unchanged_analysis_reuse.json').write_text(json.dumps({'original_scene_sha256':old_b['sha256'],'candidate_scene_sha256':B['sha256'],'exact_dump_arrays_compared':keys,'frames':33,'reused_labels':['R6','R7','R6_edges','R7_edges','R8'],'recomputed':'R9 completed containment; all fresh Blender guard/cape/triangle checks'},indent=2))


def inside(P, V):
    dist, tri = C.surf_dist(P, V, T)
    a = V[T[tri, 0]]; n = np.cross(V[T[tri, 1]] - a, V[T[tri, 2]] - a)
    cand = np.where((((P - a) * n).sum(1) < 0) | (dist < .01))[0]
    if not len(cand): return cand, np.zeros(0), np.zeros(0, bool), dist
    w = C.winding_max(P[cand], V, T, tcomp, ncomp); ins = cand[w > .5]
    return ins, dist[ins], limb[T[tri[ins]]].any(1), dist


rows = []
for k in range(33):
    V = d['horse'][k].astype(np.float64); row = {'phase': k}
    for lab in ('R6', 'R7', 'R6_edges', 'R7_edges', 'R8', 'R9'):
        if old_rows is not None and lab!='R9':
            row[lab]=old_rows[k][lab];continue
        P = d[lab][k].astype(np.float64); ins, dep, onlimb, dist = inside(P, V)
        e = {'inside': int(len(ins)), 'max_depth_mm': float(dep.max() * 1000) if len(ins) else 0., 'inside_on_limb': int(onlimb.sum())}
        out = np.ones(len(P), bool); out[ins] = False; e['min_clearance_mm'] = float(dist[out].min() * 1000)
        if lab in ('R6', 'R7'):
            R = part[f'rigid_{lab}']; base = d[lab + '_base'][k].astype(np.float64)
            src = cKDTree(base).query(P[ins])[1] if len(ins) else np.zeros(0, int)
            rr = R[src] if len(src) else np.zeros(0, bool)
            e.update({'inside_rigid': int(rr.sum()), 'inside_hanging': int((~rr).sum()),
                      'max_depth_rigid_mm': float(dep[rr].max() * 1000) if rr.any() else 0.,
                      'max_depth_hanging_mm': float(dep[~rr].max() * 1000) if (~rr).any() else 0.})
            near_src = cKDTree(base).query(P)[1]; rig_pts = R[near_src]
            e['min_clearance_rigid_mm'] = float(dist[rig_pts & out].min() * 1000) if (rig_pts & out).any() else None
            # Lift-off gate: render points inside the rigid region (their 3 nearest simulation vertices all rigid) must
            # stay within offset + shell + tolerance of the horse at every phase.
            interior = R[cKDTree(base).query(P, k=3)[1]].all(1)
            e['lift_rigid_interior_max_mm'] = float(dist[interior].max() * 1000) if interior.any() else None
            e['lift_rigid_interior_points'] = int(interior.sum())
        row[lab] = e
    rows.append(row)
    print(gait, which, k, json.dumps({x: (row[x]['inside'], round(row[x]['max_depth_mm'], 1)) for x in row if x != 'phase'}), flush=True)
ph = rows[:32]
S = {'scene': B['scene'], 'sha256': B['sha256']}
for lab in ('R6', 'R7'):
    S[lab] = {'inside_rigid_points_all_phases': sum(r[lab]['inside_rigid'] for r in rows), 'inside_hanging_points_all_phases': sum(r[lab]['inside_hanging'] for r in rows),
              'max_depth_rigid_mm': max(r[lab]['max_depth_rigid_mm'] for r in rows), 'max_depth_hanging_mm': max(r[lab]['max_depth_hanging_mm'] for r in rows),
              'inside_on_limb_points': sum(r[lab]['inside_on_limb'] for r in rows),
              'phases_with_inside': [r['phase'] for r in ph if r[lab]['inside']],
              'min_clearance_rigid_mm': min(r[lab]['min_clearance_rigid_mm'] for r in rows if r[lab]['min_clearance_rigid_mm'] is not None),
              'lift_off_rigid_interior_max_mm': max(r[lab]['lift_rigid_interior_max_mm'] or 0 for r in rows),
              'lift_off_limit_mm': LIFT_LIMIT_MM,
              'lift_off_pass': max(r[lab]['lift_rigid_interior_max_mm'] or 0 for r in rows) <= LIFT_LIMIT_MM,
              'leg_gate_triangle_pairs': sum(b['leg_triangle_pairs'][lab] + b['leg_triangle_pairs'][lab + '_edges'] for b in B['phases'])}
    S[lab + '_edges'] = {'inside_points_all_phases': sum(r[lab + '_edges']['inside'] for r in rows), 'max_depth_mm': max(r[lab + '_edges']['max_depth_mm'] for r in rows)}
for lab in ('R8', 'R9'):
    S[lab] = {'inside_points_all_phases': sum(r[lab]['inside'] for r in rows), 'phases_with_inside': [r['phase'] for r in ph if r[lab]['inside']],
              'max_depth_mm': max(r[lab]['max_depth_mm'] for r in rows), 'min_clearance_mm': min(r[lab]['min_clearance_mm'] for r in rows),
              'worst_phase': max(ph, key=lambda r: r[lab]['max_depth_mm'])['phase']}
S['feet_ball_to_tread_mm'] = {s: [min(b['feet_ball_to_tread_mm'][s] for b in B['phases']), max(b['feet_ball_to_tread_mm'][s] for b in B['phases'])] for s in ('l', 'r')}
S['cape_vs_barding'] = {lab: {'frames_with_triangle_pairs': sum(1 for r in B['cape'] if r[lab][0]), 'triangle_pairs_total': sum(r[lab][0] for r in B['cape']),
                              'frames_with_cape_under_lamellar_top': sum(1 for r in B['cape'] if r[lab][1]), 'max_under_mm': max(r[lab][2] for r in B['cape'])}
                        for lab in ('R6', 'R7', 'R6_edges', 'R7_edges')}
S['native_guard_failures_129_frames'] = B['native_guard_failures_129_frames']
if 'saved_vs_loop_m' in B['phases'][0]: S['saved_barding_vs_loop_cache_max_m'] = max(max(b['saved_vs_loop_m'].values()) for b in B['phases'])
(H / f'verify_{gait}_{which}.json').write_text(json.dumps({'summary': S, 'phases': rows}, indent=1))
print(json.dumps(S, indent=1))
