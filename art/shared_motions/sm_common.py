"""Shared motions (hoplite-actions, art/NIGHT_SHIFT.md third task): motions built once on the shared
body and rendered for each unit in its own kit.

A render opens the unit's outfit (art/outfits/outfit_<unit>.blend, read only, never saved) and copies
Sol's props from the unit's actions file (art/vanguard/Vanguard_Actions.blend,
art/sentinel/Sentinel_Actions.blend, read only) onto the same rig, stowed for climbing and digging:
  - Vanguard: the kite shield on his back (point down, face out), the three javelins strapped across
    its face with their heads over his right shoulder, the sword sheathed and strapped over them the
    other way, hilt over his left shoulder;
  - Sentinel: Sol's round shield on his back and quiver at his right hip (their own places), the bow
    slung across his back over the shield, the hand axe tucked under the bow, head over his left
    shoulder.
(At the hip the sword and the axe caught the thigh as he stepped up the rungs.)
The pose tools are the Varangian B3 kit's (art/varangian/b3/var_common.py, on the Hoplite B3 helpers);
this module points their outputs here.
"""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent                 # art/shared_motions
ART = HERE.parent
sys.path.insert(0, str(ART / "varangian" / "b3"))
import var_common as vc  # noqa: E402
from var_common import b1, b2, b3, uvec  # noqa: E402,F401

DATA, WORK, REVIEW = HERE / "data", HERE / "_work", HERE / "review"
b1.DATA, b1.WORK, b1.REVIEW = DATA, WORK, REVIEW
b2.DATA, b2.WORK = DATA, WORK
vc.DATA, vc.WORK, vc.REVIEW = DATA, WORK, REVIEW
PPM_GAME = vc.PPM_GAME

UNITS = {
    "vanguard": {"outfit": ART / "outfits" / "outfit_vanguard.blend", "kit": ART / "vanguard" / "Vanguard_Actions.blend",
                 "props": ("Vanguard_Kite_Shield", "Vanguard_Javelin_Left_A", "Vanguard_Sword"),
                 "title": "Vanguard", "carrier": "Skirmisher"},
    "sentinel": {"outfit": ART / "outfits" / "outfit_sentinel.blend", "kit": ART / "sentinel" / "Sentinel_Actions.blend",
                 "props": ("Sentinel_Shield_Back", "Sentinel_Hip_Quiver", "Sentinel_Bow", "Sentinel_Bowstring",
                           "Sentinel_Hand_Axe"),
                 "title": "Sentinel", "carrier": "Archer"},
}


def unit_arg(args):
    unit = next((a for a in args if a in UNITS), None)
    assert unit, f"name a unit: {sorted(UNITS)}"
    return unit


# --------------------------------------------------------------------------- props

def load_objects(path, names):
    """Sol's objects copied from `path` (not linked into the scene; only their meshes are used)."""
    with bpy.data.libraries.load(str(path), link=False) as (src, dst):
        dst.objects = [n for n in names if n in src.objects]
    return {o.name.split(".")[0]: o for o in dst.objects if o is not None}


def bone_tail(ctx, bone):
    pb = ctx.rig.pose.bones[bone]
    return ctx.rig.matrix_world @ pb.matrix @ Matrix.Translation((0.0, pb.bone.length, 0.0))


def attach(ctx, src, bone, world=None, name=None):
    """A new object with src's mesh, bone-parented to our rig: at src's own bone-relative place, or at
    `world` in the current pose."""
    obj = bpy.data.objects.new(name or src.name + "_SM", src.data)
    ctx.scene.collection.objects.link(obj)
    obj.parent, obj.parent_type, obj.parent_bone = ctx.rig, "BONE", bone
    if world is None:
        obj.matrix_parent_inverse = src.matrix_parent_inverse.copy()
        obj.matrix_basis = src.matrix_basis.copy()
    else:
        obj.matrix_parent_inverse = Matrix()
        obj.matrix_basis = bone_tail(ctx, bone).inverted() @ world
    bpy.context.view_layer.update()
    ctx.meshes.append(obj)
    return obj


