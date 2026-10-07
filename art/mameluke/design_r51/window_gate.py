"""R51f: score every kept loop window of a bake on the horse-leg gate and the seam (factory Blender, BVH only).

For each 33-sample window k of native_physics_cycles_<src>.npz (physics.py keep_cycles=1): BVH triangle overlap of each
armour piece (inner simulated surface, and 4 mm outward = the render's solidify) with the horse leg triangles
(R53 leg set) at its 32 phases, plus the raw seam. Writes window_gate_<src>.json; the caller picks the window with
zero leg crossings and the smallest seam (select_window.py ... pick=<cycle>).
    pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script <this> -Tag ... -ScriptArgs "src=r51f0"
"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import numpy as np
from mathutils.bvhtree import BVHTree
import rigid_partition as rp
W = Path('D:/CodexArt/shcde-mameluke-design/design_r51')
ARGS = dict(a.split('=', 1) for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []))
SRC = ARGS.get('src', 'r51f0')
cap = np.load(W / 'capture.npz'); fw = np.load(W / 'capture_fitted.npz')
topo = json.loads((W / 'capture_topology.json').read_text())
body = cap['collider_Horse']; legset = set(fw['horse_leg_vertices'].tolist())
btris, _ = rp.triangulate(topo['collider_faces']['Horse'])
legtris = [tuple(int(i) for i in t) for t in btris if all(int(i) in legset for i in t)]
legtrees = [BVHTree.FromPolygons(body[k].tolist(), legtris, all_triangles=True) for k in range(32)]
every = np.load(W / f'native_physics_cycles_{SRC}.npz')
rows = []
for k in range((every[every.files[0]].shape[0] - 1) // 32):
    row = {'cycle': 10 + k}
    for n in every.files:
        Q = every[n][32 * k: 32 * k + 33]; tris, _ = rp.triangulate(topo['topology'][n])
        assert Q.shape[1] == len(cap['cloth_' + n][0]), 'refined topology not supported'
        c = 0
        for p in range(32):
            nrm = rp.vertex_normals(Q[p], tris)
            for P in (Q[p], Q[p] + .004 * nrm, Q[p] - .004 * nrm):     # solidify direction-agnostic
                c += len(BVHTree.FromPolygons(P.tolist(), [tuple(t) for t in tris.tolist()], all_triangles=True).overlap(legtrees[p]))
        row[n.split('_')[1] + '_leg_crossings'] = c
        row[n.split('_')[1] + '_seam_mm'] = float(np.linalg.norm(Q[32] - Q[0], axis=1).max() * 1000)
    rows.append(row); print('##', json.dumps(row), flush=True)
(H / f'window_gate_{SRC}.json').write_text(json.dumps(rows, indent=1))
