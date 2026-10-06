"""R51c: which barding region penetrates the horse body, per phase (simulated vertices; factory scene, no .blend).

A barding vertex is inside the horse when the nearest body face normal says so AND a 3-ray parity vote agrees.
Each hit is classed by barding region (original weights from capture_fitted.npz: 'neck' = Neck1-3+Head weight > .5,
'fitted' = Full_upper_barding > .5, else 'free'; hind refinement vertices count as fitted) and by the nearest horse
face (leg region = all face vertices in the R53 leg set). Cases: the approved Cataphract R53 canter loop (its own
capture, read only), Mameluke R51 faithful raw, R51b no-legs loop, and R51c when present.
    pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script <this> -Tag claude_mameluke_r51_clip -TimeoutSec 3600
Writes clip_analysis.json next to this file.
"""
import sys, json
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = Path(__file__).resolve().parent
W = Path('D:/CodexArt/shcde-mameluke-design/design_r51')
CW = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_current_r53')
CH = Path(r'C:\Users\danjo\source\repos\shcde-byzantine-mod\art\cataphract\review\canter_current_r53')
F, H = 'Cataphract_R6_Front_Quarter_Armor', 'Cataphract_R7_Hind_Quarter_Armor'
fw = np.load(W / 'capture_fitted.npz'); legset = set(fw['horse_leg_vertices'].tolist())


def regions(a, n):
    neck = sum(fw[f'w_{a}_{b}'] if f'w_{a}_{b}' in fw.files else 0 for b in ('Neck1', 'Neck2', 'Neck3', 'Head')) > .5
    fitted = fw[f'w_{a}_Full_upper_barding'] > .5
    lab = np.where(neck, 'neck', np.where(fitted, 'fitted', 'free'))
    return np.concatenate([lab, np.array(['fitted'] * (n - len(lab)))])


def parity(tree, p):
    votes = 0
    for d in ((1, 0, 0), (0, 1, 0), (0, 0, 1)):
        n, o, d = 0, Vector(p), Vector(d)
        for _ in range(64):
            hit = tree.ray_cast(o, d)
            if hit[0] is None: break
            n += 1; o = hit[0] + d * 1e-5
        votes += n % 2
    return votes >= 2


def analyse(horse, faces, barding):
    leg_face = [all(i in legset for i in f) for f in faces]
    rows = []
    for p in range(32):
        tree = BVHTree.FromPolygons(horse[p].tolist(), faces, all_triangles=False); row = {'phase': p}
        for key, (q, lab) in barding.items():
            hits = {}
            for i, x in enumerate(q[p]):
                loc, nrm, fi, dist = tree.find_nearest(Vector(x))
                if loc is None or dist > .35 or (Vector(x) - loc).dot(nrm) >= 0: continue
                if not parity(tree, x): continue
                k = f"{lab[i]}{'_leg' if leg_face[fi] else ''}"
                h = hits.setdefault(k, [0, 0., []]); h[0] += 1; h[1] = max(h[1], dist * 1000); h[2].append([i] + [round(float(c), 3) for c in x])
            row[key] = {k: {'vertices': v[0], 'max_depth_mm': round(v[1], 1), 'hits': v[2][:20]} for k, v in hits.items()}
        rows.append(row)
    return rows


cases = {}
ccap = np.load(CW / 'capture.npz'); cfaces = json.loads((CH / 'capture_receipt.json').read_text())['collider_faces']['Horse']
cl = np.load(CW / 'native_physics_loop.npz')
cases['cataphract_r53_canter_loop'] = (ccap['collider_Horse'], cfaces, {a: (cl[n], regions(a, cl[n].shape[1])) for a, n in (('R6', F), ('R7', H))})
mcap = np.load(W / 'capture.npz'); mfaces = json.loads((W / 'capture_topology.json').read_text())['collider_faces']['Horse']
for tag, fn in (('mameluke_r51_faithful_raw', 'native_physics_raw.npz'), ('mameluke_r51b_nolegs_loop', 'native_physics_loop_nolegs.npz'),
                ('mameluke_r51c_raw', 'native_physics_raw_r51c.npz'), ('mameluke_r51c_loop', 'native_physics_loop_r51c.npz')):
    if (W / fn).exists():
        z = np.load(W / fn); cases[tag] = (mcap['collider_Horse'], mfaces, {a: (z[n], regions(a, z[n].shape[1])) for a, n in (('R6', F), ('R7', H))})
out = {}
for tag, (horse, faces, barding) in cases.items():
    rows = analyse(horse, faces, barding); out[tag] = rows
    tot = {}
    for r in rows:
        for a in ('R6', 'R7'):
            for k, v in r[a].items():
                t = tot.setdefault(f'{a}_{k}', [0, 0., []]); t[0] += v['vertices']; t[1] = max(t[1], v['max_depth_mm'])
                if v['vertices']: t[2].append(r['phase'])
    out[tag + '_summary'] = {k: {'vertex_phase_sum': v[0], 'max_depth_mm': v[1], 'phases': v[2]} for k, v in tot.items()}
    print('##', tag, json.dumps(out[tag + '_summary']), flush=True)
(HERE / 'clip_analysis.json').write_text(json.dumps(out, indent=1))
