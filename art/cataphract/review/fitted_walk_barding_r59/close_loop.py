"""R57 step 4: close the barding loop the Cataphract's way (canter_current_r53/close_armor.py, heavy_walk_r50/close_cycle.py).

Subtract the measured end-to-start drift with half-cosine weighting (zero endpoint slope); raw data is never
overwritten. anchor=start carries the same correction at the start of the cycle instead of the end. The armour limit stays 60 mm (refuses above it). Rigid vertices are exactly periodic (their targets
repeat), so the correction leaves them unchanged; this is asserted.

    py -3 art/cataphract/review/rigid_barding_r57/close_loop.py gait=canter
Writes W/native_physics_loop_<gait>.npz and loop_closure_<gait>.json here.
"""
import json, sys
import numpy as np
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import common_r57 as C

ARGS = dict(a.split('=', 1) for a in sys.argv[1:])
gait = ARGS['gait']; LIMIT = float(ARGS.get('limit', '.06')); ANCHOR = ARGS.get('anchor', 'end')
raw_path = C.W / f'native_physics_selected_{gait}.npz'; raw = np.load(raw_path); part = np.load(C.W / f'partition_{gait}.npz')
approved = json.loads((C.REPO / 'art/cataphract/review' / C.GAITS[gait]['barding_round'] / 'loop_closure.json').read_text())['surfaces']
phase = np.arange(33) / 32; weight = (.5 - .5 * np.cos(np.pi * phase))[:, None, None]
out = {}; report = {}
for name in raw.files:
    a = name.split('_')[1]; R = part[f'rigid_{a}']
    q = raw[name]; assert q.shape[0] == 33
    drift = q[-1] - q[0]; dn = np.linalg.norm(drift, axis=1)
    assert dn[R].max() < 1e-6, ('rigid vertices not periodic', name, dn[R].max())
    maximum = float(dn.max())
    assert maximum < LIMIT, ('Native output not stable enough to close', name, maximum, LIMIT)
    # anchor=end (approved R53/R50): the correction grows toward the end of the cycle, q - w*drift.
    # anchor=start: the same half-cosine correction carried by the start of the cycle instead, q + (1-w)*drift
    # (both close exactly). Used on the walk: the end-anchored correction of the 44 mm hind drift moved the curtain
    # toward its phase-0 place at phases 22-28, where the hind leg is, down to 0.1 mm (3 points inside).
    closed = q - weight * drift[None] if ANCHOR == 'end' else q + (1 - weight) * drift[None]
    assert np.max(np.abs(closed[-1] - closed[0])) < 1e-9 and np.abs(closed[:, R] - q[:, R]).max() < 1e-6
    out[name] = closed
    top = np.argsort(dn)[::-1][:5]
    report[name] = {'anchor': ANCHOR, 'raw_seam_mm': maximum * 1000, 'raw_seam_rigid_mm': float(dn[R].max() * 1000),
                    'vertices_over_10mm': int((dn > .01).sum()), 'worst_vertices': top.tolist(),
                    'worst_vertex_xyz_phase0_m': q[0, top].round(3).tolist(),
                    'maximum_added_frame_step_mm': float(np.linalg.norm(np.diff(weight * drift[None], axis=0), axis=2).max() * 1000),
                    'position_seam_mm': 0., 'limit_mm': LIMIT * 1000,
                    'approved_raw_seam_mm': approved.get(name, {}).get('maximum_correction_mm'),
                    'post_bake_collision_pushout': False}
np.savez_compressed(C.W / f'native_physics_loop_{gait}.npz', **out)
(H / f'loop_closure_{gait}.json').write_text(json.dumps({
    'native_sha256': C.sha(raw_path), 'loop_sha256': C.sha(C.W / f'native_physics_loop_{gait}.npz'),
    'method': 'Subtract measured end-to-start drift with half-cosine weighting (zero endpoint slope), as the approved R53/R50 '
              'closures; rigid vertices unchanged; no collision pushout.', 'surfaces': report}, indent=1))
print(json.dumps({n: round(v['raw_seam_mm'], 2) for n, v in report.items()}))
