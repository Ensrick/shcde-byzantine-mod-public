"""R57 step 7a: reopen a saved assembly and record the RENDER geometry and the in-Blender checks (analyze.py does the rest).

Run on the R57 candidate (default) and, read-only, on the approved assembly (which=approved) for the same numbers.
Per barding phase 0..32 (frame == gait phase):
  - evaluated render geometry (subdivision, shells) of R6/R7, both leather strips, R8, R9 and the horse -> npz;
  - R53 leg gate: Blender BVH triangle-pair overlap of the rendered barding against the limb triangles (all three
    vertices limb-weighted > .5 by the canter_current_r53/render.py groups);
  - feet: ball bone head vs the stirrup tread centre in the iron's own frame (as the read-only audit), both sides;
  - candidate only: the saved barding samples equal the loop cache.
Per cloth frame 0..127: cape vs every rendered barding mesh (triangle pairs; cape vertices under the topmost
unthickened lamellar by a vertical ray, canter_headwind_r54/verify.py method). Native rider guard at 0..128.
Writes W/verify_dump_<gait>_<which>.npz and verify_<gait>_<which>_blender.json here.
"""
import bpy, json, sys
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import common_r57 as C

ARGS = dict(a.split('=', 1) for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []))
gait = ARGS['gait']; which = ARGS.get('which', 'candidate'); G = C.GAITS[gait]
if which == 'approved':
    path = Path(G['preview']); assert C.sha(path) == G['preview_sha256']
else:
    build = json.loads((H / f'build_{gait}.json').read_text()); path = Path(build['scene']); assert C.sha(path) == build['sha256']
bpy.ops.wm.open_mainfile(filepath=str(path))
sys.path.insert(0, str(C.REPO / 'art/cataphract/candidates/right_arm_guard_r1')); import safe_pose
scene = bpy.context.scene; rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']; setup = json.loads(rig['cataphract_arm_guard_setup'])
keep = which != 'approved' and build.get('loop_sha256') is None
loop = np.load(C.approved_dir(gait) / 'native_physics_loop.npz') if keep else np.load(C.W / f'native_physics_loop_{gait}.npz') if which != 'approved' else None
horse = bpy.data.objects[C.HORSE]; phys = {n: bpy.data.objects[C.PHYS[n]] for n in C.ARMOR}
edges = {n: bpy.data.objects[C.EDGES[n]] for n in C.ARMOR}; r8 = bpy.data.objects[C.R8]; r9 = bpy.data.objects[C.R9]
stir = bpy.data.objects['Cataphract_R6_Original_Straps_Stirrups']
gnames = [g.name for g in horse.vertex_groups]; lid = set(C.r53_leg_groups(gnames))
limb = np.array([sum(g.weight for g in v.groups if g.group in lid) > .5 for v in horse.data.vertices])
horse.data.calc_loop_triangles()
htris = np.array([tuple(t.vertices) for t in horse.data.loop_triangles], dtype=np.int64)
leg_faces = [tuple(int(i) for i in t) for t in htris if limb[list(t)].all()]
assert limb.sum() > 1000 and len(leg_faces) > 1000, 'empty anatomical leg selection'


def ev(ob, mods=True):
    saved = []
    if not mods:
        for m in ob.modifiers:
            if m.show_viewport: saved.append(m); m.show_viewport = False
        bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles()
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); M = np.array(e.matrix_world)
    co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    tr = np.empty(len(me.loop_triangles) * 3, dtype=np.int32); me.loop_triangles.foreach_get('vertices', tr)
    e.to_mesh_clear()
    for m in saved: m.show_viewport = True
    if saved: bpy.context.view_layer.update()
    return co, tr.reshape(-1, 3)


def bvh(co, tr): return BVHTree.FromPolygons(co.tolist(), tr.tolist(), all_triangles=True)


