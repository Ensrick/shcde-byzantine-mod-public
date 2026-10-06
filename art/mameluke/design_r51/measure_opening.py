"""R51: front-slit opening of the barding, per phase, for three cases (plain Python, read-only inputs).

The R15 split front armour has 17 slit lip vertex pairs, 5 mm apart at rest (identical indices in both scenes:
same R6 mesh, same MASK). Opening = lip-pair distance; 'hem' = lowest pair.
  cataphract_r53_canter : approved Cataphract canter loop (D:/CodexScratch, read only)
  mameluke_r50_before   : R50 barding as render_back_carry.py evaluates it in the Border Rider gallop
  mameluke_r51_raw_unclosed : R51 native gallop bake, last 33 samples, no seam closure
  mameluke_r51_after    : R51 closed native gallop loop (only when the closure gate passed)
  mameluke_r51b_nolegs_closed : R51b closed loop, rider legs not in the collision set
    py -3 art/mameluke/design_r51/measure_opening.py   -> opening_comparison.json
"""
import json
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
W = Path('D:/CodexArt/shcde-mameluke-design/design_r51')
CAT_W = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_current_r53')
CAT_H = Path(r'C:\Users\danjo\source\repos\shcde-byzantine-mod\art\cataphract\review\canter_current_r53')
N = 'Cataphract_R6_Front_Quarter_Armor'


def pairs(topo, p):
    cnt = {}
    for f in topo:
        for a, b in zip(f, f[1:] + f[:1]):
            k = tuple(sorted((a, b))); cnt[k] = cnt.get(k, 0) + 1
    bv = sorted({i for k, v in cnt.items() if v == 1 for i in k})
    out = sorted([(a, b) for a in bv for b in bv if b > a and (a, b) not in cnt and np.linalg.norm(p[a] - p[b]) < .015], key=lambda ab: p[ab[0], 2])
    return np.array([a for a, b in out]), np.array([b for a, b in out])


def summary(q, A, B):
    d = np.linalg.norm(q[:32, A] - q[:32, B], axis=2) * 1000
    return {'pairs': int(len(A)), 'hem_mm_per_phase': d[:, 0].round(1).tolist(), 'hem_min_mm': float(d[:, 0].min()),
            'hem_max_mm': float(d[:, 0].max()), 'hem_max_phase': int(d[:, 0].argmax()), 'any_pair_max_mm': float(d.max()),
            'phases_hem_over_100mm': int((d[:, 0] > 100).sum())}


result = {}
topo = json.loads((CAT_H / 'capture_receipt.json').read_text())['topology'][N]
cap = np.load(CAT_W / 'capture.npz'); A, B = pairs(topo, cap['cloth_' + N][0])
result['cataphract_r53_canter'] = summary(np.load(CAT_W / 'native_physics_loop.npz')[N], A, B)
topo = json.loads((W / 'capture_topology.json').read_text())['topology'][N]
cap = np.load(W / 'capture.npz'); A2, B2 = pairs(topo, cap['cloth_' + N][0])
assert (A2 == A).all() and (B2 == B).all(), 'slit pair indices differ between the two scenes'
result['mameluke_r50_before'] = summary(cap['r50_before_' + N], A, B)
if (W / 'native_physics_raw.npz').exists():                   # last 33 native samples, no seam closure
    result['mameluke_r51_raw_unclosed'] = summary(np.load(W / 'native_physics_raw.npz')[N], A, B)
if (W / 'native_physics_loop.npz').exists():
    result['mameluke_r51_after'] = summary(np.load(W / 'native_physics_loop.npz')[N], A, B)
if (W / 'native_physics_loop_nolegs.npz').exists():            # R51b: rider legs removed from the collision set
    result['mameluke_r51b_nolegs_closed'] = summary(np.load(W / 'native_physics_loop_nolegs.npz')[N], A, B)
result['slit_pairs'] = [[int(a), int(b)] for a, b in zip(A, B)]
(HERE / 'opening_comparison.json').write_text(json.dumps(result, indent=1))
for k, v in result.items():
    if k != 'slit_pairs': print(k, {x: v[x] for x in ('hem_min_mm', 'hem_max_mm', 'hem_max_phase', 'any_pair_max_mm', 'phases_hem_over_100mm')})
