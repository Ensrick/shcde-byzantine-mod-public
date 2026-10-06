"""R51 step 4: explicit seam closure of the native gallop bake; raw data is never overwritten.

canter_current_r53/close_armor.py unchanged except paths: subtract the measured end-to-start drift with a half-cosine
weight (zero end slope), refusing any armour seam over the same 60 mm limit. Plain Python (numpy):
    py -3 art/mameluke/design_r51/close_loop.py
"""
from pathlib import Path
import numpy as np, json, hashlib
H = Path(__file__).resolve().parent
W = Path('D:/CodexArt/shcde-mameluke-design/design_r51')
raw = np.load(W / 'native_physics_raw.npz'); out = {}; report = {}
phase = np.arange(33) / 32; weight = (.5 - .5 * np.cos(np.pi * phase))[:, None, None]
for name in raw.files:
    q = raw[name]; drift = q[-1] - q[0]
    limit = .06 if 'Quarter_Armor' in name else .002
    maximum = float(np.linalg.norm(drift, axis=1).max())
    assert maximum < limit, ('Native output not stable enough to close', name, maximum, limit)
    closed = q - weight * drift[None, :, :]
    assert np.max(np.abs(closed[-1] - closed[0])) < 1e-9
    out[name] = closed
    report[name] = {'maximum_correction_mm': maximum * 1000,
                    'maximum_added_frame_step_mm': float(np.linalg.norm(np.diff(weight * drift[None, :, :], axis=0), axis=2).max() * 1000),
                    'position_seam_mm': 0., 'source': 'native gallop armour (Mameluke R51)', 'post_bake_collision_pushout': False}
np.savez_compressed(W / 'native_physics_loop.npz', **out)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
(H / 'loop_closure.json').write_text(json.dumps({
    'native_sha256': sha(W / 'native_physics_raw.npz'), 'loop_sha256': sha(W / 'native_physics_loop.npz'),
    'method': 'Subtract measured end-to-start drift with half-cosine weighting (zero endpoint slope); collision and visual review required afterward. No collision pushout, noise, or replacement motion.',
    'surfaces': report}, indent=2))
print(json.dumps(report, indent=2))
