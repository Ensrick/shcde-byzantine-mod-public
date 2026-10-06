"""Rigged mantle for the rebuilt Lord (Claude, 2026-10-06).

Author decision 2026-10-06: "Rigged mantle": keep the shoulder-wrapping R43 mantle as shaped,
no physics; the shoulder parts follow the arms so they are lifted instead of clipped.
Author 2026-10-06: "Make sure the mantle is rightly attached and rigged at the right points."

blender -b <Lord_Rebuild_Base.blend> --python rig_cape.py -- <a_pose.json> <out.blend>

The R43 mantle was settled by cloth in the R43 static A-pose (model_edits/r43/README.md), so its
stored shape belongs to that pose, not to the rig's rest pose. In R43 its edges tuck under the
cuirass and the jacket in places (about 300 points more than 1 cm under each, measured), so it
must not be pushed out of them wholesale: the first trials did that and tore it into flaps.
What went wrong before (measured 2026-10-06):
- The copy of the mantle in the R20 scene, which the asset library took, is not R43's placement:
  8.5 cm off on average and 4.6 cm low at the shoulders, so the jacket's shoulders covered it.
  The drape is now read from the R43 scene itself.
- The sleeves and bracers are hollow two-wall shells; a nearest-surface test flips between the
  walls. Arm pieces collide only through faces that face away from the arm bone.
Steps:
1. Pose the clean rig in that A-pose (a_pose.json from transfer_motion.py extract).
2. Read R43's drape, mapped like every R20 piece (inverse R5 height, the Lord's uniform scale).
3. Carry it onto this body: each point keeps its offset from the R43 piece it was draped on
   (the frozen "R43 collision" copies in the R43 scene, mapped the same way) and is re-placed
   at that offset from the same piece here. The cuirass, belt and cushion are identical
   (mapped gap 0); the sleeves differ (the left sleeve's top is 6 cm higher here). The bare
   arms' faces that R43 had deleted under the sleeves are hidden the same way (r43_hidden, a
   reversible modifier); the jacket is kept whole (hiding its R43-deleted faces opened holes at
   the shoulders once the arms rose).
4. Fit: wherever a point is still deeper under a piece than it was in R43 (or than FIT_MARGIN
   where it was clear), push it out, spreading each push with a Gaussian over the mantle so whole
   regions move together and the folds keep their shape. Both cloth layers (vertex i and i+N)
   move by the same amount.
5. Skin it from the piece it lies on: cuirass, jacket, or sleeves (upper-arm share capped at
   ARM_CAP so a raised arm cannot stand a flap up beside the head); no leg influence; weights
   smoothed over the mantle so neighbouring cloth cannot part in motion.
6. Invert the skinning so the rig reproduces the fitted drape in the A-pose (bind_error_m), and
   deforms it from there.
7. KEEP_OUTSIDE Geometry Nodes after the Armature modifier, every frame: a point is pushed out
   of a piece only when the pose takes it deeper than it was at the bind (stored per point as
   the keep_gap_* attributes, at most GN_MARGIN), so the tuck-under stays and new clipping goes.

Attachment: the sewn neck-seam and chest-clasp anchors of the approved R43 cape (vertex group
"R43 neck seam and chest clasp anchors" on the R20 cape, 67 points, both cloth layers) are bound
100% to the chest bone spine_03, blending into the free weights over ANCHOR_FALLOFF. The gold
clasp, emblem and concealed pin are rigid on spine_03 too, so the clasp and the sewn points move
as one.
"""
import bpy, json, sys
import numpy as np
from pathlib import Path
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / 'tools'), str(HERE.parent / 'animation_review')]
import gear_kit as gk, guard_attachment_bindings as bindings

