"""The Vanguard's right arm holding a shaft (the javelin, the sword) in the power grip, weapon-led (NOTES.md): for the
grip's centre at a point and the shaft along an axis, the fist's turn about the shaft, the elbow's swivel and the
forearm's twist that keep the wrist straightest (b2_common.shaft_search, the Hoplite's arm solve; the power grip's
standard: the wrist within 8 degrees of straight in flexion and deviation). idles.py's relaxed holds and clips (and
look 2's guard) and kits.py's aimed throw (look 2) hold their shafts through it.

  import right_hold
  pose, got = right_hold.hold(ctx, pose, point, right_hold.frames(axis, x_ref, rolls), pole, swivels)
"""
import math

import numpy as np
from mathutils import Matrix, Quaternion, Vector

import core_common as c                          # noqa: E402  (art/vanguard on the path)
import b2_common as b2                           # noqa: E402  (on the path through core_common)

CONTINUE = {"rolls": np.arange(-15.0, 15.1, 1.5), "swivels": np.arange(-15.0, 15.1, 1.5), "roll_weight": 0.2}


def socket(rig):
    """The power grip's socket (world): its origin the grip's centre, +Z along the shaft."""
    return rig.matrix_world @ rig.pose.bones["hand_r"].matrix @ b2.L(c.PALM)


def elbow_dir(rig):
    """World direction of the right elbow off the line from the shoulder to the wrist."""
    mw, pb = rig.matrix_world, rig.pose.bones
    s, e, w = (mw @ pb[n].head for n in ("upperarm_r", "lowerarm_r", "hand_r"))
    u = (w - s).normalized()
    return ((e - s) - u * (e - s).dot(u)).normalized()


def frames(axis, x_ref, rolls):
    """Socket frames (R, 3, 3), world: +Z along `axis`, +X turned by each roll (deg) about it from x_ref."""
    return b2.shaft_frames(np.array([list(Vector(axis).normalized())]), np.asarray(rolls, dtype=float),
                           np.array([list(x_ref)]))[0]


def between(a, b, t):
    """The socket frame (3x3) a fraction t of the way from `a` to `b`: its shaft along the great circle from a's
    to b's, the fist's turn about the shaft eased from a's to b's."""
    za, zb = a.col[2].normalized(), b.col[2].normalized()
    z = za.slerp(zb, t) if za.angle(zb) > 1e-6 else za.copy()
    xa = za.rotation_difference(z) @ a.col[0]
    xb = zb.rotation_difference(z) @ b.col[0]
    xa, xb = (xa - z * xa.dot(z)).normalized(), (xb - z * xb.dot(z)).normalized()
    turn = math.atan2(xa.cross(xb).dot(z), xa.dot(xb))
    x = Quaternion(z, turn * t) @ xa
    return Matrix((x, z.cross(x), z)).transposed()


def hold(ctx, pose, point, rots, pole, swivels, extra=None, twist_range=(-70.0, 70.0)):
    """`pose` with the right arm holding the grip's centre at `point` in the best of the socket frames `rots`
    ((N, 3, 3) world): for each, the elbow's swivel (from `pole`, a world direction, over `swivels` degrees, 0.15 a
    degree) and the forearm's best twist (a degree a degree outside twist_range); the cost is the wrist's bend (60
    a degree over 7.5), the arm inside his torso or head, `extra` per frame. Returns (pose, {"socket": world 4x4,
    "elbow": world direction, "wrist_deg", "twist_deg", "elbow_bend_deg", "short_mm", "arm_in_body", "index"})."""
    rig = ctx.rig
    kept = b2.PALM
    b2.PALM = c.PALM                               # the Vanguard's power grip (as build_vanguard.py sets it)
    try:
        c.b1.apply_pose(ctx, pose)
        n, val = b2.shaft_search(ctx, "r", list(point), np.asarray(rots, dtype=float), pole, swivels, extra,
                                 twist_max=90.0, limit=b2.WRIST_LIMIT - 0.5, twist_range=twist_range)
        b2.apply_arm(ctx, "r", val)
        got = {"socket": socket(rig), "elbow": elbow_dir(rig), "wrist_deg": round(b2.wrist_bend(ctx, "r"), 2),
               "twist_deg": round(float(val["twist"]), 1), "elbow_bend_deg": round(float(val["bend"]), 1),
               "short_mm": round(float(val["short"]) * 1000, 1), "arm_in_body": round(float(val["pen"]), 3),
               "index": int(n)}
    finally:
        b2.PALM = kept
    return c.b1.capture(rig), got


def hold_near(ctx, pose, point, axis, near, x_ref=None, span=None, weight=None):
    """hold() for the shaft along `axis`, continuing from `near` (a neighbouring phase's hold): the fist's turn
    within CONTINUE's span of near's (or, given x_ref, within `span` degrees of that direction at `weight` a
    degree), the elbow within CONTINUE's span of near's."""
    ref = near["socket"].to_3x3().col[0] if x_ref is None else x_ref
    rolls = CONTINUE["rolls"] if span is None else np.arange(-span, span + 0.01, 1.5)
    weight = CONTINUE["roll_weight"] if weight is None else weight
    return hold(ctx, pose, point, frames(axis, ref, rolls), near["elbow"], CONTINUE["swivels"],
                weight * np.abs(rolls))


