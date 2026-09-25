"""Build the uniform-scale spearman candidate from the approved spearman (opened read-only).

  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/hoplite/shared_spearman/shared_spearman.blend --python <this folder>/build_candidate.py \
      [-- --variant literal]

1. Record the approved standing pose and every action frame (world space, sheared) first.
2. Freeze each skinned mesh's standing shape (its Armature modifier output) as its base shape.
3. Make the standing pose the rest pose and bake the (1, 1, 0.9) parent scale into the edit
   bones and vertices; every object in the rig hierarchy gets scale (1, 1, 1).
4. Put the spear, shield and helmet back at their approved standing placement, rigid and at their
   authored (true) size; bake the rivets' own non-uniform scale into their meshes.
5. Re-express Sol's two socket manifests for the new rig (same standing world frames).
6. World-match every action onto the new rig and bake plain keys (anim_cookbook.write_keys).
7. Save the blend and build_report.json. The approved file is never saved.

Variants (both measured; see README.md):
  contact (default, saved as Byzantine_Spearman_UniformScale_CANDIDATE.blend): the world matching
      below, with hand_r driven by the old spear frame and a leg pass that keeps the feet on
      their old contacts.
  literal (out/Byzantine_Spearman_UniformScale_LITERAL.blend): the world matching only.
"""

import copy
import hashlib
import json
import math
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import us_lib as us  # noqa: E402
from us_lib import ac, gk, log  # noqa: E402

T0 = time.time()
VARIANT = us.script_variant()
FINGER_ROOTS = ("hand_l", "hand_r")
LEGS = (("thigh_l", "calf_l", "foot_l"), ("thigh_r", "calf_r", "foot_r"))
LEG_PASS_THRESHOLD_M = 0.001  # the leg pass runs in an action only if the literal ankle error exceeds this
MAX_EXTENSION = 0.999         # IK never straightens a leg past 99.9 % of its reach (about 4.8 deg of knee bend)
REACH_FADE = (0.99, 1.01)     # IK weight 1 below 99 % of the new leg's reach, 0 beyond 101 % (target / reach)
FADE_WINDOW = 2               # ... spread over +-2 frames (circular for loops) so the knee never jumps
SOLE_FULL_M, SOLE_FADE_M = 0.010, 0.030  # sole lift applies fully up to 10 mm above ground, none past 30 mm


def weights_digest(obj):
    h = hashlib.sha256()
    names = {g.index: g.name for g in obj.vertex_groups}
    for v in obj.data.vertices:
        for g in v.groups:
            h.update(f"{v.index}:{names[g.group]}:{g.weight!r};".encode())
    return h.hexdigest()


def armature_only_coords(obj):
    """Object-space vertices of `obj` evaluated with only its Armature modifier enabled."""
    saved = [(m, m.show_viewport) for m in obj.modifiers]
    try:
        for m in obj.modifiers:
            if m.type != "ARMATURE":
                m.show_viewport = False
        bpy.context.view_layer.update()
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = evaluated.to_mesh()
        try:
            co = np.empty(len(mesh.vertices) * 3)
            mesh.vertices.foreach_get("co", co)
        finally:
            evaluated.to_mesh_clear()
    finally:
        for m, show in saved:
            m.show_viewport = show
        bpy.context.view_layer.update()
    co = co.reshape(-1, 3)
    assert len(co) == len(obj.data.vertices), obj.name
    return co


def transform_points(m, co):
    a = us.mat_np(m)
    return co @ a[:3, :3].T + a[:3, 3]


def descendants(children, name):
    out, stack = [], list(children[name])
    while stack:
        n = stack.pop()
        out.append(n)
        stack.extend(children[n])
    return out


# --------------------------------------------------------------------------- migration maths


def two_bone(root, target, pole, l1, l2, max_extension=MAX_EXTENSION):
    """Knee and ankle for a two-bone chain from `root` towards `target`, bending towards `pole`."""
    v = target - root
    d = max(v.length, 1e-9)
    u = v / d
    reach = min(d, max_extension * (l1 + l2))
    a = (l1 * l1 - l2 * l2 + reach * reach) / (2.0 * reach)
    h = math.sqrt(max(0.0, l1 * l1 - a * a))
    w = pole - root
    w -= u * w.dot(u)
    if w.length < 1e-9:
        return None
    return root + u * a + w.normalized() * h, root + u * reach


def ankle_target(old, leg, children, rest_rel):
    """Ankle position that puts the ball joint (the toe pivot) on its old position, with the foot
    along its old direction. The rigid foot is 0.156 m at every pitch; the old sheared foot measured
    0.143 m pointing down and 0.159 m level, so pinning the ankle instead lowers the toes."""
    foot = leg[2]
    ball = children[foot][0]
    direction = (old[ball][0] - old[foot][0]).normalized()
    return old[ball][0] - direction * rest_rel[ball].translation.length