A = sys.argv[sys.argv.index('--') + 1:]
POSE, OUT = Path(A[0]), Path(A[1])
R43 = HERE.parent / 'model_edits/r43/Lord_Model_R43_Deep_Woven_Draped_Cape.blend'
R20 = 'D:/CodexArtBackups/lord-attack-r20/Lord_R20_Soft_Crouched_Attack_REVIEW.blend'
# R43 cloth surface -> the same piece in the rebuild
PIECES = {'Male_Peasant_Body': 'Male_Peasant_Body', 'Male_Peasant_Arms': 'Male_Peasant_Arms',
          'Lord_Gilded_Shoulder_L': 'Lord_Guard_R3_Bound_Sleeve_L', 'Lord_Gilded_Shoulder_R': 'Lord_Guard_R3_Bound_Sleeve_R',
          'Lord_R14_Lamellar_Torso': 'Lord_R14_Lamellar_Torso', 'Lord_R14_Belt': 'Lord_R14_Belt',
          'Lord_R14_Waist_Cushion': 'Lord_R14_Waist_Cushion', 'Lord_R25_AsImported_Donor_Skirt': 'Lord_R12_Articulated_Lamellar_Skirt'}
REACH = .06                                          # metres; nearest-surface tests beyond this are ignored
CARRY_REACH, CARRY_SIGMA = .08, .02
FIT_MARGIN, FIT_TOL, FIT_GAIN, FIT_STAGES = .01, .002, 1.5, ((.04, 15), (.02, 15), (.01, 20))   # stages: (sigma m, steps)
ANCHOR_FALLOFF, ARM_CAP, WEIGHT_SMOOTH = .08, .5, 20   # trials 2026-10-06: .03 / 1.0 / 10 looked the same
KEEP = ['Male_Peasant_Body', 'Male_Peasant_Arms', 'Lord_Guard_R3_Bound_Sleeve_L', 'Lord_Guard_R3_Bound_Sleeve_R',
        'Lord_R14_Lamellar_Torso', 'Lord_R14_Waist_Cushion', 'Lord_Varangian_Bracer_L', 'Lord_Varangian_Bracer_R']
GN_MARGIN, GN_TOL, GN_BLUR = .006, .003, (8, 3)       # metres; slack for smooth vs face normals; blur iterations x rounds
GN_REACH = .06                                       # .10 looked the same

# 1. A-pose.
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']; cape = bpy.data.objects['Lord_R43_Settled_Cape']
pose = json.loads(POSE.read_text())['frames'][0]['pose']
if rig.animation_data: rig.animation_data.action = None
rig.data.pose_position = 'POSE'
for pb in rig.pose.bones:
    pb.matrix_basis = Matrix([list(r) for r in pose[pb.name]]) if pb.name in pose else Matrix.Identity(4)
bpy.context.view_layer.update()

# 2. Stored drape in world space.
for m in list(cape.modifiers): cape.modifiers.remove(m)
for g in list(cape.vertex_groups): cape.vertex_groups.remove(g)
for a in [a.name for a in cape.data.attributes if a.name.startswith('keep_gap_')]: cape.data.attributes.remove(cape.data.attributes[a])
mw = cape.matrix_world.copy(); inv = mw.inverted(); M = np.array(mw)
P = np.array([list(mw @ v.co) for v in cape.data.vertices]); n_all = len(P); N = n_all // 2
assert n_all == 2 * N, 'expected a two-layer mantle'
# The drape comes from the approved R43 scene itself, mapped like everything else (inverse R5
# height, then this figure's scale). The copy carried in the R20 animation scene (and so in the
# asset library) is not R43's placement: measured 8.5 cm off on average, 4.6 cm low at the
# shoulders, which put the mantle under the jacket's shoulders.
with bpy.data.libraries.load(str(R43)) as (_s, _d): _d.objects = ['Lord_R43_Settled_Cape']
_src = _d.objects[0]
Q = np.array([list(bindings.inverse_height(_src.matrix_world @ v.co)) for v in _src.data.vertices]) @ M[:3, :3].T + M[:3, 3]
bpy.data.objects.remove(_src)
assert len(Q) == n_all, ('R43 drape has a different vertex count', len(Q), n_all)
r20_copy_offset_m = dict(mean=round(float(np.linalg.norm(Q - P, axis=1).mean()), 4), max=round(float(np.linalg.norm(Q - P, axis=1).max()), 4))
P = Q
E = np.array([e.vertices[:] for e in cape.data.edges]); E1 = E[(E < N).all(1)]      # first-layer edges
deg1 = np.maximum(np.bincount(E1.ravel(), minlength=N), 1)
def kernel(X, sigma):                                 # Gaussian over 3D distance, cut at 3 sigma
    X = X.astype(np.float32); K = np.empty((len(X), len(X)), np.float32)
    for s in range(0, len(X), 512):
        d2 = ((X[s:s + 512, None, :] - X[None, :, :]) ** 2).sum(2)
        K[s:s + 512] = np.where(d2 < (3 * sigma) ** 2, np.exp(-d2 / (2 * sigma ** 2)), 0)
    return K