def frame(origin, z, y_hint):
    """World matrix: +Z along z, +Y toward y_hint (made square), origin at `origin`."""
    z = Vector(z).normalized()
    y = Vector(y_hint) - z * Vector(y_hint).dot(z)
    y.normalize()
    return Matrix.Translation(origin) @ Matrix((y.cross(z), y, z)).transposed().to_4x4()


def build_scabbard(ctx, name="SM_Sword_Scabbard"):
    """A plain leather scabbard for the Vanguard's sword (its blade, 0.15-0.80 m up the sword's +Z)."""
    leather = vc.material("SM_Scabbard_Leather", (0.20, 0.12, 0.07, 1.0))
    iron = vc.material("SM_Scabbard_Chape", (0.45, 0.45, 0.46, 1.0), metallic=0.7)
    mb = vc.MeshBuilder()
    outline = [(-0.036, 0.13), (0.036, 0.13), (0.028, 0.80), (0.0, 0.84), (-0.028, 0.80)]
    mb.slab(outline, 0.016, 0)
    mb.box(-0.018, 0.018, -0.03, 0.03, 0.78, 0.845, 1)
    mb.v = [Vector((-v.y, v.x, v.z)) for v in mb.v]      # its width along the sword's X, like the blade
    obj = vc.mesh_object(ctx, name, mb.v, mb.f, [leather, iron], mb.m)
    obj.parent = None
    return obj


def stow_kit(ctx, unit, toward=0.0, tilt=0.0, pivot=(-0.30, 0.76)):
    """Sol's props for `unit`, stowed for climbing and digging, bone-parented on the current (standing)
    pose. A motion that leans the chest in or lifts the arms opens a gap behind the gear on his back that
    it does not have standing: `toward` (m) moves that gear closer, `tilt` (deg) turns its top in about a
    cross axis through `pivot` (fwd, up m, standing). Returns {name: object}."""
    out = _stow(ctx, unit)
    if toward or tilt:
        p = uvec(fwd=pivot[0], up=pivot[1])
        move = (Matrix.Translation(uvec(fwd=toward) + p) @ Matrix.Rotation(math.radians(tilt), 4, uvec(right=-1.0))
                @ Matrix.Translation(-p))
        for k in BACK_GEAR[unit]:
            out[k].matrix_world = move @ out[k].matrix_world
        bpy.context.view_layer.update()
    return out


