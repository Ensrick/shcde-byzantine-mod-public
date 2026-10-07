"""Seal a complete cape trial with the protected R55b plume; no amplitude edits.
Usage: bundled Python prepare.py <trial-folder-name> [--loop-fit].
Default requires a settled <5 mm seam. Explicit loop fitting retains the raw
trajectory and applies a recorded, bounded half-cosine drift correction; it
does not claim the physical simulation itself repeats exactly.
"""
from pathlib import Path
import sys, hashlib, json
import numpy as np

ROOT = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract')
W = ROOT / 'soft_melee_cape_r58'
trial = W / sys.argv[1]
metrics = json.loads((trial / 'cape_metrics.json').read_text())
assert metrics['root_error_m'] < 1e-6
loop_fit = '--loop-fit' in sys.argv[2:]
if loop_fit:
    assert metrics['seam_mm'] < 50.0, 'Too much raw drift for this local fitted proposal.'
else:
    assert metrics['seam_mm'] < 5.0, 'Raw loop has not settled; keep solving or explicitly document loop fitting.'
assert metrics['edge_stretch']['p95'] < 1.06
assert metrics['edge_stretch']['max'] < 1.25, 'Inspect neckline strain; do not hide stretching with a material.'
cape = np.load(trial/'cape_pbd.npz')['Cataphract_Native_Cloth_Cloak_R1'].copy()
assert cape.shape == (73,285,3)
raw = cape.copy()
captured = np.load(ROOT/'mace_swing_r55/capture.npz')['cape']
assert np.max(np.abs(cape[:72,:15]-captured[:,:15])) < 1e-6
if loop_fit:
    drift=cape[-1]-cape[0]
    weight=(.5-.5*np.cos(np.linspace(0,np.pi,len(cape))))[:,None,None]
    cape-=weight*drift[None,:,:]
cape[-1] = cape[0]
plume = np.load(ROOT/'mace_swing_r55/cloth_loop_b.npz')['plume'].copy()
np.savez_compressed(trial/'cloth_loop.npz', cape=cape, plume=plume)
receipt = {
 'status':'PROPOSED, pending complete equipped review and author verdict',
 'cape_cache_sha256':hashlib.sha256((trial/'cape_pbd.npz').read_bytes()).hexdigest(),
 'loop_sha256':hashlib.sha256((trial/'cloth_loop.npz').read_bytes()).hexdigest(),
 'raw_seam_mm':metrics['seam_mm'],
 'loop_processing':'Explicit half-cosine drift closure' if loop_fit else 'Endpoint only on settled physical loop',
 'physical_loop_is_exact':metrics['seam_mm']<0.01,
 'loop_adjustment_max_mm':float(np.linalg.norm(cape-raw,axis=2).max()*1000),
 'amplitude_filter_or_gain':None,
 'root_vertices':15,
 'plume_exactly_matches_approved':True,
 'period_frames':72,'fps':40,
 'scope':'Cape solve only. Original R55b attack controls and appearance remain protected.',
}
(trial/'prepare_receipt.json').write_text(json.dumps(receipt,indent=2))
print(json.dumps(receipt,indent=2))