def tree_of(co, tris): return BVHTree.FromPolygons(np.asarray(co).tolist(), np.asarray(tris).tolist(), all_triangles=True)
def signed(tr, p, reach=REACH):                       # (signed distance, nearest, normal) or None
    near, nrm, _, d = tr.find_nearest(Vector(p))
    if near is None or d > reach: return None
    return nrm.dot(Vector(p) - near), near, nrm
# The sleeves (and bracers) are hollow two-wall shells: a point between the walls is about as near
# to the inner wall, facing in, as to the outer wall, facing out, and the nearest-surface test
# flips between them (it stalled the fit and moved the bind pose by 5 cm). Arm pieces therefore
# collide only through triangles facing away from the nearest arm bone axis.
ARM_PIECES = {'Male_Peasant_Arms', 'Lord_Guard_R3_Bound_Sleeve_L', 'Lord_Guard_R3_Bound_Sleeve_R', 'Lord_Varangian_Bracer_L', 'Lord_Varangian_Bracer_R'}
rw = rig.matrix_world
SEG = np.array([[list(rw @ rig.pose.bones[f'{b}_{s}'].head), list(rw @ rig.pose.bones[f'{b}_{s}'].tail)]
                for s in 'lr' for b in ('upperarm', 'lowerarm', 'hand')])
def outward(co, tris):                                # per triangle: faces away from the nearest arm axis
    a, b, c = co[tris[:, 0]], co[tris[:, 1]], co[tris[:, 2]]
    cen, nrm = (a + b + c) / 3, np.cross(b - a, c - a)
    best, radial = np.full(len(tris), np.inf), np.zeros_like(cen)
    for h, t in SEG:
        u = np.clip(((cen - h) @ (t - h)) / ((t - h) @ (t - h)), 0, 1); r = cen - (h + u[:, None] * (t - h))
        dd = (r * r).sum(1); closer = dd < best; best[closer] = dd[closer]; radial[closer] = r[closer]
    return (nrm * radial).sum(1) > 0
HIDE = "R43 hidden faces"                            # modifier name on the pieces in HIDE_PIECES
HIDE_PIECES = ['Male_Peasant_Arms']
def piece_mesh(name):                                 # full posed world co, triangles, triangle -> polygon, polygon count
    ob = bpy.data.objects[name]; hide = [m for m in ob.modifiers if m.name == HIDE]
    for m in hide: m.show_viewport = False
    bpy.context.view_layer.update()
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh()
    co = np.array([list(ev.matrix_world @ v.co) for v in me.vertices]); me.calc_loop_triangles()
    tris = np.array([t.vertices[:] for t in me.loop_triangles]); tp = np.array([t.polygon_index for t in me.loop_triangles])
    n = len(me.polygons); ev.to_mesh_clear()
    for m in hide: m.show_viewport = True
    keep = outward(co, tris) if name in ARM_PIECES else np.ones(len(tris), bool)
    return co, tris, tp, n, keep
