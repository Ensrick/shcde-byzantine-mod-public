"""Icon Bearer deaths (icon-helper, art/NIGHT_SHIFT.md evening list): shared helpers for ib_deaths.py.

Builds on ib_common (read only: the outfit, the icon standard, the sheathed spathion, the mirrored left power
grip) and the Hoplite B2/B3 death kit (read only: b2_death's donors and the B2 arrow). Every output goes to
art/icon_bearer/deaths/ (data/, review/, the ignored _work/); nothing is written beside the shared tools.

What this adds:
  - free hands: an arm solved for a given wrist point and hand orientation (the analytic two-bone arm of
    b2_common with the wrist measured from its anatomical rest, not from a grip), for hands that hold nothing;
  - hand orientation from anatomical directions (fingers along, palm facing);
  - per-frame digits (a hand opening as it lets go) and per-phase props in one render and check hook;
  - the state file, with per-frame digits, props and the blood pool.
"""

import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True                 # read-only use of the shared tools: write nothing beside them

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Quaternion, Vector  # noqa: E402

HERE = Path(__file__).resolve().parent         # art/icon_bearer/deaths
sys.path.insert(0, str(HERE.parent))
import ib_common as ib  # noqa: E402
from ib_common import b1, b2, b3, vc, uvec  # noqa: E402,F401

_argv = sys.argv                               # b2_death reads its kind from the command line on import
sys.argv = sys.argv[:1]
sys.path.insert(0, str(b1.ACTIONS))
import b2_death as d2  # noqa: E402
sys.argv = _argv

DATA, WORK, REVIEW = HERE / "data", HERE / "_work", HERE / "review"
for _m in (ib, vc):
    _m.DATA, _m.WORK, _m.REVIEW = DATA, WORK, REVIEW
b1.DATA, b1.WORK, b1.REVIEW = DATA, WORK, REVIEW
b2.DATA, b2.WORK = DATA, WORK
FRONT, RIGHT, UP = b2.FRONT, b2.RIGHT, b2.UP


# --------------------------------------------------------------------------- hands

def hand_axes(ctx, side):
    """World (along, across, palm) of side's hand now: along from the wrist to the middle knuckle, across from
    the pinky knuckle to the index knuckle, palm out of the palm."""
    pb, mw = ctx.rig.pose.bones, ctx.rig.matrix_world
    wrist = mw @ pb[f"hand_{side}"].head
    idx, pky, mid = (mw @ pb[f"{f}_01_{side}"].head for f in ("index", "pinky", "middle"))
    along = (mid - wrist).normalized()
    across = idx - pky
    across = (across - along * across.dot(along)).normalized()
    palm = across.cross(along) if side == "r" else along.cross(across)
    return along, across, palm


def hand_key(ctx, side):
    """The fixed turn from a hand's anatomical frame (across, along, palm as columns) to its bone's world
    rotation (the finger roots ride the hand bone, so any pose gives the same key)."""
    along, across, palm = hand_axes(ctx, side)
    anat = Matrix((across, along, palm)).transposed()
    bone = (ctx.rig.matrix_world @ ctx.rig.pose.bones[f"hand_{side}"].matrix).to_3x3().normalized()
    return anat.inverted() @ bone


def hand_world(key, side, along, palm):
    """World rotation of side's hand bone with the fingers along `along` and the palm facing `palm`."""
    along = Vector(along).normalized()
    palm = Vector(palm) - along * Vector(palm).dot(along)
    palm.normalize()
    across = along.cross(palm) if side == "r" else palm.cross(along)
    return Matrix((across, along, palm)).transposed() @ key


def free_rest(rig, side):
    """b2.arm_rest with the wrist's straight line at the right hand's anatomical rest (a hand holding nothing);
    the left hand's is that mirrored, since the base's rest pose holds the left hand bent for the shield."""
    rest = dict(b2.arm_rest(rig, side))
    bones = rig.data.bones
    r_lo = bones["lowerarm_r"].matrix_local.to_3x3().normalized()
    r_ha = bones["hand_r"].matrix_local.to_3x3().normalized()
    m = r_lo.inverted() @ r_ha
    if side == "l":
        m = vc.ML3 @ m @ vc.ML3
    q = m.to_quaternion()
    rest["lo_to_hand"], rest["C"] = q, b2._np(q.to_matrix())
    return rest


ELBOW_GROUND = 0.06                    # m: an elbow stays at least this far above the ground