def hold_free(ctx, pose, point, axis, pole, x_ref, weight=0.05):
    """hold() for the shaft along `axis` over every turn of the fist (5 degree steps, `weight` a degree off the
    direction x_ref) and every elbow swivel, then refined about the best."""
    rolls = np.arange(-180.0, 180.0, 5.0)
    _pose, got = hold(ctx, pose, point, frames(axis, x_ref, rolls), pole, np.arange(-180.0, 180.0, 5.0),
                      weight * np.abs(rolls))
    best = float(rolls[got["index"]])
    fine = np.arange(best - 5.0, best + 5.01, 1.0)
    return hold(ctx, pose, point, frames(axis, x_ref, fine), got["elbow"], np.arange(-6.0, 6.01, 1.0),
                weight * np.abs(fine))


def arm_dirs(ctx, pose):
    """The right upper arm's and forearm's directions (armature space) and the forearm's twist (deg, as
    b2.arm_candidates counts it: about its own axis from its hinge frame) in `pose`."""
    c.b1.apply_pose(ctx, pose)
    pb = ctx.rig.pose.bones
    s, e, w = (pb[n].head.copy() for n in ("upperarm_r", "lowerarm_r", "hand_r"))
    u, f = (e - s).normalized(), (w - e).normalized()
    rest = b2.arm_rest(ctx.rig, "r")
    r_lo0 = b2._np_basis(np.array(f), np.cross(np.array(u), np.array(f))) @ rest["lo_local_T"]
    ry = r_lo0.T @ b2._np(pb["lowerarm_r"].matrix.to_3x3())
    return u, f, math.degrees(math.atan2(ry[0, 2], ry[0, 0]))


def arm_led(ctx, pose, upper_dir, fore_dir, twist_deg, axis, span=6.0, swing_max=b2.WRIST_LIMIT):
    """`pose` with the right upper arm and forearm along the given armature directions (the elbow a hinge
    between them), the forearm twisted within `span` degrees of twist_deg, and the wrist swung within swing_max, the
    twist and swing standing the shaft (through the power grip) nearest `axis` (world) (b2.arm_led's search with
    the twist held near a given one, so a motion keeps a smooth twist). Returns (pose, {"socket", "axis_off_deg",
    "twist_deg", "wrist_deg"})."""
    rig = ctx.rig
    kept = b2.PALM
    b2.PALM = c.PALM
    try:
        c.b1.apply_pose(ctx, pose)
        rest = b2.arm_rest(rig, "r")
        u, f = np.array(Vector(upper_dir).normalized()), np.array(Vector(fore_dir).normalized())
        hinge = np.cross(u, f)
        r_up = b2._np_basis(u, hinge) @ rest["up_local_T"]
        r_lo0 = b2._np_basis(f, hinge) @ rest["lo_local_T"]
        pz = b2._socket_np("r")[0][:, 2]
        grid = np.arange(-swing_max, swing_max + 1e-9, 0.5)
        sx, sz = np.meshgrid(grid, grid)
        keep = np.hypot(sx, sz) <= swing_max + 1e-9
        sx, sz = sx[keep], sz[keep]
        ang = np.radians(np.hypot(sx, sz))
        ax = np.stack([sx, np.zeros_like(sx), sz], axis=1)
        ax = np.where(ang[:, None] > 0, ax / np.maximum(np.linalg.norm(ax, axis=1, keepdims=True), 1e-12),
                      [1.0, 0.0, 0.0])
        kx = np.zeros((len(ax), 3, 3))
        kx[:, 0, 1], kx[:, 0, 2], kx[:, 1, 0] = -ax[:, 2], ax[:, 1], ax[:, 2]
        kx[:, 1, 2], kx[:, 2, 0], kx[:, 2, 1] = -ax[:, 0], -ax[:, 1], ax[:, 0]
        d = np.eye(3) + np.sin(ang)[:, None, None] * kx + (1 - np.cos(ang))[:, None, None] * (kx @ kx)
        v = rest["C"] @ d @ pz
        taus = np.radians(np.arange(twist_deg - span, twist_deg + span + 1e-9, 0.5))
        ct, st = np.cos(taus), np.sin(taus)
        ry_v = np.stack([ct[:, None] * v[None, :, 0] + st[:, None] * v[None, :, 2],
                         np.broadcast_to(v[None, :, 1], (len(taus), len(v))),
                         -st[:, None] * v[None, :, 0] + ct[:, None] * v[None, :, 2]], axis=-1)
        shaft = ry_v @ r_lo0.T
        target = np.array((rig.matrix_world.inverted().to_3x3() @ Vector(axis)).normalized())
        off = np.degrees(np.arccos(np.clip(shaft @ target, -1.0, 1.0)))
        score = off + 0.01 * np.degrees(ang)[None, :] + 0.05 * np.abs(np.degrees(taus) - twist_deg)[:, None]
        i, j = np.unravel_index(int(np.argmin(score)), score.shape)
        tau = taus[i]
        ry = np.array([[math.cos(tau), 0.0, math.sin(tau)], [0.0, 1.0, 0.0], [-math.sin(tau), 0.0, math.cos(tau)]])
        r_lo = r_lo0 @ ry
        b2.apply_arm(ctx, "r", {"r_up": r_up, "r_lo": r_lo, "hand_rot": r_lo @ rest["C"] @ d[j]})
        got = {"socket": socket(rig), "axis_off_deg": round(float(off[i, j]), 2), "twist_deg": round(math.degrees(tau), 1),
               "wrist_deg": round(b2.wrist_bend(ctx, "r"), 2)}
    finally:
        b2.PALM = kept
    return c.b1.capture(rig), got