class Rig:
    """Bone tables of the NEW rig, used by the solver."""

    def __init__(self, names, parent, children, rest, rest_len):
        self.names, self.parent, self.children, self.rest, self.rest_len = names, parent, children, rest, rest_len
        self.rest_rel = {n: (rest[parent[n]].inverted() @ rest[n]) if parent[n] else rest[n].copy() for n in names}

    def foot_bones(self, leg):
        return [leg[2]] + descendants(self.children, leg[2])


def is_loop(olds):
    """True when the last frame repeats the first (a loop): smoothing then wraps around."""
    return len(olds) > 2 and max((olds[0][n][0] - olds[-1][n][0]).length for n in olds[0]) < 1e-6


def ik_weights(R, olds, literal_poses, leg_ik):
    """Per frame and leg: 1 = leg IK onto ankle_target(), 0 = the literal leg. The IK fades out where
    the target leaves the new leg's reach (the old sheared leg was longer there), and the fade is
    spread over neighbouring frames (never raised above the per-frame value) so knees move smoothly."""
    raw = []
    for o, G in zip(olds, literal_poses):
        row = {}
        for leg in leg_ik:
            thigh, calf, foot = leg
            reach = R.rest_rel[calf].translation.length + R.rest_rel[foot].translation.length
            ratio = (ankle_target(o, leg, R.children, R.rest_rel) - G[thigh].translation).length / reach
            t = min(1.0, max(0.0, (REACH_FADE[1] - ratio) / (REACH_FADE[1] - REACH_FADE[0])))
            row[leg] = t * t * (3.0 - 2.0 * t)
        raw.append(row)
    loop = is_loop(olds)
    period = len(raw) - 1 if loop else len(raw)
    out = []
    for i, row in enumerate(raw):
        if loop:
            near = [raw[(j % period)] for j in range(i - FADE_WINDOW, i + FADE_WINDOW + 1)]
        else:
            near = [raw[j] for j in range(i - FADE_WINDOW, i + FADE_WINDOW + 1) if 0 <= j < len(raw)]
        out.append({leg: min(w, sum(r[leg] for r in near) / len(near)) for leg, w in row.items()})
    return out


def solve_pose(R, old, rigid=(), fixed_rot=None, leg_ik=(), lift=None, weights=None):
    """New-rig armature-space matrices that world-match one OLD frame, parent first.

    old[n] = (head, tail, x axis) of the OLD bone mapped into NEW armature space (sheared image).
    root and pelvis heads take the old heads; every other head follows the new chain. A bone aims
    at its single child's old joint (a leaf at its old tail), twisted to the old X axis; a bone with
    several children takes the least-squares rotation onto the old child joints. `rigid` bones keep
    their rest relation to the parent; `fixed_rot` gives explicit world rotations.
    Leg pass: legs in `leg_ik` reach ankle_target() by two-bone IK in the old knee plane;
    lift[leg] raises that leg's foot targets (foot, ball, toe) by a vertical distance. weights[leg]
    (ik_weights) blends the IK knee and ankle with the literal ones: where the old sheared leg was
    longer than the new leg can reach (the trailing leg at toe-off) the knee is not forced straight.
    """
    fixed_rot = fixed_rot or {}
    if lift:
        old = dict(old)
        for leg, dz in lift.items():
            for b in R.foot_bones(leg):
                h, t, x = old[b]
                old[b] = (h + Vector((0, 0, dz)), t + Vector((0, 0, dz)), x)
    target_of = {}
    G = {}
    for n in R.names:
        p = R.parent[n]
        chain = G[p] @ R.rest_rel[n] if p else R.rest[n]
        head = old[n][0] if (p is None or n == "pelvis") else chain.translation
        kids = R.children[n]
        for leg in leg_ik:
            thigh, calf, foot = leg
            if n == thigh:
                l1, l2 = R.rest_rel[calf].translation.length, R.rest_rel[foot].translation.length
                target = ankle_target(old, leg, R.children, R.rest_rel)
                solved = two_bone(head, target, old[calf][0], l1, l2)
                if solved is not None:
                    w = 1.0 if weights is None else weights[leg]
                    knee = head + (old[calf][0] - head).normalized() * l1        # the literal chain
                    ankle = knee + (old[foot][0] - knee).normalized() * l2
                    target_of[thigh] = knee.lerp(solved[0], w)
                    target_of[calf] = ankle.lerp(solved[1], w)
        if n in fixed_rot:
            rot = fixed_rot[n]
        elif n in rigid:
            rot = chain.to_3x3()
        elif p is None:
            rot = us.aim_rotation(Vector((0.0, R.rest_len[n], 0.0)), Vector((1, 0, 0)),
                                  old[n][1] - old[n][0], old[n][2])
        elif len(kids) >= 2:
            rot = us.kabsch([R.rest_rel[k].translation for k in kids], [old[k][0] - head for k in kids])
        else:
            a_local, target = Vector((0.0, R.rest_len[n], 0.0)), old[n][1]
            if kids and R.rest_rel[kids[0]].translation.length > 1e-4:
                a_local, target = R.rest_rel[kids[0]].translation, target_of.get(n, old[kids[0]][0])
            rot = us.aim_rotation(a_local, Vector((1, 0, 0)), target - head, old[n][2])
        G[n] = Matrix.Translation(head) @ rot.to_4x4()
    return G