def free_arm(ctx, side, wrist_w, hand_w, pole_w, swivels, pole_weight=0.25, twist_range=(-85.0, 85.0), prefer=None,
             prefer_weight=0.5):
    """The analytic arm (b2.arm_candidates) with side's wrist at wrist_w and its hand at the world rotation
    hand_w, over the elbow swivels (0 points the elbow toward pole_w); prefer_weight per deg away from the
    swivel `prefer`; an elbow under ELBOW_GROUND is shut out. Nothing is applied. Returns (index of the
    cheapest swivel, candidates, the hand's armature rotation)."""
    rig = ctx.rig
    inv = rig.matrix_world.inverted()
    shoulder = np.array(rig.pose.bones[f"upperarm_{side}"].head)
    wrist = np.array(inv @ Vector(wrist_w))[None, :]
    hrot = b2._np(inv.to_3x3() @ hand_w)[None]
    pole = np.array((inv.to_3x3() @ Vector(pole_w)).normalized())
    rest = free_rest(rig, side)
    c = b2.arm_candidates(rest, shoulder, wrist, hrot, pole, b2.torso_frame(ctx), np.asarray(swivels, dtype=float),
                          twist_max=110.0, mats=True)
    elbow = shoulder + c["r_up"][..., :, 1] * rest["a"]                  # (1, M, 3) armature space
    elbow_z = elbow[..., 2] + rig.matrix_world.translation.z
    cost = (c["wrist_deg"] + pole_weight * np.abs(c["swivel"]) + 300.0 * c["pen"] + 1000.0 * c["short"]
            + 2.0 * (np.maximum(0.0, twist_range[0] - c["twist"]) + np.maximum(0.0, c["twist"] - twist_range[1]))
            + 5.0 * np.maximum(0.0, c["bend"] - 150.0)
            + 3000.0 * np.maximum(0.0, b1.GROUND_Z + ELBOW_GROUND - elbow_z))
    if prefer is not None:
        cost = cost + prefer_weight * np.abs((c["swivel"] - prefer + 180.0) % 360.0 - 180.0)
    return int(np.argmin(cost[0])), c, hrot[0]


def solve_free(ctx, side, wrist_w, hand_w, pole_w, swivel=None, swivels=None, **kw):
    """Apply side's arm (free_arm): the swivel searched every 3 deg (or over `swivels`), or the one given.
    Returns a report."""
    sw = [float(swivel)] if swivel is not None else (np.arange(-180.0, 180.0, 3.0) if swivels is None else swivels)
    j, c, hrot = free_arm(ctx, side, wrist_w, hand_w, pole_w, sw, **kw)
    b2.apply_arm(ctx, side, {"r_up": c["r_up"][0, j], "r_lo": c["r_lo"][0, j], "hand_rot": hrot})
    return {"swivel": float(c["swivel"][0, j]), "twist": round(float(c["twist"][0, j]), 1),
            "wrist_deg": round(float(c["wrist_deg"][0, j]), 1), "bend": round(float(c["bend"][0, j]), 1),
            "pen": round(float(c["pen"][0, j]), 3), "short_mm": round(float(c["short"][0, j]) * 1000, 1)}


def smooth_series(values, sigma=1.5, angle=True):
    """A time series (not a loop) smoothed by a Gaussian of `sigma` samples, ends reflected; angles
    (deg) are unwrapped first."""
    x = np.asarray(values, dtype=float)
    if angle:
        x = np.degrees(np.unwrap(np.radians(x)))
    r = min(int(math.ceil(3 * sigma)), len(x) - 1)
    if r < 1:
        return x
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    return np.convolve(np.pad(x, r, mode="reflect"), k / k.sum(), mode="valid")


def curl(q, share):
    """A digit's rotation `share` of the way from its rest (straight) to q; past 1 curls further."""
    q = q.normalized()
    if q.w < 0.0:
        q = -q
    axis, angle = q.to_axis_angle()
    return Quaternion(axis, angle * share)


FINGERS = ("thumb", "index", "middle", "ring", "pinky")
FLAT = {}                              # per side, the digits laid flat (flat_digits; filled by the builder)


def flat_digits(ctx, side, keep=0.1):
    """side's digits laid flat, for a hand pressed on something: this rig's rest hand is loosely cupped (the
    middle joints stand 5-6 cm and the thumb 7 cm out of the palm), so each finger and thumb segment, from the
    knuckle out, is turned into the palm's plane (about the axis that takes it there most directly), keeping
    `keep` of its bend. The digits' rotations ride the hand bone, so they hold in any pose. Returns
    {bone: quaternion}."""
    pb, mw = ctx.rig.pose.bones, ctx.rig.matrix_world
    names = [f"{f}_{j}_{side}" for f in FINGERS for j in ("01", "02", "03")]
    for n in names:
        pb[n].rotation_quaternion = Quaternion()
    bpy.context.view_layer.update()
    _along, _across, palm = hand_axes(ctx, side)
    out = {}
    for n in names:                                        # knuckle first: each segment after its parent
        m = (mw @ pb[n].matrix).to_3x3().normalized()
        d = m.col[1]
        p = d - palm * d.dot(palm)
        if p.length > 1e-6:
            turn = Quaternion().slerp(d.rotation_difference(p.normalized()), 1.0 - keep)
            pb[n].rotation_quaternion = (m.inverted() @ turn.to_matrix() @ m).to_quaternion()
            bpy.context.view_layer.update()
        out[n] = pb[n].rotation_quaternion.copy()
    return out


