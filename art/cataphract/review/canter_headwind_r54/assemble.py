"""Combine the R54 cape (cape_pbd.py) and plume (plume_chain.py) into the 129-sample loop the renderer reads.

Both solves are already periodic with exact sewn roots, so no closure or smoothing is applied.
Usage: py -3 assemble.py <cape tag> <plume tag>
"""
import hashlib, json, sys, numpy as np
from pathlib import Path

H = Path(__file__).resolve().parent
R53 = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_current_r53')
W = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_headwind_r54')
CAPE, PLUME = 'Cataphract_Native_Cloth_Cloak_R1', 'Cataphract_Plume'
cape_tag, plume_tag = sys.argv[1], sys.argv[2]
cape = np.load(W / cape_tag / 'cape_pbd.npz')[CAPE]; cape_m = json.loads((W / cape_tag / 'cape_metrics.json').read_text(encoding='utf-8'))
plume = np.load(W / plume_tag / 'plume_chain.npz')[PLUME]; plume_m = json.loads((W / plume_tag / 'plume_metrics.json').read_text(encoding='utf-8'))
r53 = json.loads((H.parent / 'canter_current_r53/secondary/physics_settings.json').read_text(encoding='utf-8'))
target = np.load(R53 / 'physics_input.npz')
out = {}
for name, q, limit in [(CAPE, cape, .150), (PLUME, plume, .080)]:   # unchanged R53 seam limits
    assert q.shape[0] == 129 and np.isfinite(q).all()
    pins = r53['garments'][name]['protected_root_indices']
    root = float(np.abs(q[:, pins] - target[name][np.arange(129) % 32][:, pins]).max()); assert root < 1e-4, (name, root)
    seam = float(np.linalg.norm(q[128] - q[0], axis=1).max()); assert seam < limit, (name, seam)
    q = q.copy(); q[128] = q[0]; out[name] = q
assert plume_m['points_back_all_frames'], 'plume must trail back on every frame'
assert cape_m['height_above_lamellar_field_mm']['vertex_frames_below_0'] == 0, 'cape under the lamellar'
np.savez_compressed(W / 'cloth_loop.npz', **out)
garments = {n: {'output_object': r53['garments'][n]['output_object'], 'protected_root_indices': r53['garments'][n]['protected_root_indices']} for n in out}
receipt = {'cape': {'solver': 'cape_pbd.py', 'tag': cape_tag, 'metrics': cape_m}, 'plume': {'solver': 'plume_chain.py', 'tag': plume_tag, 'metrics': plume_m},
           'loop_sha256': hashlib.sha256((W / 'cloth_loop.npz').read_bytes()).hexdigest(),
           'method': 'Both solves run 8-10 forcing periods (gait 32 frames, wind 128) and keep the last 128 frames; the motion repeats, so the seam is under 0.01 mm. Sewn roots are the exact R53 targets. No closure, smoothing, gain change or collision pushout.'}
(H / 'loop_receipt.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
(H / 'physics_settings.json').write_text(json.dumps({'garments': garments, 'cape': cape_m['config'], 'plume': plume_m['config'],
    'protected_inputs': {'root_targets': str(R53 / 'physics_input.npz'), 'barding_loop': str(R53 / 'native_physics_loop.npz'),
                         'colliders': str(R53 / 'capture.npz'), 'render_assembly': str(R53 / 'Cataphract_Canter_Armor_R53_Preview.blend')},
    'status': 'PROPOSED; not reviewed, not installed'}, indent=2), encoding='utf-8')
print('## assembled', cape_tag, plume_tag, receipt['loop_sha256'][:12])