def _stow(ctx, unit):
    src = load_objects(UNITS[unit]["kit"], UNITS[unit]["props"])
    out = {}
    if unit == "vanguard":
        # kite shield on the back: board centre 0.32 m behind the stance centre, face out, point down, its
        # point clear of his heels as he steps up
        board = frame(uvec(fwd=-0.325, right=0.0, up=1.12), uvec(up=1.0), uvec(fwd=-1.0))
        out["shield"] = attach(ctx, src["Vanguard_Kite_Shield"], "spine_03", board, "SM_Vanguard_Kite_Back")
        # three javelins strapped across the shield's face (resting on its boss, 0.115 m out), heads over his
        # right shoulder, the middle one's head beyond the others' (the heads are 0.07 m wide)
        d = uvec(right=0.36, up=0.93).normalized()
        across = uvec(right=0.93, up=-0.36).normalized()
        for j, (off, lift) in enumerate(((-0.052, 0.0), (0.0, 0.21), (0.052, 0.0))):
            at = uvec(fwd=-0.325 - 0.135, right=0.0, up=1.12) + across * off + d * (lift - 0.10)
            out[f"javelin_{j}"] = attach(ctx, src["Vanguard_Javelin_Left_A"], "spine_03", frame(at, d, uvec(fwd=-1.0)),
                                         f"SM_Vanguard_Javelin_{j}")
        # the sword sheathed and strapped across the shield the other way, hilt over his left shoulder (at his
        # side it caught the thigh as he stepped up the rungs)
        blade = uvec(right=0.40, up=-0.92).normalized()
        grip = uvec(fwd=-0.325 - 0.18, right=-0.20, up=1.46)
        hilt = frame(grip, blade, uvec(fwd=-1.0))
        out["sword"] = attach(ctx, src["Vanguard_Sword"], "spine_03", hilt, "SM_Vanguard_Sword_Sheathed")
        scab = build_scabbard(ctx)
        ctx.meshes.remove(scab)
        out["scabbard"] = attach(ctx, scab, "spine_03", hilt, "SM_Vanguard_Scabbard")
        bpy.data.objects.remove(scab)
    else:
        out["shield"] = attach(ctx, src["Sentinel_Shield_Back"], "spine_03", None, "SM_Sentinel_Shield_Back")
        out["quiver"] = attach(ctx, src["Sentinel_Hip_Quiver"], "pelvis", None, "SM_Sentinel_Quiver")
        # the bow across his back over the shield: upper tip over his right shoulder, lower at his left hip
        sh = out["shield"].matrix_world
        face = sh.to_3x3().col[1].normalized()
        if face.dot(uvec(fwd=-1.0)) < 0:
            face = -face
        centre = sh.translation + face * 0.13 + uvec(up=-0.02)
        axis = uvec(right=0.52, up=0.85).normalized()
        bow = frame(centre, axis, face)
        out["bow"] = attach(ctx, src["Sentinel_Bow"], "spine_03", bow, "SM_Sentinel_Bow_Slung")
        out["bowstring"] = attach(ctx, src["Sentinel_Bowstring"], "spine_03", bow, "SM_Sentinel_Bowstring_Slung")
        # the hand axe tucked under the bow across his back, head over his left shoulder (at his hip it caught
        # the thigh as he stepped up the rungs)
        haft = uvec(right=-0.45, up=0.89).normalized()
        at = centre + face * 0.04 + uvec(right=0.10, up=-0.12)
        out["axe"] = attach(ctx, src["Sentinel_Hand_Axe"], "spine_03", frame(at, haft, face), "SM_Sentinel_Axe_Back")
    return out


BACK_GEAR = {"vanguard": ("shield", "javelin_0", "javelin_1", "javelin_2", "sword", "scabbard"),
             "sentinel": ("shield", "bow", "bowstring", "axe")}