def hand_digits(side, share, grip=None):
    """side's digits `share` of the way from rest to the power grip (the right hand's B3 grip, the left's
    mirror of it); a negative share goes that far from rest toward the flat hand (FLAT) instead."""
    grip = grip or (b2.DIGITS if side == "r" else vc.LEFT["digits"])
    flat = FLAT.get(side, {})
    names = set(grip) | set(flat)                          # the same bones whichever way the share goes
    if share < 0.0:
        return {n: Quaternion().slerp(flat[n], min(1.0, -share)) if n in flat else Quaternion() for n in names}
    return {n: curl(grip[n], share) if n in grip else Quaternion() for n in names}


def smoothstep(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3.0 - 2.0 * x)


def ramp(t, a, b):
    """0 before a, 1 after b, eased between."""
    return smoothstep((t - a) / (b - a)) if b > a else float(t >= a)


# --------------------------------------------------------------------------- phases

class Hook:
    """Render and check hook (b1.render_views: after pose i is applied): per-index object matrices (armature
    space), visibility and digits. restore() puts the bone-parented props back and hides the extras."""

    def __init__(self, ctx, mats, visible=None, digits=None, index=None):
        self.ctx, self.mats, self.visible, self.digits = ctx, mats, visible or {}, digits
        self.index = index or (lambda i: i)
        self.basis = {o: o.matrix_basis.copy() for o in list(mats) + list(self.visible)}

    def __call__(self, i):
        k = self.index(i)
        mw = self.ctx.rig.matrix_world
        for obj, seq in self.mats.items():
            if seq[k] is not None:
                obj.matrix_world = mw @ seq[k]
        for obj, flags in self.visible.items():
            obj.hide_render = not flags[k]
        if self.digits is not None:
            for n, q in self.digits[k].items():
                self.ctx.rig.pose.bones[n].rotation_quaternion = q
        bpy.context.view_layer.update()

    def restore(self, hide=()):
        for obj, basis in self.basis.items():
            obj.matrix_basis = basis
        for obj in self.visible:
            obj.hide_render = True
        for obj in hide:
            obj.hide_render = True
        bpy.context.view_layer.update()


def rows(m):
    return [[round(v, 6) for v in r] for r in m]


def save(state, actions, meta):
    """data/<state>.json. actions = {name: {"frames", "poses", "props": {key: [Matrix]}, "digits": [{bone: q}],
    "extra": {...}}}: per action the body bones' local rotations (root and pelvis also locations), the props'
    armature-space matrices per frame and the digits of both hands per frame."""
    DATA.mkdir(parents=True, exist_ok=True)
    body = {"schema": "icon_bearer_state/1", "state": state, "rig": b1.RIG, "base": ib.OUTFIT.name,
            "finger_policy": "digits keyed per frame (digit_pose_by_frame_wxyz): the left hand in the mirrored "
                             "B3 power grip while it holds the icon; a free hand relaxed (30 % of the way to the "
                             "grip); a hand laid on the body or the ground flat (the digits turned into the palm's "
                             "plane, ibd_common.flat_digits)",
            "meta": meta, "actions": {}}
    for name, a in actions.items():
        entry = {"frames": list(a["frames"]), **b1.pose_rows(a["poses"]),
                 "props_armature_space": {k: [rows(m) for m in seq] for k, seq in a["props"].items()},
                 "digit_pose_by_frame_wxyz": {n: [[round(v, 9) for v in d[n]] for d in a["digits"]]
                                              for n in sorted(a["digits"][0])}}
        entry.update(a.get("extra", {}))
        body["actions"][name] = entry
    path = DATA / f"{state}.json"
    path.write_text(json.dumps(body, indent=1), encoding="utf-8")
    print("## saved", path)
    return path


def write_manifest(state, blocks, title, notes, per_row=12, part="sheet"):
    """_work/<state>/<part>.json for deaths/sheet.py."""
    path = WORK / state / f"{part}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"state": state, "blocks": blocks, "title": title, "notes": notes,
                                "per_row": per_row}, indent=1), encoding="utf-8")
    return path
