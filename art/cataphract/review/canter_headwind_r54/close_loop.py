"""Pick one gait-aligned 128-frame wind cycle from an R54 trial and close it.

Unlike R53 there is no phase rotation (cape and plume share one wind clock) and
only light temporal smoothing, so the cape stays on its collided path.
Usage: py -3 close_loop.py <cape trial tag> [smoothing passes, default 2] [plume chain tag]
With a plume chain tag the plume comes from plume_chain.py (already periodic,
exact roots, no smoothing) instead of the cloth trial.
"""
import hashlib, json, sys, numpy as np
from pathlib import Path

H = Path(__file__).resolve().parent
R53 = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_current_r53')
W = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_headwind_r54')
tag = sys.argv[1]; passes = int(sys.argv[2]) if len(sys.argv) > 2 else 2
chain_tag = sys.argv[3] if len(sys.argv) > 3 else None
trial = W / tag
raw = np.load(trial / 'cloth_raw.npz'); metrics = json.loads((trial / 'metrics.json').read_text(encoding='utf-8'))
target = np.load(R53 / 'physics_input.npz')
CAPE, PLUME = 'Cataphract_Native_Cloth_Cloak_R1', 'Cataphract_Plume'
LIMITS = {CAPE: .150, PLUME: .080}   # unchanged R53 seam limits

def plume_back(p, pins):
    root = p[:, pins].mean(1); d = np.linalg.norm(p - root[:, None], axis=2); tip = d.mean(0).argsort()[-8:]
    return bool(((p[:, tip].mean(1) - root)[:, 1] > 0).all())

candidates = []
n = len(raw[CAPE])
for start in range(0, n - 128, 32):
    c = {'start_index': start, 'gait_start_phase': 0, 'wind_start_phase_frames': start % 128}
    for name in (CAPE, PLUME):
        q = raw[name][start:start + 129]
        c[name] = float(np.linalg.norm(q[-1] - q[0], axis=1).max())
    c['plume_points_back'] = plume_back(raw[PLUME][start:start + 129], metrics['garments'][PLUME]['protected_root_indices'])
    if chain_tag: c[PLUME] = 0.0; c['plume_points_back'] = True
    c['score'] = c[CAPE] / LIMITS[CAPE] + c[PLUME] / LIMITS[PLUME]
    candidates.append(c)
ok = [c for c in candidates if c['plume_points_back'] and all(c[k] < LIMITS[k] for k in LIMITS)]
assert ok, ('No gait-aligned cycle closes within the unchanged limits with the plume trailing back', candidates)
chosen = min(ok, key=lambda c: c['score']); start = chosen['start_index']

output = {}; report = {}
chain = None
if chain_tag:
    chain = np.load(W / chain_tag / 'plume_chain.npz')['Cataphract_Plume']
    chain_metrics = json.loads((W / chain_tag / 'plume_metrics.json').read_text(encoding='utf-8'))
    assert chain.shape == (129, 52, 3) and chain_metrics['points_back_all_frames'] and chain_metrics['seam_mm'] < LIMITS[PLUME] * 1000