class FallGear:
    """Render hook for a fall: the gear on his back comes off in one piece, the shield with what is strapped
    over it (a lying man would be on it), and lands on the ground by his right side, face up; everything
    else stays on him. `release` is the share of the way to the ground per phase (0 on him, 1 landed);
    `spot` the landing's distance out from his right hip (m)."""

    def __init__(self, ctx, kit, unit, lying_pose, release, spot=0.50):
        self.ctx, self.release = ctx, release
        self.objs = [kit[k] for k in BACK_GEAR[unit] if k in kit]
        self.anchor = kit["shield"]
        self.basis = {o: o.matrix_basis.copy() for o in self.objs}
        on = self.anchor.matrix_world.copy()
        spine = ctx.rig.matrix_world @ ctx.rig.pose.bones["spine_03"].head
        self.face = 1.0 if on.to_3x3().col[1].dot(on.translation - spine) > 0.0 else -1.0   # local Y away from him
        self.rel = {o: on.inverted() @ o.matrix_world for o in self.objs}      # each piece against the shield
        b1.apply_pose(ctx, lying_pose)
        mw, pb = ctx.rig.matrix_world, ctx.rig.pose.bones
        self.hip = mw @ pb["thigh_r"].head
        along = self.hip - (mw @ pb["pelvis"].head)
        along.z = 0.0
        self.out = along.normalized() if along.length > 1e-6 else uvec(right=1.0)
        self.place(spot)

    def place(self, spot, shift=0.0):
        """Land `spot` m out from his right hip and `shift` m along his body (+ toward his head's side of the
        hip, as the shield's long axis runs)."""
        out = self.out
        side = Vector((out.y, -out.x, 0.0))
        flat = frame(Vector((self.hip.x, self.hip.y, 0.0)) + out * spot + side * shift, side, vc.UP * self.face)
        co = np.vstack([[list(flat @ self.rel[o] @ v.co) for v in o.data.vertices] for o in self.objs])
        self.land = Matrix.Translation((0.0, 0.0, b1.CONTACT_Z - float(co[:, 2].min()))) @ flat
        self.spot = (round(spot, 2), round(shift, 2))

    def __call__(self, i):
        for o in self.objs:
            o.matrix_basis = self.basis[o]
        bpy.context.view_layer.update()
        t = self.release[i] if i < len(self.release) else 0.0
        if t > 0.0:
            on = self.anchor.matrix_world.copy()
            a, b = on.to_quaternion(), self.land.to_quaternion()
            if a.dot(b) < 0.0:
                b = -b
            bow = self.out * 0.45 * math.sin(math.pi * t) + vc.UP * 0.15 * math.sin(math.pi * t)   # clear of him
            now = (Matrix.Translation(on.translation.lerp(self.land.translation, t) + bow)
                   @ a.slerp(b, t).to_matrix().to_4x4())
            rel = {o: on.inverted() @ o.matrix_world for o in self.objs}
            for o in self.objs:
                o.matrix_world = now @ rel[o]
            bpy.context.view_layer.update()

    def restore(self):
        for o in self.objs:
            o.matrix_basis = self.basis[o]
        bpy.context.view_layer.update()


def kit_overlaps(ctx, kit, skip=()):
    """Intersecting triangle pairs between each kit prop and the visible body (not the parts in skip)."""
    return {k: o for k, o in ((k, vc.overlaps(ctx, obj, skip=skip)) for k, obj in kit.items()) if o}


# --------------------------------------------------------------------------- the ladder guide

LADDER = {"fwd": 0.20, "rung0": 0.25, "rung": 0.30, "rails": 0.24, "top": 2.75}


def build_ladder(ctx, name="SM_Guide_Ladder"):
    """A plain ladder in front of him for the review only (the game draws its own ladder): two rails and
    rungs every LADDER["rung"] m from LADDER["rung0"] m, its rungs' centres LADDER["fwd"] m ahead."""
    wood = vc.material("SM_Ladder_Wood", (0.58, 0.46, 0.30, 1.0))
    mb = vc.MeshBuilder()
    x, y = LADDER["rails"], -LADDER["fwd"]
    for sx in (-x, x):
        mb.box(sx - 0.022, sx + 0.022, y - 0.028, y + 0.028, 0.0, LADDER["top"], 0)
    n = 0
    while LADDER["rung0"] + n * LADDER["rung"] < LADDER["top"] - 0.05:
        z = LADDER["rung0"] + n * LADDER["rung"]
        a = len(mb.v)
        mb.tube(-x, x, 0.017, 0.017, 0, n=8)
        for i in range(a, len(mb.v)):                   # the tube along X at the rung's height
            v = mb.v[i]
            mb.v[i] = Vector((v.z, v.x + y, v.y + z))
        n += 1
    return vc.mesh_object(ctx, name, mb.v, mb.f, [wood], mb.m)       # on the rig, so it turns with him


def load_actions(path):
    """{action: [pose, ...]} from a data file written by var_common.save."""
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    out = {}
    for name, a in d["actions"].items():
        rot, loc = a["rotation_quaternion"], a["location"]
        n = len(a["frames"])
        out[name] = [{b: (Quaternion(rot[b][i]), Vector(loc[b][i]) if b in loc else Vector()) for b in b1.BODY}
                     for i in range(n)]
    return out, d