def hidden_faces_group():                             # deletes the faces flagged r43_hidden
    ng = bpy.data.node_groups.get('Lord_R43_Hidden_Faces')
    if ng: return ng
    ng = bpy.data.node_groups.new('Lord_R43_Hidden_Faces', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    gi, go = ng.nodes.new('NodeGroupInput'), ng.nodes.new('NodeGroupOutput')
    na = ng.nodes.new('GeometryNodeInputNamedAttribute'); na.data_type = 'BOOLEAN'; na.inputs['Name'].default_value = 'r43_hidden'
    dl = ng.nodes.new('GeometryNodeDeleteGeometry'); dl.domain = 'FACE'
    ng.links.new(gi.outputs[0], dl.inputs['Geometry']); ng.links.new(next(s for s in na.outputs if s.name == 'Attribute' and s.enabled), dl.inputs['Selection'])
    ng.links.new(dl.outputs['Geometry'], go.inputs[0])
    return ng

# 3. Carry onto this body. Pieces with different topology (jacket, bare arms): R43 had deleted
# faces hidden under the cuirass and sleeves (R41 "hide coat beneath chest armor", R12/R6 covered
# arms) that the rebuild kept. Faces more than 1.5 cm from the R43 surface are left out of the
# fit, and hidden (r43_hidden, a reversible modifier) on the pieces in HIDE_PIECES.
with bpy.data.libraries.load(str(R43)) as (_s, _d): _d.objects = ['R43 collision ' + k for k in PIECES]
old_trees, new_trees, same_mesh_gap = [], [], {}
for ob, new_name in zip(_d.objects, PIECES.values()):
    co = np.array([list(bindings.inverse_height(ob.matrix_world @ v.co)) for v in ob.data.vertices]) @ M[:3, :3].T + M[:3, 3]
    ob.data.calc_loop_triangles()
    ot_all = np.array([t.vertices[:] for t in ob.data.loop_triangles])
    old_trees.append(tree_of(co, ot_all[outward(co, ot_all)] if new_name in ARM_PIECES else ot_all))
    q, t, tp, npoly, keep = piece_mesh(new_name)
    if len(co) == len(q):
        same_mesh_gap[new_name] = round(float(np.linalg.norm(co - q, axis=1).mean()), 4)
    else:
        all_tree = tree_of(co, ot_all)
        present = np.array([all_tree.find_nearest(Vector(x))[3] < .015 for x in q[t].mean(1)])
        hidden = np.bincount(tp, weights=present, minlength=npoly) * 2 < np.bincount(tp, minlength=npoly)
        target = bpy.data.objects[new_name]; me = target.data
        if new_name in HIDE_PIECES:
            if 'r43_hidden' in me.attributes: me.attributes.remove(me.attributes['r43_hidden'])
            me.attributes.new('r43_hidden', 'BOOLEAN', 'FACE').data.foreach_set('value', hidden)
            if not any(m.name == HIDE for m in target.modifiers): target.modifiers.new(HIDE, 'NODES').node_group = hidden_faces_group()
        same_mesh_gap[new_name] = f'{int(hidden.sum())} of {npoly} faces not in R43' + (', hidden' if new_name in HIDE_PIECES else ', kept')
        keep &= present
    new_trees.append(tree_of(q, t[keep]))
    bpy.data.objects.remove(ob)
# R43 depth of every point under every piece (+inf = out of reach): the fit keeps these.
S43 = np.full((n_all, len(PIECES)), np.inf)
for v in range(n_all):
    for k, ot in enumerate(old_trees):
        r = signed(ot, P[v])
        if r: S43[v, k] = r[0]
delta = np.zeros((N, 3)); near_w = np.zeros(N)
for i in range(N):
    best = None
    for k, ot in enumerate(old_trees):
        near, nrm, _, d = ot.find_nearest(Vector(P[i]))
        if near is not None and d < CARRY_REACH and (best is None or d < best[0]): best = (d, k, near, nrm)
    if best is None: continue
    d, k, near, nrm = best; s = nrm.dot(Vector(P[i]) - near)
    q2, n2, _, _ = new_trees[k].find_nearest(near)
    delta[i] = np.array((q2 - near) + (n2 - nrm) * s); near_w[i] = 1 - d / CARRY_REACH
# Smooth (the nearest piece changes from point to point), then extend to the free-hanging cloth
# by averaging over mantle neighbours with the near points held.
Kc = kernel(P[:N], CARRY_SIGMA); wsum = Kc @ near_w
D = np.where((wsum > 1e-6)[:, None], (Kc @ (delta * near_w[:, None])) / np.maximum(wsum, 1e-6)[:, None], 0); del Kc
held = near_w > .25
for _ in range(400):
    acc = np.zeros_like(D); np.add.at(acc, E1[:, 0], D[E1[:, 1]]); np.add.at(acc, E1[:, 1], D[E1[:, 0]])
    D = np.where(held[:, None], D, acc / deg1[:, None])
P[:N] += D; P[N:] += D
carried = dict(reach_m=CARRY_REACH, sigma_m=CARRY_SIGMA, near_points=int(held.sum()), max_m=round(float(np.linalg.norm(D, axis=1).max()), 4),
               mean_m=round(float(np.linalg.norm(D, axis=1).mean()), 4), same_mesh_mean_gap_m=same_mesh_gap)
print('## carried', carried, flush=True)

# 4. Fit: no deeper under any piece than in R43 (at most FIT_MARGIN where R43 was clear).
T = np.minimum(S43, FIT_MARGIN)
def need(v, p):
    best = np.zeros(3)
    for k, tr in enumerate(new_trees):
        r = signed(tr, p)
        if r and r[0] < T[v, k]:
            push = np.array(r[2]) * (T[v, k] - r[0])
            if push @ push > best @ best: best = push
    return best
def residual(disp):                                   # both layers; the larger push
    out = np.zeros((N, 3))
    for i in range(N):
        a, b = need(i, P[i] + disp[i]), need(i + N, P[i + N] + disp[i])
        out[i] = a if a @ a >= b @ b else b
    return out
# Wide spread first (whole regions move), then narrower so a local bulge (the rebuilt left
# sleeve's shoulder is fuller than R43's) is cleared without moving the whole mantle.
disp = np.zeros((N, 3)); fit_iterations = 0; worst = float(np.linalg.norm(residual(disp), axis=1).max())
for sigma, steps in FIT_STAGES:
    K = kernel(P[:N], sigma); K /= K.sum(1, keepdims=True)
    for _ in range(steps):
        r = residual(disp); worst = float(np.linalg.norm(r, axis=1).max()); fit_iterations += 1
        print(f'## fit {fit_iterations} (sigma {sigma}): worst {worst:.4f} m, points over 2 mm {int((np.linalg.norm(r, axis=1) > .002).sum())}, '
              f'displaced up to {np.linalg.norm(disp, axis=1).max():.3f} m', flush=True)
        if worst < FIT_TOL: break
        disp += FIT_GAIN * (K @ r)
    del K
    if worst < FIT_TOL: break
P[:N] += disp; P[N:] += disp
fit = dict(margin_m=FIT_MARGIN, stages=FIT_STAGES, gain=FIT_GAIN, iterations=fit_iterations, worst_residual_m=round(worst, 4),
           max_displacement_m=round(float(np.linalg.norm(disp, axis=1).max()), 4))
for v, c in zip(cape.data.vertices, P): v.co = inv @ Vector(c)
cape.data.update()

# Sewn anchors from the approved R20/R43 cape (same vertex order, both layers).
with bpy.data.libraries.load(R20) as (_s, _d): _d.objects = ['Lord_R43_Gravity_Cape']
_src = _d.objects[0]; _g = _src.vertex_groups['R43 neck seam and chest clasp anchors']
pins = sorted(v.index for v in _src.data.vertices if any(x.group == _g.index and x.weight > .99 for x in v.groups))
bpy.data.objects.remove(_src)
assert len(pins) >= 37 and max(pins) < N, (len(pins), max(pins), N)
dist = np.min(np.linalg.norm(P[:N, None, :] - P[pins][None, :, :], axis=2), axis=1)
anchor = np.clip(1 - dist / ANCHOR_FALLOFF, 0, 1)    # 1 at a sewn point, 0 beyond the falloff
a2 = np.r_[anchor, anchor]

# 5. Weights from the piece the mantle lies on, as posed.
gk.transfer_weights(cape, [bpy.data.objects[n] for n in ('Lord_R14_Lamellar_Torso', 'Male_Peasant_Body', 'Lord_Guard_R3_Bound_Sleeve_L', 'Lord_Guard_R3_Bound_Sleeve_R')])
def gidx(name): return (cape.vertex_groups.get(name) or cape.vertex_groups.new(name=name)).index
for name in ('upperarm_l', 'upperarm_r', 'clavicle_l', 'clavicle_r', 'spine_03', 'pelvis'): gidx(name)
legs = {g.index for g in cape.vertex_groups if g.name.startswith(('thigh_', 'calf_', 'foot_', 'ball_'))}
W = np.zeros((n_all, len(cape.vertex_groups)))
for v in cape.data.vertices:
    for g in v.groups:
        if g.group not in legs: W[v.index, g.group] = g.weight
W[W.sum(1) == 0, gidx('pelvis')] = 1
W /= W.sum(1, keepdims=True)
# Forearm and hand shares become upper-arm; the upper-arm share above ARM_CAP goes to the clavicle.
for side in 'lr':
    ua, cl = gidx(f'upperarm_{side}'), gidx(f'clavicle_{side}')
    for g in cape.vertex_groups:
        if g.name.endswith(f'_{side}') and g.name.startswith(('lowerarm_', 'hand_', 'thumb_', 'index_', 'middle_', 'ring_', 'pinky_')):
            W[:, ua] += W[:, g.index]; W[:, g.index] = 0
    excess = np.clip(W[:, ua] - ARM_CAP, 0, None); W[:, ua] -= excess; W[:, cl] += excess
chest = gidx('spine_03')
def pin(W):                                           # sewn points ride the chest bone
    W = W * (1 - a2)[:, None]; W[:, chest] += a2; return W
W = pin(W)
# Nearest-piece weights jump where the nearest piece changes (cuirass to sleeve); smooth them over
# the mantle's own edges (both layers linked), then 4 influences, normalised.
ea = np.r_[E[:, 0], np.arange(N)]; eb = np.r_[E[:, 1], np.arange(N, n_all)]
deg = np.maximum(np.bincount(ea, minlength=n_all) + np.bincount(eb, minlength=n_all), 1)
for _ in range(WEIGHT_SMOOTH):
    acc = np.zeros_like(W); np.add.at(acc, ea, W[eb]); np.add.at(acc, eb, W[ea])
    W = pin(.5 * W + .5 * acc / deg[:, None])
drop = np.argsort(-W, axis=1)[:, 4:]; np.put_along_axis(W, drop, 0, axis=1); W /= W.sum(1, keepdims=True)
for g in list(cape.vertex_groups):
    col = W[:, g.index]
    g.remove(list(range(n_all)))
    for vi in np.flatnonzero(col > 0): g.add([int(vi)], float(col[vi]), 'REPLACE')
for g in [g for g in cape.vertex_groups if g.index in legs or not W[:, g.index].any()]: cape.vertex_groups.remove(g)
# Clasp hardware rigid on the same chest bone as the sewn points.
for n in ('Lord_Cloak_Gold_Clasp', 'Lord_Cloak_Clasp_Emblem', 'Lord_R42_Cloak_Clasp_Armor_Pin'):
    ob = bpy.data.objects[n]
    for g in list(ob.vertex_groups): ob.vertex_groups.remove(g)
    ob.vertex_groups.new(name='spine_03').add(list(range(len(ob.data.vertices))), 1.0, 'REPLACE')

# 6. Invert the skinning: rest = (sum w_b D_b)^-1 @ posed, D_b = pose deformation in world space.
rw = rig.matrix_world
Dm = {g.index: np.array(rw @ rig.pose.bones[g.name].matrix @ rig.pose.bones[g.name].bone.matrix_local.inverted() @ rw.inverted())
      for g in cape.vertex_groups if g.name in rig.pose.bones}
for v in cape.data.vertices:
    Mv = sum((x.weight * Dm[x.group] for x in v.groups if x.group in Dm), np.zeros((4, 4)))
    s = sum(x.weight for x in v.groups if x.group in Dm)
    Mv = Mv / s if s > 0 else np.eye(4)
    v.co = inv @ Vector((np.linalg.inv(Mv) @ np.r_[P[v.index], 1])[:3])
cape.data.update()
gk.ensure_skinned(cape, rig)
bpy.context.view_layer.update()
bind_err = float(np.linalg.norm(gk.world_mesh(cape)[0] - P, axis=1).max())   # the rig must reproduce the fitted drape
assert bind_err < 1e-3, ('inverse skinning does not reproduce the bind drape', bind_err)

# 7. KEEP_OUTSIDE. Bind depth under each piece, capped at GN_MARGIN, stored per point.
# Each piece gets a face attribute mantle_outer: the faces the per-frame test collides with.
for name in KEEP:
    q, t, tp, npoly, keep = piece_mesh(name)
    outer = np.bincount(tp, weights=keep, minlength=npoly) * 2 >= np.bincount(tp, minlength=npoly)   # majority of its triangles
    me = bpy.data.objects[name].data
    if 'mantle_outer' in me.attributes: me.attributes.remove(me.attributes['mantle_outer'])
    me.attributes.new('mantle_outer', 'BOOLEAN', 'FACE').data.foreach_set('value', outer)
local = 1 / mw.to_scale()[0]                          # world metres -> mantle object units
def keep_outside_group(measure=False):
    # measure=True: instead of pushing, store each piece's signed distance (s_<piece>, mantle
    # units, 1000 = out of reach) so the bind gaps come from exactly the same nodes.
    ng = bpy.data.node_groups.new('Lord_Mantle_Keep_Outside' + ('_Measure' if measure else ''), 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    nd, ln = ng.nodes, ng.links
    def node(kind, **kw):
        x = nd.new(kind)
        for k, v in kw.items(): setattr(x, k, v)
        return x
    def sock(socks, name):                            # the enabled socket of that name
        return next(s for s in socks if s.name == name and s.enabled)
    def math(op, a, b):
        m = node('ShaderNodeMath', operation=op)
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): m.inputs[i].default_value = v
            else: ln.new(v, m.inputs[i])
        return m.outputs[0]
    def vmath(op, a, b=None, scale=None):
        m = node('ShaderNodeVectorMath', operation=op)
        ln.new(a, m.inputs[0])
        if b is not None: ln.new(b, m.inputs[1])
        if scale is not None: ln.new(scale, m.inputs[3])
        return m.outputs['Value' if op in ('DOT_PRODUCT', 'LENGTH') else 'Vector']
    def larger(a, b):                                 # the longer of two vectors
        sw = node('GeometryNodeSwitch', input_type='VECTOR')
        ln.new(math('GREATER_THAN', vmath('LENGTH', b), vmath('LENGTH', a)), sock(sw.inputs, 'Switch'))
        ln.new(a, sock(sw.inputs, 'False')); ln.new(b, sock(sw.inputs, 'True'))
        return sock(sw.outputs, 'Output')
    gin, gout = node('NodeGroupInput'), node('NodeGroupOutput')
    pos = node('GeometryNodeInputPosition').outputs[0]
    best = None; geo = gin.outputs[0]
    for name in KEEP:
        oi = node('GeometryNodeObjectInfo', transform_space='RELATIVE'); oi.inputs['Object'].default_value = bpy.data.objects[name]
        flag = node('GeometryNodeInputNamedAttribute', data_type='BOOLEAN'); flag.inputs['Name'].default_value = 'mantle_outer'
        notf = node('FunctionNodeBooleanMath', operation='NOT'); ln.new(sock(flag.outputs, 'Attribute'), notf.inputs[0])
        cut = node('GeometryNodeDeleteGeometry', domain='FACE', mode='ALL')
        ln.new(oi.outputs['Geometry'], cut.inputs['Geometry']); ln.new(notf.outputs[0], cut.inputs['Selection'])
        near = node('GeometryNodeSampleNearestSurface', data_type='FLOAT_VECTOR')
        nrm = node('GeometryNodeSampleNearestSurface', data_type='FLOAT_VECTOR')
        face_n = node('GeometryNodeFieldOnDomain', domain='FACE', data_type='FLOAT_VECTOR')   # face normals, as the bind gaps used
        ln.new(node('GeometryNodeInputNormal').outputs[0], sock(face_n.inputs, 'Value'))
        for s, val in ((near, node('GeometryNodeInputPosition').outputs[0]), (nrm, sock(face_n.outputs, 'Value'))):
            ln.new(cut.outputs['Geometry'], s.inputs['Mesh']); ln.new(val, sock(s.inputs, 'Value')); ln.new(pos, s.inputs['Sample Position'])
        n = vmath('NORMALIZE', sock(nrm.outputs, 'Value'))
        d = vmath('SUBTRACT', pos, sock(near.outputs, 'Value'))
        reach = math("LESS_THAN", vmath("LENGTH", d), GN_REACH * local)
        if measure:
            st = node('GeometryNodeStoreNamedAttribute', data_type='FLOAT', domain='POINT'); st.inputs['Name'].default_value = 's_' + name
            ln.new(geo, st.inputs['Geometry']); geo = st.outputs['Geometry']
            ln.new(math('ADD', math('MULTIPLY', vmath('DOT_PRODUCT', n, d), reach), math('MULTIPLY', math('SUBTRACT', 1, reach), 1000)), sock(st.inputs, 'Value'))
            continue
        gap = node('GeometryNodeInputNamedAttribute', data_type='FLOAT'); gap.inputs['Name'].default_value = 'keep_gap_' + name
        amount = math('MAXIMUM', math('SUBTRACT', math('MULTIPLY', sock(gap.outputs, 'Attribute'), local), vmath('DOT_PRODUCT', n, d)), 0)
        push = vmath('SCALE', n, scale=math('MULTIPLY', amount, reach))
        best = push if best is None else larger(best, push)
    if measure:
        ln.new(geo, gout.inputs[0]); return ng
    partner_index = math('MODULO', math('ADD', node('GeometryNodeInputIndex').outputs[0], N), 2 * N)
    def paired(v):                                    # both cloth layers take the larger push
        si = node('GeometryNodeSampleIndex', data_type='FLOAT_VECTOR', domain='POINT')
        ln.new(gin.outputs[0], si.inputs['Geometry']); ln.new(v, sock(si.inputs, 'Value')); ln.new(partner_index, si.inputs['Index'])
        return larger(v, sock(si.outputs, 'Value'))
    raw = paired(best); smooth = raw
    for _ in range(GN_BLUR[1]):                       # spread the push, never shrink a needed one
        blur = node('GeometryNodeBlurAttribute', data_type='FLOAT_VECTOR'); blur.inputs['Iterations'].default_value = GN_BLUR[0]
        ln.new(smooth, sock(blur.inputs, 'Value')); smooth = larger(raw, sock(blur.outputs, 'Value'))
    sp = node('GeometryNodeSetPosition')
    ln.new(gin.outputs[0], sp.inputs['Geometry']); ln.new(paired(smooth), sp.inputs['Offset']); ln.new(sp.outputs[0], gout.inputs[0])
    return ng
for gname in ('Lord_Mantle_Keep_Outside', 'Lord_Mantle_Keep_Outside_Measure'):
    if bpy.data.node_groups.get(gname): bpy.data.node_groups.remove(bpy.data.node_groups[gname])
# Bind gaps, measured in the bind pose by the same nodes that apply the correction.
measure = cape.modifiers.new('measure bind gaps', 'NODES'); measure.node_group = keep_outside_group(measure=True)
bpy.context.view_layer.update()
ev = cape.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh()
for name in KEEP:
    s = np.zeros(n_all); me.attributes['s_' + name].data.foreach_get('value', s)
    gap = np.where(s > 999, GN_MARGIN, np.minimum(s / local, GN_MARGIN)) - GN_TOL
    cape.data.attributes.new('keep_gap_' + name, 'FLOAT', 'POINT').data.foreach_set('value', gap.astype(np.float32))
ev.to_mesh_clear(); bpy.data.node_groups.remove(measure.node_group); cape.modifiers.remove(measure)
keep = keep_outside_group()
for i in range(2):
    cape.modifiers.new(f'KEEP_OUTSIDE pass {i + 1}', 'NODES').node_group = keep
bpy.context.view_layer.update()
gn_bind_move = float(np.linalg.norm(gk.world_mesh(cape)[0] - P, axis=1).max())   # should be ~0 in the bind pose

for pb in rig.pose.bones: pb.matrix_basis = Matrix.Identity(4)
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
report = dict(pose=str(POSE), r43=R43.name, drape_source="R43 scene", r20_copy_offset_m=r20_copy_offset_m, sewn_anchors=len(pins), anchor_falloff_m=ANCHOR_FALLOFF, carried=carried, fit=fit,
              weights=dict(sources=['Lord_R14_Lamellar_Torso', 'Male_Peasant_Body', 'Lord_Guard_R3_Bound_Sleeve_L', 'Lord_Guard_R3_Bound_Sleeve_R'],
                           arm_cap=ARM_CAP, smooth_iterations=WEIGHT_SMOOTH, max_influences=4),
              bind_error_m=bind_err, keep_outside=dict(surfaces=KEEP, passes=2, margin_m=GN_MARGIN, reach_m=GN_REACH, blur=GN_BLUR,
                                                         bind_pose_move_m=round(gn_bind_move, 5)))
OUT.with_suffix('.json').write_text(json.dumps(report, indent=1)); print('## rigged cape', report, flush=True)