def basis_of(R, G, n):
    p = R.parent[n]
    return ((G[p] @ R.rest_rel[n]) if p else R.rest[n]).inverted() @ G[n]


def set_pose(rig, R, G):
    for n in R.names:
        rig.pose.bones[n].matrix_basis = basis_of(R, G, n)
    bpy.context.view_layer.update()


def reset_pose(rig):
    for pb in rig.pose.bones:
        pb.location, pb.rotation_quaternion, pb.scale = (0, 0, 0), (1, 0, 0, 0), (1, 1, 1)
    bpy.context.view_layer.update()


def sole_pass(rig, R, solve, frames, feet, sides, leg_ik):
    """Lift a foot rigidly wherever its lowest sole point is below the approved sole at that frame.

    The rigid toes are longer than the old sheared toes when they point down, so after the joint
    pass the soles sit a few mm lower at toe-off. The lift is full where the old sole is within
    10 mm of the ground and fades out by 30 mm (no change in the swing). Returns poses and lifts.
    """
    lifts = [{} for _ in frames]
    poses = [solve(i, lifts[i]) for i in range(len(frames))]
    for _iteration in range(4):
        changed = False
        for i, fr in enumerate(frames):
            set_pose(rig, R, poses[i])
            new_low = us.lowest(feet, *sides)
            for leg, side in zip(LEGS, (0, 1)):
                if leg not in leg_ik:
                    continue
                old_low = fr["feet_low"][side]
                weight = min(1.0, max(0.0, (us.GROUND_Z + SOLE_FADE_M - old_low) / (SOLE_FADE_M - SOLE_FULL_M)))
                need = weight * (old_low - new_low[side])
                if need > 2e-5:
                    lifts[i][leg] = lifts[i].get(leg, 0.0) + need
                    changed = True
        if not changed:
            break
        poses = [solve(i, lifts[i]) for i in range(len(frames))]
    reset_pose(rig)
    return poses, lifts


def bind_data(obj, names, P_s, old_rest, S3):
    """Per-influence skinning data of the approved bind (T-pose base, linear blend) for rebind_effect.

    For influence k of vertex v on bone i: e_k = S M_i(standing) v - v_standing, where M_i is the
    bone's approved standing deform matrix. Must run before the base shapes are frozen."""
    idx = {n: i for i, n in enumerate(names)}
    group_bone = {g.index: idx[g.name] for g in obj.vertex_groups if g.name in idx}
    deform = {n: P_s[n] @ old_rest[n].inverted() for n in names}
    vi, bi, w, pos = [], [], [], []
    for v in obj.data.vertices:
        infl = [(group_bone[g.group], g.weight) for g in v.groups if g.group in group_bone and g.weight > 0.0]
        total = sum(x[1] for x in infl)
        if total <= 1e-4:
            continue
        for b, weight in infl:
            vi.append(v.index)
            bi.append(b)
            w.append(weight / total)
            pos.append(tuple(S3 @ (deform[names[b]] @ v.co)))
    vi, bi, w, pos = np.array(vi), np.array(bi), np.array(w), np.array(pos)
    standing = np.zeros((len(obj.data.vertices), 3))
    np.add.at(standing, vi, w[:, None] * pos)
    return vi, bi, w, pos - standing[vi]


def rebind_effect(data, poses, names, rest):
    """Max and 99th percentile (mm) of the skin difference caused only by binding at the standing
    pose instead of the approved T-pose, under the candidate's own bone motion (linear blend)."""
    vi, bi, w, e = data
    worst, p99, where = 0.0, 0.0, None
    inv_rest = {n: rest[n].inverted() for n in names}
    for f, G in enumerate(poses):
        rot = np.array([us.mat_np((G[n] @ inv_rest[n]).to_3x3()) for n in names])
        diff = np.zeros((int(vi.max()) + 1, 3))
        np.add.at(diff, vi, w[:, None] * np.einsum("kij,kj->ki", rot[bi], e))
        d = np.linalg.norm(diff, axis=1) * 1000
        if d.max() > worst:
            v = int(d.argmax())
            mine = vi == v
            where = {"frame": f, "vertex": v,
                     "weights": {names[b]: round(float(x), 3) for b, x in zip(bi[mine], w[mine])}}
        worst, p99 = max(worst, float(d.max())), max(p99, float(np.percentile(d, 99)))
    return {"max_mm": worst, "p99_mm": p99, "worst": where}


