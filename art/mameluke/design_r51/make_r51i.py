"""R51i stable fallback (no bake): the WHOLE hind armour rigged to the galloping horse; front cloth = R51f.

Lead decision 2026-10-07: hind armour (R7 and its tail pieces R12/R13) gets no cloth; every vertex uses the R51f
resting treatment (rigid_partition.rigid_barding: fitted to the galloping surface at the constant 32 mm offset, rest
tangent capped 15 mm). R7: all vertices forced rigid, bound to the body minus the lower legs only (so the curtains
follow the haunches and thighs rather than collapsing onto the trunk). The tail pieces are rigged at render time
(render.py modes=tailrig, tail_exclude=lower). Quick inside-the-body count every 4th phase. Writes the r51i cache files.
    py -3 art/mameluke/design_r51/make_r51i.py
"""
import json, shutil, hashlib, sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import rigid_partition as rp
W = Path('D:/CodexArt/shcde-mameluke-design/design_r51')
HIND = 'Cataphract_R7_Hind_Quarter_Armor'
cap = np.load(W / 'capture.npz'); fw = np.load(W / 'capture_fitted.npz'); hw = np.load(W / 'horse_weights.npz')
faces = json.loads((W / 'capture_topology.json').read_text())['collider_faces']['Horse']; body = cap['collider_Horse']
lower = hw['lower_leg'] > .5
ref = fw['fitted_' + HIND][0]
r = rp.rigid_barding(ref, body, faces, lower, 0, .032, 10., None, np.ones(len(ref), bool), keep_tangent=.015)
P = r['positions']; assert np.isfinite(P).all()
inside = []
for k in range(0, 32, 4):
    d = rp.signed_depths(P[k], body[k], faces)
    inside.append({'phase': k, 'inside_vertices': int((d < 0).sum()), 'max_depth_mm': round(float(max(0., -d.min()) * 1000), 1)})
print('## R7 inside (every 4th phase)', [x['inside_vertices'] for x in inside], 'max depth mm', max(x['max_depth_mm'] for x in inside), flush=True)
loop_f = np.load(W / 'native_physics_loop_r51f.npz'); out = {k: loop_f[k].copy() for k in loop_f.files}
out[HIND] = np.concatenate([P, P[:1]])
np.savez_compressed(W / 'native_physics_loop_r51i.npz', **out); np.savez_compressed(W / 'native_physics_raw_r51i.npz', **out)
part = {k: v for k, v in np.load(W / 'rigid_partition_r51f.npz').items()}
part.update({'rigid_R7': r['rigid'], 'by_rule_R7': r['rigid'], 'positions_R7': P, 'normals_R7': r['normals']})
np.savez_compressed(W / 'rigid_partition_r51i.npz', **part)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
(H / 'loop_closure_r51i.json').write_text(json.dumps({'native_sha256': sha(W / 'native_physics_raw_r51i.npz'), 'loop_sha256': sha(W / 'native_physics_loop_r51i.npz'),
    'r51i': 'front = R51f closed front loop; hind = whole R7 rigged to the galloping horse (no cloth)'}, indent=1))
st = json.loads((H / 'physics_settings_r51f.json').read_text()); st['r51i'] = 'front from the R51f bake; hind fully rigged (make_r51i.py), no cloth'
(H / 'physics_settings_r51i.json').write_text(json.dumps(st, indent=1))
shutil.copyfile(W / 'Native_Physics_Baked_R51_r51f.blend', W / 'Native_Physics_Baked_R51_r51i.blend')
(H / 'r51i_hind.json').write_text(json.dumps({'rule': 'all R7 vertices forced rigid; bound to body minus lower legs; offset 32 mm; tangent cap 15 mm',
    'rig_stats': r['stats'], 'inside_every_4th_phase': inside}, indent=1))