for name in (CAPE, PLUME):
    if name == PLUME and chain is not None:
        pins = metrics['garments'][name]['protected_root_indices']; carry = target[name][np.arange(128) % 32]
        root_error = float(np.linalg.norm(chain[:-1, pins] - carry[:, pins], axis=2).max()); assert root_error < 1e-4
        output[name] = chain.copy(); output[name][-1] = output[name][0]
        report[name] = {'source': f'plume_chain.py ({chain_tag})', 'native_seam_mm': chain_metrics['seam_mm'], 'seam_limit_mm': LIMITS[name] * 1000,
                        'cyclic_binomial_passes': 0, 'native_root_error_mm': root_error * 1000, 'chain_metrics': chain_metrics}
        continue
    q = raw[name][start:start + 129]
    drift = q[-1] - q[0]
    weight = (.5 - .5 * np.cos(np.pi * np.arange(129) / 128))[:, None, None]
    closed = q - weight * drift[None]
    carry = target[name][np.arange(128) % 32]
    pins = metrics['garments'][name]['protected_root_indices']
    root_error = float(np.linalg.norm(q[:-1, pins] - carry[:, pins], axis=2).max())
    assert root_error < .002, ('Detached native roots', name, root_error)
    residual = closed[:-1] - carry; filtered = residual.copy()
    for _ in range(passes):
        filtered = sum(w * np.roll(filtered, s, axis=0) for s, w in [(-2, 1/16), (-1, 4/16), (0, 6/16), (1, 4/16), (2, 1/16)])
    result = carry + filtered; result[:, pins] = carry[:, pins]
    output[name] = np.concatenate([result, result[:1]])
    def motion(a):
        d = np.roll(a, -1, axis=0) - a; dd = np.roll(a, -1, axis=0) - 2 * a + np.roll(a, 1, axis=0)
        return {'step_rms_mm': float(np.sqrt(np.mean(np.sum(d * d, axis=2))) * 1000),
                'second_difference_rms_mm': float(np.sqrt(np.mean(np.sum(dd * dd, axis=2))) * 1000),
                'maximum_vertex_range_mm': float(np.linalg.norm(a.max(axis=0) - a.min(axis=0), axis=1).max() * 1000)}
    report[name] = {'native_seam_mm': float(np.linalg.norm(drift, axis=1).max() * 1000), 'seam_limit_mm': LIMITS[name] * 1000,
                    'closure_displacement_max_mm': float(np.linalg.norm(drift, axis=1).max() * 1000),
                    'smoothing_displacement_max_mm': float(np.linalg.norm(result - closed[:-1], axis=2).max() * 1000),
                    'native_motion': motion(residual), 'final_motion': motion(result - carry),
                    'cyclic_binomial_passes': passes, 'excursion_gain': 1.0, 'native_root_error_mm': root_error * 1000}
np.savez_compressed(W / 'cloth_loop.npz', **output)
receipt = {'trial': tag, 'plume_chain': chain_tag, 'trial_raw_sha256': hashlib.sha256((trial / 'cloth_raw.npz').read_bytes()).hexdigest(),
           'loop_sha256': hashlib.sha256((W / 'cloth_loop.npz').read_bytes()).hexdigest(),
           'chosen': chosen, 'candidates': candidates,
           'method': 'One complete 128-frame wind cycle from a 32-frame gait boundary, plume trailing back on every frame; half-cosine seam closure; light cyclic binomial smoothing on root-relative residuals; exact native roots; no phase rotation, no gain change, no collision pushout.',
           'surfaces': report}
(H / 'loop_receipt.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
settings = {'trial': tag, 'config': metrics['config'], 'garments': metrics['garments'],
            'plume_chain': ({'tag': chain_tag, 'config': chain_metrics['config'], 'script': 'plume_chain.py'} if chain_tag else None),
            'wind': {'mean_strength': metrics['config']['strength'], 'relative_gust': metrics['config']['gust'],
                     'yaw_deg': metrics['config']['yaw_deg'], 'period_frames': 128, 'period_seconds': 3.2, 'direction': 'horse front (-Y) to rear (+Y)',
                     'noise': 0, 'turbulence': 0, 'calibration': 'wind_calibration.json'},
            'protected_inputs': {'setup_scene': str(R53 / 'Native_Physics_Setup_R53.blend'), 'barding_loop': str(R53 / 'native_physics_loop.npz'),
                                 'root_targets': str(R53 / 'physics_input.npz')},
            'status': 'PROPOSED; not reviewed, not installed'}
(H / 'physics_settings.json').write_text(json.dumps(settings, indent=2), encoding='utf-8')
print(json.dumps({'chosen': chosen, 'surfaces': report}, indent=1))
