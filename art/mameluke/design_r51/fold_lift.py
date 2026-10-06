"""R51e: smallest smooth LOCAL lift of the croup-top rigid shell over the horse's phase-8 hip fold.

Lead decision (2026-10-06): "fix it with a smooth, local extra offset only on the croup-top rigid vertices over the
horse's hip fold (falloff to zero, nothing else moves, no global lift rule), as small as gives zero leg/fold crossings
at all 33 phases."

Factory-scene Blender job (BVH only, no .blend):
1. Hind barding per phase = the R51d closed loop; its rigid vertices are the R51d rig (rigid_partition.rigid_barding).
2. Crossing test = the leg gate's own test: BVH triangle overlap between the hind shell (inner simulated surface, and
   the same surface 4 mm outward = the render's solidify) and the horse leg triangles (R53 leg set), every phase.
3. Centre = reference-phase position of the rigid shell vertices of the crossing triangles. Lift =
   rigid_partition.local_lift: amount * (1 - (r/R)^2)^2 within R of the centre, exactly 0 outside, added to those rigid
   vertices' constant offset along their rig normal. Amount searched in 1 mm steps (R = 0.10 m, then 0.15 m) for the
   smallest value with zero crossings at all phases.
4. If no lifted vertex (> 0.1 mm) shares a face with a hanging vertex, the R51d bake is kept: only those pinned rigid
   positions change in the closed loop (pinned vertices equal the rig), written as the *_r51e files on D:.
Writes fold_lift_r51e.json next to this file.
    pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script <this> -Tag claude_mameluke_r51e_lift -TimeoutSec 3600
"""
import json, shutil, hashlib, sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import numpy as np
from mathutils.bvhtree import BVHTree
import rigid_partition as rp
W = Path('D:/CodexArt/shcde-mameluke-design/design_r51')
HIND = 'Cataphract_R7_Hind_Quarter_Armor'
cap = np.load(W / 'capture.npz'); fw = np.load(W / 'capture_fitted.npz'); hw = np.load(W / 'horse_weights.npz')
topo = json.loads((W / 'capture_topology.json').read_text())
faces = topo['collider_faces']['Horse']; body = cap['collider_Horse']; legset = set(fw['horse_leg_vertices'].tolist())
lower = (hw['lower_leg'] + hw['upper_leg']) > .5
ref = fw['fitted_' + HIND][0]
base = rp.rigid_barding(ref, body, faces, lower, 0, .032, .05, .1, None)
rig = base['rigid']
loop = np.load(W / 'native_physics_loop_r51d.npz')[HIND]
assert np.abs(loop[:32][:, rig] - base['positions'][:, rig]).max() < 1e-4, 'loop rigid vertices differ from the rig'
htris, _ = rp.triangulate(topo['topology'][HIND])
btris, _ = rp.triangulate(faces); legtris = [tuple(int(i) for i in t) for t in btris if all(int(i) in legset for i in t)]
legtrees = [BVHTree.FromPolygons(body[k].tolist(), legtris, all_triangles=True) for k in range(32)]


def shell(lift):
    Q = loop[:32].copy(); Q[:, rig] = base['positions'][:, rig] + lift[rig, None] * base['normals'][:, rig]; return Q


def crossings(Q, detail=False):
    total = 0; per = []; tri_ids = set()
    for k in range(32):
        n = rp.vertex_normals(Q[k], htris)
        if np.nanmean((n[rig] * base['normals'][k][rig]).sum(1)) < 0: n = -n            # orient outward like the rig
        c = 0
        for P in (Q[k], Q[k] + .004 * n):
            pairs = BVHTree.FromPolygons(P.tolist(), [tuple(t) for t in htris.tolist()], all_triangles=True).overlap(legtrees[k])
            c += len(pairs); tri_ids.update(a for a, _ in pairs) if (detail and k == 8) else None
        per.append(c); total += c
    return total, per, tri_ids


