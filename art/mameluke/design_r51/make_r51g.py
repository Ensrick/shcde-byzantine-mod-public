"""R51g (no cloth bake): the RESTING hind region becomes one solid shell moving rigidly with the croup/hip.

Author correction 2026-10-06: "The parts HANGING should have physics. The parts RESTING should REST." The R51f hanging
curtains keep their cloth bake. The R51f resting (rigid) hind vertices no longer follow the deforming skin per vertex.
Each phase gets ONE rigid transform (rotation + translation, Kabsch least squares) of the horse's trunk surface under
the shell (non-leg body vertices within 120 mm of the shell's phase-0 anchors). It is applied to the shell's phase-0
pose (fitted 32 mm offset), so the shell keeps its shape: no creases, no lift.
Boundary: resting vertices sharing a face with a hanging vertex keep the baked pin positions (the existing cloth was
pinned there); a band of 60 mm blends from those to the rigid shell (smoothstep). Reports the boundary mismatch, the
blend and a quick inside-the-body count. Writes the r51g cache files for render.py (front = R51f loop unchanged).
    py -3 art/mameluke/design_r51/make_r51g.py
"""
import json, shutil, hashlib, sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import rigid_partition as rp
W = Path('D:/CodexArt/shcde-mameluke-design/design_r51')
HIND = 'Cataphract_R7_Hind_Quarter_Armor'; BAND = .06; NEAR = .12
cap = np.load(W / 'capture.npz'); hw = np.load(W / 'horse_weights.npz'); body = cap['collider_Horse']
faces_h = json.loads((W / 'capture_topology.json').read_text())
faces = faces_h['collider_faces']['Horse']; topo = faces_h['topology'][HIND]
part = {k: v for k, v in np.load(W / 'rigid_partition_r51f.npz').items()}
rig = part['rigid_R7']; Prig = part['positions_R7']                  # R51f rig (per-vertex skin following)
loop = np.load(W / 'native_physics_loop_r51f.npz'); L = loop[HIND]   # 33 samples; resting = Prig, hanging = cloth
X0 = Prig[0][rig]
trunk = (hw['lower_leg'] + hw['upper_leg']) <= .5
B0 = body[0]; cand = np.where(trunk)[0]
d = np.sqrt(((B0[cand][:, None, :] - X0[None, ::4, :]) ** 2).sum(2)).min(1)
patch = cand[d < NEAR]; print('## croup/hip patch body vertices', len(patch), flush=True)


def kabsch(A, B):
    ca, cb = A.mean(0), B.mean(0); U, S, Vt = np.linalg.svd((A - ca).T @ (B - cb))
    D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]); R = Vt.T @ D @ U.T
    return R, cb - R @ ca


rigid_pos = np.zeros((32, int(rig.sum()), 3)); fit_rms = []
for k in range(32):
    R, t = kabsch(B0[patch], body[k][patch]); rigid_pos[k] = X0 @ R.T + t
    fit_rms.append(float(np.sqrt(((B0[patch] @ R.T + t - body[k][patch]) ** 2).sum(1).mean()) * 1000))
# boundary handling: resting vertices on a face with a hanging vertex keep the baked pin trajectory; 60 mm smoothstep band
ri = np.where(rig)[0]; boundary = set()
for f in topo:
    if any(not rig[i] for i in f): boundary.update(i for i in f if rig[i])
bidx = np.array(sorted(boundary)); dist = np.sqrt(((X0[:, None, :] - Prig[0][bidx][None, :, :]) ** 2).sum(2)).min(1)
s = np.clip(dist / BAND, 0, 1); w = s * s * (3 - 2 * s)                 # 0 at the boundary, 1 beyond 60 mm
new = (1 - w)[None, :, None] * Prig[:32][:, rig] + w[None, :, None] * rigid_pos
mism = np.linalg.norm(rigid_pos - Prig[:32][:, rig], axis=2)
bmis = mism[:, np.isin(ri, bidx)]
print('## boundary mismatch rigid-transform vs baked pins: max %.1f mm, mean %.1f mm; shell interior change max %.1f mm' %
      (bmis.max() * 1000, bmis.mean() * 1000, mism.max() * 1000), flush=True)
inside = []
for k in range(32):
    dd = rp.signed_depths(new[k], body[k], faces)
    inside.append({'phase': k, 'inside_vertices': int((dd < 0).sum()), 'max_depth_mm': round(float(max(0., -dd.min()) * 1000), 1)})
print('## resting shell inside the body per phase', [x['inside_vertices'] for x in inside], 'max depth mm', max(x['max_depth_mm'] for x in inside), flush=True)
out = {k: loop[k].copy() for k in loop.files}; q = out[HIND]; q[:32, rig] = new; q[32, rig] = new[0]
np.savez_compressed(W / 'native_physics_loop_r51g.npz', **out); np.savez_compressed(W / 'native_physics_raw_r51g.npz', **out)
part['positions_R7'] = np.where(rig[None, :, None], np.concatenate([q[:32]]), part['positions_R7'])
np.savez_compressed(W / 'rigid_partition_r51g.npz', **part)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
(H / 'loop_closure_r51g.json').write_text(json.dumps({'native_sha256': sha(W / 'native_physics_raw_r51g.npz'), 'loop_sha256': sha(W / 'native_physics_loop_r51g.npz'),
    'r51g': 'R51f loop; resting hind vertices replaced by the croup rigid-transform shell (make_r51g.py); hanging cloth unchanged'}, indent=1))
st = json.loads((H / 'physics_settings_r51f.json').read_text()); st['r51g'] = 'R51f bake; resting hind = rigid shell (make_r51g.py)'
(H / 'physics_settings_r51g.json').write_text(json.dumps(st, indent=1))
shutil.copyfile(W / 'Native_Physics_Baked_R51_r51f.blend', W / 'Native_Physics_Baked_R51_r51g.blend')
(H / 'r51g_resting_shell.json').write_text(json.dumps({'patch_vertices': int(len(patch)), 'patch_radius_m': NEAR, 'band_m': BAND,
    'kabsch_fit_rms_mm_per_phase': [round(x, 1) for x in fit_rms], 'boundary_vertices': int(len(bidx)),
    'boundary_mismatch_mm': {'max': float(bmis.max() * 1000), 'mean': float(bmis.mean() * 1000)},
    'interior_change_vs_r51f_max_mm': float(mism.max() * 1000), 'inside_per_phase': inside}, indent=1))