def pose_stats(R, frames, poses, W_new, to_new_arm, rest, A_new_spear, spear_socket, lows=None):
    jd, pos, spear_axis, spear_grip = [], {b: [] for b in us.HANDS_FEET}, [], []
    for fr, G in zip(frames, poses):
        Fw = fr["F"]
        for n in R.names:
            if R.parent[n] is None:
                continue
            for k in R.children[n]:
                jd.append(us.angle_deg(Fw[k].translation - Fw[n].translation,
                                       (W_new @ G[k]).translation - (W_new @ G[n]).translation))
        for b in us.HANDS_FEET:
            pos[b].append(((W_new @ G[b]).translation - Fw[b].translation).length)
        spear_old = fr["props"][us.SPEAR]
        spear_new = W_new @ G["hand_r"] @ (rest["hand_r"].inverted() @ (to_new_arm @ A_new_spear))
        spear_axis.append(us.angle_deg(spear_old.to_3x3() @ Vector((0, 0, 1)), spear_new.to_3x3() @ Vector((0, 0, 1))))
        spear_grip.append(((spear_new @ spear_socket.translation) - (spear_old @ spear_socket.translation)).length)
    out = {"joint_dir_deg_max": max(jd), "joint_dir_deg_mean": sum(jd) / len(jd),
           "pos_mm_max": {b: max(v) * 1000 for b, v in pos.items()},
           "spear_axis_deg_max": max(spear_axis), "spear_grip_mm_max": max(spear_grip) * 1000}
    if lows is not None:
        diff = np.array(lows) - np.array([fr["feet_low"] for fr in frames])
        out["sole_new_minus_old_mm"] = [float(diff.min() * 1000), float(diff.max() * 1000)]
        out["sole_below_ground_mm_keyed"] = float((us.GROUND_Z - np.array(lows).min()) * 1000)
    return out


