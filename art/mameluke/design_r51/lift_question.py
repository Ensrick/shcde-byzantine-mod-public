"""R51j: author's note "the rump is still popping up above the horses legs ... lifting up too much on top of the rump where
the horses calf/shoulder meet it". Measurement only (plain Python): per phase, does the rigid top rise because the
horse's own surface rises there, or because the armour-to-horse gap grows?

Region: R51j rigid top vertices (= R51i rig) whose nearest horse body vertex at phase 0 carries upper-leg weight > 0.2
(the haunch/thigh junction), both sides. Per phase: armour z, z of the nearest horse surface point, gap (distance to
the nearest horse surface), and the croup top (highest non-leg body vertex at y 0.25-0.45) for reference.
Same numbers for the R51f rig (top bound to trunk only). Writes lift_question.json.
    py -3 art/mameluke/design_r51/lift_question.py
"""
import json, sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import rigid_partition as rp
W = Path('D:/CodexArt/shcde-mameluke-design/design_r51')
cap = np.load(W / 'capture.npz'); hw = np.load(W / 'horse_weights.npz'); body = cap['collider_Horse']
faces = json.loads((W / 'capture_topology.json').read_text())['collider_faces']['Horse']; tris, _ = rp.triangulate(faces)
trunk = (hw['lower_leg'] + hw['upper_leg']) <= .5
out = {}
for tag, fn in (('R51i/R51j top (bound incl. thighs)', 'rigid_partition_r51j.npz'), ('R51f top (bound to trunk only)', 'rigid_partition_r51f.npz')):
    z = np.load(W / fn); rig = np.where(z['rigid_R7'])[0]; P = z['positions_R7'][:, rig]
    nb = np.sqrt(((P[0][:, None, :] - body[0][None, ::3, :]) ** 2).sum(2)).argmin(1) * 3
    region = hw['upper_leg'][nb] > .2
    X = P[:, region]; rows = []
    for k in range(32):
        t, bw, q, d = rp.closest_on_triangles(X[k], body[k], tris)
        B = body[k][trunk]; croup = B[(B[:, 1] > .25) & (B[:, 1] < .45)][:, 2].max()
        rows.append({'phase': k, 'armour_z': float(X[k][:, 2].mean()), 'surface_z': float(q[:, 2].mean()), 'gap_mm_mean': float(d.mean() * 1000),
                     'gap_mm_max': float(d.max() * 1000), 'croup_top_z': float(croup)})
    a = np.array([r['armour_z'] for r in rows]); s = np.array([r['surface_z'] for r in rows]); g = np.array([r['gap_mm_mean'] for r in rows]); c = np.array([r['croup_top_z'] for r in rows])
    out[tag] = {'region_vertices': int(region.sum()), 'armour_rise_mm (max-min)': float(np.ptp(a) * 1000), 'surface_rise_mm (max-min)': float(np.ptp(s) * 1000),
                'gap_mean_range_mm': [float(g.min()), float(g.max())], 'gap_max_over_phases_mm': float(max(r['gap_mm_max'] for r in rows)),
                'croup_top_rise_mm (max-min)': float(np.ptp(c) * 1000), 'armour_minus_croup_rise_mm (max-min)': float(np.ptp(a - c) * 1000),
                'surface_minus_croup_rise_mm (max-min)': float(np.ptp(s - c) * 1000),
                'corr_armour_vs_surface': float(np.corrcoef(a, s)[0, 1]), 'per_phase': rows}
    print('##', tag, json.dumps({k: (round(v, 1) if isinstance(v, float) else v) for k, v in out[tag].items() if k != 'per_phase'}), flush=True)
(H / 'lift_question.json').write_text(json.dumps(out, indent=1))