zero = np.zeros(len(ref))
t0, per0, ids = crossings(shell(zero), detail=True)
print('## crossings before', t0, per0, flush=True)
report = {'crossings_before_per_phase': per0}
hanging = ~rig; boundary = set()
for f in topo['topology'][HIND]:
    if any(hanging[i] for i in f): boundary.update(i for i in f if rig[i])
lift = zero; chosen = None
if t0:
    vids = sorted({int(v) for a in ids for v in htris[a] if rig[v]})
    centre = ref[vids].mean(0); report.update({'centre_ref_m': centre.round(4).tolist(), 'crossing_shell_vertices': vids})
    for R in (.10, .15):
        for mm in range(1, 81):
            lf = rp.local_lift(ref, rig, centre, R, mm / 1000)
            t, per, _ = crossings(shell(lf))
            if t == 0: chosen = (R, mm); lift = lf; break
        print('## radius', R, 'result', chosen, flush=True)
        if chosen: break
    if not chosen: raise SystemExit('no local lift up to 80 mm within 0.15 m clears the crossings')
lifted = np.where(lift > 1e-4)[0]; on_boundary = sorted(set(lifted.tolist()) & boundary)
Q = shell(lift)
depth = [float(rp.signed_depths(Q[k][rig], body[k], faces).min() * 1000) for k in range(32)]
report.update({'radius_m': chosen[0] if chosen else None, 'amount_m': chosen[1] / 1000 if chosen else 0., 'lifted_vertices': int(len(lifted)),
               'lift_max_mm': float(lift.max() * 1000), 'lifted_on_cloth_boundary': on_boundary, 'rebake_needed': bool(on_boundary),
               'crossings_after_per_phase': crossings(Q)[1], 'rigid_min_signed_distance_mm_after': round(min(depth), 1),
               'falloff': 'amount * (1 - (r/R)^2)^2, r = reference-phase distance to the centre; 0 beyond R'})
print('## fold lift', json.dumps({k: v for k, v in report.items() if 'per_phase' not in k}), flush=True)
if not on_boundary:
    old = np.load(W / 'rigid_partition_r51d.npz'); new = {k: old[k] for k in old.files}
    pos = new['positions_R7'].copy(); pos[:, rig] = Q[:, rig]; new['positions_R7'] = pos; new['lift_R7'] = lift
    np.savez_compressed(W / 'rigid_partition_r51e.npz', **new)
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    for kind in ('raw', 'loop'):
        z = np.load(W / f'native_physics_{kind}_r51d.npz'); out = {k: z[k].copy() for k in z.files}
        q = out[HIND]
        if kind == 'loop': q[:32, rig] = Q[:, rig]; q[32, rig] = Q[0, rig]
        else:
            q[:, lifted] = q[:, lifted] + np.concatenate([lift[lifted][None, :, None] * base['normals'][:, lifted]] * 2)[:len(q)]
        np.savez_compressed(W / f'native_physics_{kind}_r51e.npz', **out)
    cl = json.loads((H / 'loop_closure_r51d.json').read_text())
    cl.update({'native_sha256': sha(W / 'native_physics_raw_r51e.npz'), 'loop_sha256': sha(W / 'native_physics_loop_r51e.npz'),
               'r51e': 'R51d closed loop; only the locally lifted pinned rigid vertices change (fold_lift_r51e.json); cloth vertices unchanged'})
    (H / 'loop_closure_r51e.json').write_text(json.dumps(cl, indent=2))
    st = json.loads((H / 'physics_settings_r51d.json').read_text()); st['r51e'] = 'same bake as R51d; see fold_lift_r51e.json'
    (H / 'physics_settings_r51e.json').write_text(json.dumps(st, indent=1))
    shutil.copyfile(W / 'Native_Physics_Baked_R51_r51d.blend', W / 'Native_Physics_Baked_R51_r51e.blend')
(H / 'fold_lift_r51e.json').write_text(json.dumps(report, indent=1))