def main():
    assert Path(bpy.data.filepath).resolve() == us.APPROVED.resolve(), bpy.data.filepath
    approved_sha = us.sha256(us.APPROVED)
    scene = bpy.context.scene
    O = bpy.data.objects
    rig, names, parent, children = us.rig_and_bones()
    height = O[us.HEIGHT]
    report = {"blender": bpy.app.version_string, "source": us.rel(us.APPROVED), "source_sha256": approved_sha,
              "variant": VARIANT}
    assert rig.parent is height
    assert rig.animation_data is None or rig.animation_data.action is None
    assert all(pb.rotation_mode == "QUATERNION" for pb in rig.pose.bones)
    assert all(abs(s - 1.0) < 1e-6 for pb in rig.pose.bones for s in pb.scale), "standing pose has bone scale"
    assert rig.matrix_parent_inverse == Matrix.Identity(4) and rig.matrix_basis == Matrix.Identity(4)
    assert height.parent is None and height.rotation_euler.to_matrix() == Matrix.Identity(3)
    _v2_action, v2_check = us.append_v2_action(rig)
    report["v2_walk"] = {"source": us.rel(us.V2_BLEND), "action": us.V2_ACTION, "rest_check": v2_check}

    # ------------------------------------------------------------------ 1. record OLD
    W_old = rig.matrix_world.copy()
    S3 = W_old.to_3x3()
    assert abs(S3[0][0] - 1) < 1e-7 and abs(S3[1][1] - 1) < 1e-7 and abs(S3[2][2] - 0.9) < 1e-6
    assert max(abs(S3[i][j]) for i in range(3) for j in range(3) if i != j) < 1e-9
    W_new = Matrix.Translation(W_old.translation)
    to_new_arm = W_new.inverted()
    standing = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
    P_s = {pb.name: pb.matrix.copy() for pb in rig.pose.bones}
    F_s = {n: W_old @ P_s[n] for n in names}
    old_len = {b.name: b.length for b in rig.data.bones}
    skinned = us.skinned_meshes(rig)
    for obj in skinned:
        assert obj.matrix_parent_inverse == Matrix.Identity(4) and obj.matrix_basis == Matrix.Identity(4), obj.name
        assert obj.parent_type == "OBJECT" and obj.data.shape_keys is None and obj.data.users == 1, obj.name
    arm_co = {o.name: armature_only_coords(o) for o in skinned}
    old_arm_world = {n: transform_points(W_old, co) for n, co in arm_co.items()}
    old_full_world = {o.name: us.world_coords(o) for o in skinned}
    digests = {o.name: weights_digest(o) for o in skinned}
    custom_normals = {o.name: o.data.has_custom_normals for o in skinned}
    old_rest = {b.name: b.matrix_local.copy() for b in rig.data.bones}
    bind = {o.name: bind_data(o, names, P_s, old_rest, S3) for o in skinned}
    preserve_volume = {o.name: any(m.type == "ARMATURE" and m.use_deform_preserve_volume for m in o.modifiers)
                       for o in skinned}
    props = {n: O[n] for n in us.PROPS}
    parts = [O[n] for n in us.SHIELD_PARTS]
    A_old = {o.name: o.matrix_world.copy() for o in list(props.values()) + parts}
    old_prop_world = {o.name: us.world_coords(o) for o in list(props.values()) + parts}
    frames_manifest = gk.load_frames([us.SOL_FRAMES, us.GEAR_FRAMES], us.sockets)
    socket_local = {n: gk.local_matrix(frames_manifest["prop_sockets"][s]) for n, (_b, s) in us.PROPS.items()}
    feet = O["Male_Peasant_Feet"]
    sides = us.feet_sides(feet)
    assert F_s["foot_l"].translation.x > 0 > F_s["foot_r"].translation.x, "left boot is expected on +X"

    fingers = set()
    for hand in FINGER_ROOTS:
        fingers.update(descendants(children, hand))
    actions = [a for a in sorted(bpy.data.actions, key=lambda a: a.name)
               if a.slots and a.slots[0].identifier == "OB" + rig.name]
    recorded = {}
    for action in actions:
        us.play(rig, action)
        frames = []
        for f in range(us.action_last(action) + 1):
            scene.frame_set(f)
            frames.append({"F": us.bone_world(rig),
                           "basis": {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones},
                           "props": {n: o.matrix_world.copy() for n, o in props.items()},
                           "feet_low": us.lowest(feet, *sides)})
        recorded[action.name] = frames
        us.restore_standing(rig, standing)
    log("recorded", {k: len(v) for k, v in recorded.items()}, f"{time.time() - T0:.0f} s")

    # ------------------------------------------------------------------ 2+3. new rest, frozen shapes
    targets = {}
    for n in names:
        pb = rig.pose.bones[n]
        head, tail = S3 @ pb.head, S3 @ pb.tail
        y = (tail - head).normalized()
        x = S3 @ P_s[n].to_3x3().col[0]
        x = (x - y * x.dot(y)).normalized()
        targets[n] = (head, tail, x, y, x.cross(y))
    mirror = rig.data.use_mirror_x
    rig.data.use_mirror_x = False
    view_layer = bpy.context.view_layer
    view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    try:
        for n, (head, tail, _x, _y, z) in targets.items():
            eb = rig.data.edit_bones[n]
            eb.head, eb.tail = head, tail
            eb.align_roll(z)
    finally:
        bpy.ops.object.mode_set(mode="OBJECT")
        rig.data.use_mirror_x = mirror
    reset_pose(rig)
    height.scale = (1.0, 1.0, 1.0)
    view_layer.update()
    assert gk.matrix_error(rig.matrix_world, W_new) < 1e-9
    rest = {b.name: b.matrix_local.copy() for b in rig.data.bones}
    rest_len = {b.name: b.length for b in rig.data.bones}
    R = Rig(names, parent, children, rest, rest_len)
    rest_err = 0.0
    for n, (head, _tail, x, y, z) in targets.items():
        want = Matrix((x, y, z)).transposed().to_4x4()
        want.translation = head
        rest_err = max(rest_err, gk.matrix_error(rest[n], want))
    head_err = max(((W_new @ rest[n].translation) - F_s[n].translation).length for n in names)
    tail_err = max(((W_new @ (rest[n] @ Vector((0, rest_len[n], 0)))) - (F_s[n] @ Vector((0, old_len[n], 0))))
                   .length for n in names)
    report["rest_rebuild"] = {"max_matrix_error": rest_err, "max_head_error_m": head_err, "max_tail_error_m": tail_err,
                              "bone_length_ratio_new_over_old": [min(rest_len[n] / old_len[n] for n in names),
                                                                 max(rest_len[n] / old_len[n] for n in names)]}
    log("rest rebuilt", report["rest_rebuild"])
    assert rest_err < 1e-5 and head_err < 1e-5 and tail_err < 1e-5
    # The brief's alternative bakes 0.9 into the ORIGINAL T-pose rest: bone lengths would then be the
    # T-pose world lengths. Measured here without building it, against the standing lengths used now.
    tpose_len = {n: (S3 @ old_rest[n].to_3x3().col[1]).length * old_len[n] for n in names}
    alt = {"bone_length_mm": {}}
    for side in ("l", "r"):
        shift = Vector()
        for n in (f"upperarm_{side}", f"lowerarm_{side}"):
            alt["bone_length_mm"][n] = {"standing_rest": round(rest_len[n] * 1000, 1),
                                        "tpose_rest": round(tpose_len[n] * 1000, 1),
                                        "change_pct": round((tpose_len[n] / rest_len[n] - 1) * 100, 1)}
            shift += rest[n].to_3x3().col[1] * (tpose_len[n] - rest_len[n])
        alt[f"standing_wrist_shift_{side}_mm"] = round(shift.length * 1000, 1)
    alt["largest_change_pct_any_bone"] = round(max(abs(tpose_len[n] / rest_len[n] - 1) for n in names) * 100, 1)
    report["alternative_tpose_rest_estimate"] = alt
    log("alternative (T-pose rest) estimate", alt)

    s_np = us.mat_np(S3)
    standing_report = {}
    for obj in skinned:
        co = arm_co[obj.name] @ s_np.T
        obj.data.vertices.foreach_set("co", co.ravel())
        obj.data.update()
    view_layer.update()
    for obj in skinned:
        arm_now = transform_points(W_new, armature_only_coords(obj))
        full_now = us.world_coords(obj)
        standing_report[obj.name] = {
            "vertices": len(obj.data.vertices),
            "armature_output_max_error_m": float(np.abs(arm_now - old_arm_world[obj.name]).max()),
            "evaluated_max_error_m": float(np.linalg.norm(full_now - old_full_world[obj.name], axis=1).max()),
            "weights_unchanged": weights_digest(obj) == digests[obj.name],
            "custom_normals": custom_normals[obj.name],
            "modifiers": [m.type for m in obj.modifiers]}
        assert standing_report[obj.name]["weights_unchanged"], obj.name
        assert standing_report[obj.name]["armature_output_max_error_m"] < 2e-6, (obj.name, standing_report[obj.name])

    # ------------------------------------------------------------------ 4. props at true size
    A_new = {}
    for name, obj in props.items():
        ps = socket_local[name]
        A_new[name] = gk.orthonormal(A_old[name] @ ps, "Z", "Y") @ ps.inverted()
        obj.matrix_world = A_new[name]
        view_layer.update()
        obj.scale = (1.0, 1.0, 1.0)
        view_layer.update()
        assert gk.matrix_error(obj.matrix_world, A_new[name]) < 1e-6, name
    for part in parts:
        if any(abs(s - 1.0) > 1e-9 for s in part.scale):
            part.data.transform(Matrix.Diagonal((*part.scale, 1.0)))
            part.data.update()
            part.scale = (1.0, 1.0, 1.0)
    view_layer.update()
    prop_report = {}
    for obj in list(props.values()) + parts:
        new_co = us.world_coords(obj)
        prop_report[obj.name] = {
            "old_world_singular_values": [float(x) for x in us.singular_values(A_old[obj.name])],
            "max_vertex_shift_m": float(np.linalg.norm(new_co - old_prop_world[obj.name], axis=1).max()),
            "new_scale": list(obj.scale), "new_parent_bone": obj.parent_bone}
    for name in props:
        grip_old = A_old[name] @ socket_local[name].translation
        grip_new = A_new[name] @ socket_local[name].translation
        prop_report[name]["socket_origin_shift_m"] = (grip_new - grip_old).length
    report["standing_meshes"] = standing_report
    report["standing_props"] = prop_report
    log("standing skinned max error (m)", max(v["armature_output_max_error_m"] for v in standing_report.values()),
        "evaluated", max(v["evaluated_max_error_m"] for v in standing_report.values()))
    log("props", {k: round(v["max_vertex_shift_m"] * 1000, 4) for k, v in prop_report.items()}, "mm")

    # ------------------------------------------------------------------ 5. socket manifests
    new_world = us.bone_world(rig)
    anatomy = us.load_json(us.ANATOMY)
    report["manifests"] = {}
    for src, dst in ((us.SOL_FRAMES, us.NEW_SOL_FRAMES), (us.GEAR_FRAMES, us.NEW_GEAR_FRAMES)):
        data = us.load_json(src)
        out = copy.deepcopy(data)
        rep = {}
        for name, entry in data["body_sockets"].items():
            bone = anatomy["roles"][entry["bone_role"]]["bone"]
            old_frame = F_s[bone] @ gk.local_matrix(entry)
            target = gk.orthonormal(old_frame, "Z", "Y")
            local = new_world[bone].inverted() @ target
            out["body_sockets"][name].update(gk.frame_entry(local))
            check = new_world[bone] @ gk.local_matrix(out["body_sockets"][name])
            o3, t3 = old_frame.to_3x3(), target.to_3x3()
            rep[name] = {"bone": bone,
                         "old_frame_axis_lengths": [o3.col[i].length for i in range(3)],
                         "old_frame_shear_deg": [abs(90 - math.degrees(o3.col[i].angle(o3.col[j])))
                                                 for i, j in ((0, 1), (1, 2), (0, 2))],
                         "old_vs_new_axis_deg": [us.angle_deg(o3.col[i], t3.col[i]) for i in range(3)],
                         "new_world_error": gk.matrix_error(check, target)}
            assert rep[name]["new_world_error"] < 1e-6, (name, rep[name])
        for name, entry in data.get("body_landmarks", {}).items():
            bone = anatomy["roles"][entry["bone_role"]]["bone"]
            p = F_s[bone] @ Vector(entry["point_bone_local_m"])
            out["body_landmarks"][name]["point_bone_local_m"] = [round(x, 9) for x in new_world[bone].inverted() @ p]
        for name, entry in data.get("keepout", {}).items():
            if "hand_local_y_below_m" in entry:
                bone = anatomy["roles"][entry["bone_role"]]["bone"]
                y_old = entry["hand_local_y_below_m"]
                p = F_s[bone] @ Vector((0.0, y_old, 0.0))
                y_new = (new_world[bone].inverted() @ p).y
                normal_old = (F_s[bone].to_3x3().inverted().transposed() @ Vector((0, 1, 0))).normalized()
                out["keepout"][name]["hand_local_y_below_m"] = round(y_new, 6)
                rep[f"keepout:{name}"] = {"old_m": y_old, "new_m": y_new,
                                          "plane_tilt_deg": us.angle_deg(normal_old, new_world[bone].to_3x3().col[1])}
        out["status"] = data.get("status", "") + "; re-expressed for the uniform-scale candidate rig"
        out["migration"] = {
            "from": us.rel(src), "from_sha256": us.sha256(src),
            "rig": "uniform-scale candidate (standing pose = rest, height 0.9 baked, all scales 1)",
            "candidate_blend": us.rel(us.CANDIDATE),
            "method": "Each body socket's standing world frame on the approved rig (sheared by the (1,1,0.9) "
                      "parent) is Gram-Schmidt orthonormalised (origin and +Z exact, +Y made perpendicular), "
                      "as gear_kit.true_size_matrix does, and re-expressed in the new bone frame. Prop sockets "
                      "are unchanged: prop meshes keep their authored object space."}
        us.write_json(dst, out)
        report["manifests"][us.rel(dst)] = rep
    log("manifests written", list(report["manifests"]))

    # ------------------------------------------------------------------ 6. world-matched actions
    hand_r_offset = new_world["hand_r"].to_3x3().transposed() @ A_new[us.SPEAR].to_3x3()
    spear_socket = socket_local[us.SPEAR]
    report["actions"] = {}
    chosen = {}
    for action in actions:
        name = action.name
        frames = recorded[name]
        rigid = {n for n in fingers
                 if all(standing[n].to_quaternion().rotation_difference(fr["basis"][n].to_quaternion()).angle < 1e-5
                        and (standing[n].translation - fr["basis"][n].translation).length < 1e-7 for fr in frames)}
        olds, spear_rot = [], []
        for fr in frames:
            old = {}
            for n in names:
                F = to_new_arm @ fr["F"][n]
                old[n] = (F.translation.copy(), F @ Vector((0.0, old_len[n], 0.0)), F.to_3x3().col[0].copy())
            olds.append(old)
            target = gk.orthonormal(fr["props"][us.SPEAR] @ spear_socket, "Z", "Y").to_3x3()
            spear_rot.append({"hand_r": target @ spear_socket.to_3x3().transposed() @ hand_r_offset.transposed()})
        variants = {"literal": [solve_pose(R, o, rigid) for o in olds],
                    "literal_prop_hand": [solve_pose(R, o, rigid, fx) for o, fx in zip(olds, spear_rot)]}
        leg_ik = tuple(leg for leg in LEGS if max((G[leg[2]].translation - o[leg[2]][0]).length
                                                  for G, o in zip(variants["literal_prop_hand"], olds))
                       > LEG_PASS_THRESHOLD_M)
        lifts = [{} for _ in frames]
        weights = ik_weights(R, olds, variants["literal_prop_hand"], leg_ik) if leg_ik else [None] * len(olds)
        if leg_ik:
            variants["contact"], lifts = sole_pass(
                rig, R, lambda i, lift: solve_pose(R, olds[i], rigid, spear_rot[i], leg_ik, lift, weights[i]),
                frames, feet, sides, leg_ik)
        else:
            variants["contact"] = variants["literal_prop_hand"]
        stats = {"leg_pass_legs": [leg[0] for leg in leg_ik],
                 "leg_ik_weight": [{leg[0][-1]: round(w, 3) for leg, w in row.items()} if row else {}
                                   for row in weights],
                 "sole_lift_mm_max": max([v * 1000 for lf in lifts for v in lf.values()] or [0.0])}
        for key, poses in variants.items():
            lows = []
            for G in poses:
                set_pose(rig, R, G)
                lows.append(us.lowest(feet, *sides))
            reset_pose(rig)
            stats[key] = pose_stats(R, frames, poses, W_new, to_new_arm, rest, A_new[us.SPEAR], spear_socket, lows)
        poses = variants[VARIANT]
        chosen[name] = poses
        keys, previous, worst_offset = {}, {}, 0.0
        for f, G in enumerate(poses):
            for n in names:
                basis = basis_of(R, G, n)
                q = basis.to_quaternion()
                if n in previous:
                    q.make_compatible(previous[n])
                previous[n] = q
                path = f'pose.bones["{n}"]'
                for i in range(4):
                    keys.setdefault((path + ".rotation_quaternion", i), []).extend((f, q[i]))
                if n == "pelvis":
                    for i in range(3):
                        keys.setdefault((path + ".location", i), []).extend((f, basis.translation[i]))
                else:
                    worst_offset = max(worst_offset, basis.translation.length)
        assert worst_offset < 1e-5, (name, worst_offset)
        action.name = name + "__approved_rig"
        new_action = ac.write_keys(name, rig, keys, interpolation="BEZIER")
        new_action.use_fake_user = True
        assert new_action.name == name, new_action.name
        # The keys must reproduce the solved poses exactly at every keyed frame.
        us.play(rig, new_action)
        err_pos = err_rot = 0.0
        for f, G in enumerate(poses):
            scene.frame_set(f)
            for pb in rig.pose.bones:
                got, want = pb.matrix, G[pb.name]
                err_pos = max(err_pos, (got.translation - want.translation).length)
                err_rot = max(err_rot, math.degrees(got.to_quaternion().rotation_difference(want.to_quaternion()).angle))
        rig.animation_data_clear()
        reset_pose(rig)
        fc = ac.channelbag(new_action).fcurves[0]
        report["actions"][name] = {"frames": len(frames), "rigid_fingers": len(rigid),
                                   "key_replay_error_m": err_pos, "key_replay_error_deg": err_rot,
                                   "interpolation": fc.keyframe_points[0].interpolation,
                                   "handles": fc.keyframe_points[0].handle_left_type,
                                   "sole_lift_mm": [{leg[0][-1]: round(v * 1000, 3) for leg, v in lf.items()}
                                                    for lf in lifts],
                                   "variants": stats}
        assert err_pos < 1e-5 and err_rot < 1e-3, (name, err_pos, err_rot)
        log(name, "rigid fingers", len(rigid), "replay", f"{err_pos:.1e} m {err_rot:.1e} deg", "legs",
            stats["leg_pass_legs"], "lift max mm", round(stats["sole_lift_mm_max"], 2),
            json.dumps({k: {kk: (round(vv, 2) if isinstance(vv, float) else vv) for kk, vv in s.items()
                            if kk != "pos_mm_max"} for k, s in stats.items() if k in variants}))
        bpy.data.actions.remove(action)

    report["rebind_effect"] = {
        "what": "skin difference caused only by binding at the standing pose instead of the approved T-pose, "
                "under the candidate's own bone motion (the joint changes are excluded); linear-blend formula, "
                "so dual-quaternion meshes are approximated",
        "meshes": {o.name: {"blend": "dual quaternion" if preserve_volume[o.name] else "linear",
                            **{a: rebind_effect(bind[o.name], chosen[a], names, rest) for a in us.REVIEW_ACTIONS}}
                   for o in skinned}}
    for a in us.REVIEW_ACTIONS:
        worst = max(report["rebind_effect"]["meshes"].items(), key=lambda kv: kv[1][a]["max_mm"])
        log("rebind effect", a, worst[0], round(worst[1][a]["max_mm"], 2), "mm, p99",
            round(worst[1][a]["p99_mm"], 2), worst[1][a]["worst"])

    # ------------------------------------------------------------------ 7. checks and save
    for obj in us.hierarchy(height):
        assert all(abs(s - 1.0) < 1e-9 for s in obj.scale), (obj.name, tuple(obj.scale))
        sv = us.singular_values(obj.matrix_world)
        assert abs(sv.max() - 1) < 1e-6 and abs(sv.min() - 1) < 1e-6, (obj.name, sv)
    scene.frame_set(16)
    for image in bpy.data.images:
        if image.source == "FILE" and image.users and image.packed_file is None:
            image.pack()
    info = {"status": "isolated candidate; not approved; approved file untouched",
            "source": us.rel(us.APPROVED), "source_sha256": approved_sha,
            "method": "standing pose baked as rest; (1,1,0.9) baked into bones and meshes; actions world-matched",
            "variant": VARIANT, "baked_height_scale": 0.9,
            "manifests": [us.rel(us.NEW_SOL_FRAMES), us.rel(us.NEW_GEAR_FRAMES)]}
    scene["uniform_scale_candidate"] = json.dumps(info, sort_keys=True)
    height["baked_height_scale"] = 0.9
    bpy.context.preferences.filepaths.save_version = 0
    target = us.variant_blend(VARIANT)
    target.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(target))
    report["saved"] = us.rel(target)
    report["build_s"] = round(time.time() - T0, 1)
    us.write_json(us.variant_json(VARIANT, "build_report"), report)
    log("saved", target, f"{time.time() - T0:.0f} s")


main()