dump = {}; tris = {}; rows = []; irons = None
OBJ = {'R6': phys[C.ARMOR[0]], 'R7': phys[C.ARMOR[1]], 'R6_edges': edges[C.ARMOR[0]], 'R7_edges': edges[C.ARMOR[1]], 'R8': r8, 'R9': r9}
for k in range(33):
    scene.frame_set(k); bpy.context.view_layer.update()
    HV, _ = ev(horse); legb = BVHTree.FromPolygons(HV.tolist(), leg_faces, all_triangles=True)
    row = {'phase': k, 'leg_triangle_pairs': {}}
    dump.setdefault('horse', []).append(HV.astype(np.float32))
    for lab, ob in OBJ.items():
        P, T = ev(ob); dump.setdefault(lab, []).append(P.astype(np.float32)); tris[lab] = T
        if lab[:2] in ('R6', 'R7'): row['leg_triangle_pairs'][lab] = len(bvh(P, T).overlap(legb))
        if lab == 'R9': row['head_horse_triangle_pairs'] = len(bvh(P,T).overlap(bvh(HV,htris)))
    for lab in ('R6', 'R7'):
        base, _ = ev(OBJ[lab], mods=False); dump.setdefault(lab + '_base', []).append(base.astype(np.float32))
        if loop is not None: row.setdefault('saved_vs_loop_m', {})[lab] = float(np.abs(base - loop[C.ARMOR[0 if lab == 'R6' else 1]][k]).max())
    S, ST = ev(stir, mods=False)
    if irons is None:
        lab_ = C.components(len(S), ST.astype(np.int64)); S0 = S.copy()
        irons = [np.where(lab_ == c)[0] for c in range(lab_.max() + 1) if (lab_ == c).sum() == 20]; assert len(irons) == 2
    row['feet_ball_to_tread_mm'] = {}
    for idx in irons:
        side = 'l' if S0[idx, 0].mean() > 0 else 'r'
        P = S[idx]; c = P.mean(0); c0 = S0[idx].mean(0)
        U, _, Vt = np.linalg.svd((S0[idx] - c0).T @ (P - c)); Rm = Vt.T @ U.T
        if np.linalg.det(Rm) < 0: Vt[-1] *= -1; Rm = Vt.T @ U.T
        tread = idx[S0[idx, 2] < S0[idx, 2].min() + .02]; tc = np.array([S0[tread, 0].mean(), S0[tread, 1].mean(), S0[tread, 2].max()])
        ball = (np.array(rig.matrix_world @ rig.pose.bones[f'ball_{side}'].head) - c) @ Rm + c0
        row['feet_ball_to_tread_mm'][side] = float(np.linalg.norm(ball - tc) * 1000)
    rows.append(row); print('## R57 verify', gait, which, 'phase', k, json.dumps(row['leg_triangle_pairs']), flush=True)
cape = next(o for o in scene.objects if o.type == 'MESH' and o.name.endswith('Native_Cloth_Cloak_R1') and not o.hide_render)
barding = {'R6': phys[C.ARMOR[0]], 'R7': phys[C.ARMOR[1]], 'R6_edges': edges[C.ARMOR[0]], 'R7_edges': edges[C.ARMOR[1]]}
cape_rows = []; guard_fail = 0
cloth_loop=np.load(C.W/'cloth_loop.npz') if which!='approved' else None
saved_cape_error=0.;saved_plume_error=0.
for f in range(129):
    scene.frame_set(f); bpy.context.view_layer.update(); guard_fail += (not safe_pose.require_safe(rig, setup)['pass'])
    if cloth_loop is not None:
        base,_=ev(cape,mods=False);saved_cape_error=max(saved_cape_error,float(abs(base-cloth_loop['Cataphract_Native_Cloth_Cloak_R1'][f]).max()))
        plume=bpy.data.objects['R50_Physics_Cataphract_Plume'];base,_=ev(plume,mods=False);saved_plume_error=max(saved_plume_error,float(abs(base-cloth_loop['Cataphract_Plume'][f]).max()))
    if f == 128: break
    cq, cf = ev(cape); ct = bvh(cq, cf); row = {'frame': f}
    for lab, ob in barding.items():
        aq, af = ev(ob); pairs = len(ct.overlap(bvh(aq, af))); under = 0; depth = 0.
        if lab in ('R6', 'R7'):
            rq, rf = ev(ob, mods=False); rt = bvh(rq, rf)
            for x in cq:
                hit = rt.ray_cast(Vector((x[0], x[1], 3.0)), Vector((0, 0, -1)))
                if hit[0] is not None and x[2] < hit[0].z: under += 1; depth = max(depth, hit[0].z - x[2])
        row[lab] = [pairs, under, depth * 1000]
    cape_rows.append(row)
    if f % 16 == 0: print('## R57 cape', gait, which, f, json.dumps(row), flush=True)
np.savez_compressed(C.W / f'verify_dump_{gait}_{which}.npz', **{k: np.array(v) for k, v in dump.items()}, **{'t|' + k: v for k, v in tris.items()},
                    horse_tris=htris, limb=limb)
(H / f'verify_{gait}_{which}_blender.json').write_text(json.dumps({'gait': gait, 'which': which, 'scene': str(path), 'sha256': C.sha(path),
    'phases': rows, 'cape': cape_rows, 'native_guard_failures_129_frames': guard_fail, 'cape_object': cape.name,
    'leg_selection': {'limb_vertices': int(limb.sum()), 'limb_triangles': len(leg_faces)},'saved_cape_error_m':saved_cape_error,'saved_original_plume_error_m':saved_plume_error}, indent=1))
print('## R57 verify dump done', gait, which, 'guard failures', guard_fail, flush=True)
