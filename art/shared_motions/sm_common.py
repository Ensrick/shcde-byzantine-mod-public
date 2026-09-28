"""Shared motions (hoplite-actions, art/NIGHT_SHIFT.md third task): motions built once on the shared
body and rendered for each unit in its own kit.

A render opens the unit's outfit (art/outfits/outfit_<unit>.blend, read only, never saved) and copies
Sol's props from the unit's actions file (art/vanguard/Vanguard_Actions.blend,
art/sentinel/Sentinel_Actions.blend, read only) onto the same rig, stowed for climbing and digging:
  - Vanguard: the kite shield on his back (point down, face out), the three javelins strapped across
    its face with their heads over his right shoulder, the sword sheathed and strapped over them the
    other way, hilt over his left shoulder. They are the author's models (art/vanguard/gear/NOTES.md:
    the sulitsa, the Magpie, mypPi's kite shield in team colour, the steel helmet) unless
    VANGUARD_GEAR=procedural; in his look 2 (vanguard_gear.LOOK, the default) the sword hangs sheathed
    from his belt at his left hip instead, with the war helmet and look 2's colours; stow_kit's
    `javelins` gives his javelin-count kits (3 to 0 on his back);
  - Sentinel: Sol's round shield on his back and quiver at his right hip (the quiver a little back and
    out from its own place), the bow flat across the shield; no hand axe (Sol's Sentinel shows it only
    in melee).
A motion may move the gear on the back (stow_kit's toward, lift, side and tilt) where its poses open a
gap or press the gear into him.
The pose tools are the Varangian B3 kit's (art/varangian/b3/var_common.py, on the Hoplite B3 helpers);
this module points their outputs here.
"""

import json
import math
import os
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
                 "props": ("Sentinel_Shield_Back", "Sentinel_Hip_Quiver", "Sentinel_Bow", "Sentinel_Bowstring"),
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


def build_scabbard(ctx, name="SM_Sword_Scabbard", mouth=0.13, end=0.84, half=0.036):
    """A plain leather scabbard for the Vanguard's sword: from `mouth` to `end` m up the sword's +Z, `half` m
    either side at the mouth (Sol's sword: its blade 0.15-0.80 m; the author's Magpie: vanguard_gear.scabbard_fit)."""
    leather = vc.material("SM_Scabbard_Leather", (0.20, 0.12, 0.07, 1.0))
    iron = vc.material("SM_Scabbard_Chape", (0.45, 0.45, 0.46, 1.0), metallic=0.7)
    mb = vc.MeshBuilder()
    outline = [(-half, mouth), (half, mouth), (0.78 * half, end - 0.04), (0.0, end), (-0.78 * half, end - 0.04)]
    mb.slab(outline, 0.016, 0)
    mb.box(-0.5 * half, 0.5 * half, -0.03, 0.03, end - 0.06, end + 0.005, 1)
    mb.v = [Vector((-v.y, v.x, v.z)) for v in mb.v]      # its width along the sword's X, like the blade
    obj = vc.mesh_object(ctx, name, mb.v, mb.f, [leather, iron], mb.m)
    obj.parent = None
    return obj


def stow_kit(ctx, unit, toward=0.0, tilt=0.0, pivot=(-0.30, 0.76), lift=0.0, side=0.0, hip=(-0.05, 0.06), javelins=3):
    """Sol's props for `unit`, stowed for climbing and digging, bone-parented on the current (standing)
    pose. A motion that leans the chest in or lifts the arms changes the gap behind the gear on his back
    from the one it has standing: `toward` (m) moves that gear closer (- away), `lift` (m) up, `side` (m)
    to his right, `tilt` (deg) turns its top in (- out) about a cross axis through `pivot` (fwd, up m,
    standing). `hip` (fwd, right m) moves the Sentinel's quiver from Sol's place (the ladder's default: at
    Sol's place the lifted thigh and the shield's rim met it). `javelins`: how many the Vanguard has on his
    back (his javelin-count kits, 3 to 0; JAVELINS_ON_BACK). Returns {name: object}."""
    out = _stow(ctx, unit, hip, javelins)
    if toward or tilt or lift or side:
        p = uvec(fwd=pivot[0], up=pivot[1])
        move = (Matrix.Translation(uvec(fwd=toward, right=side, up=lift) + p)
                @ Matrix.Rotation(math.radians(tilt), 4, uvec(right=-1.0)) @ Matrix.Translation(-p))
        for k in BACK_GEAR[unit]:
            if k in out:
                out[k].matrix_world = move @ out[k].matrix_world
        bpy.context.view_layer.update()
    return out


# which of the three strapped javelins (0 and 2 either side, 1 the middle) each javelin count keeps
JAVELINS_ON_BACK = {3: (0, 1, 2), 2: (0, 2), 1: (1,), 0: ()}


def vanguard_gear():
    """art/vanguard/gear/vanguard_gear.py (the author's models for the Vanguard), or None with
    VANGUARD_GEAR=procedural (Sol's props). Render-time only: nothing it does saves a .blend."""
    if os.environ.get("VANGUARD_GEAR", "model") != "model":
        return None
    sys.path.insert(0, str(ART / "vanguard" / "gear"))
    import vanguard_gear as gear
    return gear


def review_specular():
    """The review renders' Workbench with its specular highlight on, which is what shows metal there (the metal
    standard: the reviews show the sheen the atlas will have), as var_common.varangian_look does for the
    Varangian: b1.setup_render wrapped, in this process only."""
    if getattr(b1.setup_render, "specular", False) or getattr(b1.setup_render, "varangian_specular", False):
        return
    plain = b1.setup_render

    def setup_render(ctx, transparent=True):
        plain(ctx, transparent)
        ctx.scene.display.shading.show_specular_highlight = True

    setup_render.specular = True
    b1.setup_render = setup_render


def vanguard_kit(args):
    """The Vanguard's javelin-count kit named in a script's arguments (javelin3, javelin2, javelin1, sword),
    or None (his three javelins, as Sol's kit)."""
    kits = vanguard_gear().KITS if vanguard_gear() else {}
    return next((a for a in args if a in kits), None)


def _stow(ctx, unit, hip, javelins=3):
    src = load_objects(UNITS[unit]["kit"], UNITS[unit]["props"])
    out = {}
    if unit == "vanguard":
        # the author's models where the gear module is in use: the kite shield raised so it spans Sol's
        # height on his back, the javelins and the sword brought closer to rest on its shallower boss
        gear = vanguard_gear()
        fit = gear.stow_fit() if gear else {"lift_m": 0.0, "boss_y_m": 0.115, "boss_z_m": -0.02}
        # kite shield on the back: board centre 0.32 m behind the stance centre, face out, point down, its
        # point clear of his heels as he steps up
        board = frame(uvec(fwd=-0.325, right=0.0, up=1.12 + fit["lift_m"]), uvec(up=1.0), uvec(fwd=-1.0))
        out["shield"] = attach(ctx, src["Vanguard_Kite_Shield"], "spine_03", board, "SM_Vanguard_Kite_Back")
        # three javelins strapped across the shield's face (resting on its boss, 0.115 m out on Sol's), heads
        # over his right shoulder, the middle one's head beyond the others' (the heads are 0.07 m wide)
        d = uvec(right=0.36, up=0.93).normalized()
        across = uvec(right=0.93, up=-0.36).normalized()
        out_m = fit["boss_y_m"] + 0.020
        cross = 1.12 + fit["lift_m"] + fit["boss_z_m"] + 0.02
        for j, (off, lift) in enumerate(((-0.052, 0.0), (0.0, 0.21), (0.052, 0.0))):
            at = uvec(fwd=-0.325 - out_m, right=0.0, up=cross) + across * off + d * (lift - 0.10)
            out[f"javelin_{j}"] = attach(ctx, src["Vanguard_Javelin_Left_A"], "spine_03", frame(at, d, uvec(fwd=-1.0)),
                                         f"SM_Vanguard_Javelin_{j}")
        drop(ctx, out, [f"javelin_{j}" for j in range(3) if j not in JAVELINS_ON_BACK[javelins]])
        # the sword sheathed and strapped across the shield the other way, hilt over his left shoulder; in look 2 it
        # hangs sheathed from his belt instead (vanguard_gear.dress_stowed adds the belt scabbard to the kit)
        if not (gear and gear.LOOK == "2"):
            blade = uvec(right=0.40, up=-0.92).normalized()
            grip = uvec(fwd=-0.325 - out_m - 0.045, right=-0.20, up=1.46)
            hilt = frame(grip, blade, uvec(fwd=-1.0))
            out["sword"] = attach(ctx, src["Vanguard_Sword"], "spine_03", hilt, "SM_Vanguard_Sword_Sheathed")
            scab = build_scabbard(ctx, **(gear.scabbard_fit() if gear else {}))
            ctx.meshes.remove(scab)
            out["scabbard"] = attach(ctx, scab, "spine_03", hilt, "SM_Vanguard_Scabbard")
            bpy.data.objects.remove(scab)
        if gear:
            gear.dress_stowed(out)
            review_specular()
    else:
        out["shield"] = attach(ctx, src["Sentinel_Shield_Back"], "spine_03", None, "SM_Sentinel_Shield_Back")
        out["quiver"] = attach(ctx, src["Sentinel_Hip_Quiver"], "pelvis", None, "SM_Sentinel_Quiver")
        out["quiver"].matrix_world = Matrix.Translation(uvec(fwd=hip[0], right=hip[1])) @ out["quiver"].matrix_world
        # the bow flat across the shield's face (its board 0.035-0.04 m out from the centre, the bow 0.026 m
        # thick), upper tip over his right shoulder, lower at his left hip, the string above and to his left
        # (below, its upper tip met the quiver's arrows)
        sh = out["shield"].matrix_world
        face = sh.to_3x3().col[1].normalized()
        if face.dot(uvec(fwd=-1.0)) < 0:
            face = -face
        axis = uvec(right=0.52, up=0.85)
        axis = (axis - face * axis.dot(face)).normalized()
        bow = frame(sh.translation + face * 0.07, axis, face.cross(axis))
        out["bow"] = attach(ctx, src["Sentinel_Bow"], "spine_03", bow, "SM_Sentinel_Bow_Slung")
        out["bowstring"] = attach(ctx, src["Sentinel_Bowstring"], "spine_03", bow, "SM_Sentinel_Bowstring_Slung")
        # no hand axe: Sol's Sentinel shows it only in melee (art/sentinel/README.md, the action loadouts)
        # the author's recurve bow, its string and arrows, and the helmet's steel (art/sentinel/gear/NOTES.md;
        # SENTINEL_GEAR=procedural keeps Sol's props). Render-time only: nothing here saves a .blend.
        sys.path.insert(0, str(ART / "sentinel" / "gear"))
        import sentinel_gear
        sentinel_gear.dress_stowed(out)
    return out


BACK_GEAR = {"vanguard": ("shield", "javelin_0", "javelin_1", "javelin_2", "sword", "scabbard"),
             "sentinel": ("shield", "bow", "bowstring")}


def drop(ctx, kit, names):
    """The kit without `names`, taken out of the scene (a unit shows a tool in their place)."""
    for k in names:
        o = kit.pop(k, None)
        if o is not None:
            ctx.meshes.remove(o)
            bpy.data.objects.remove(o)
    return kit


FALL_GROUP = {"vanguard": BACK_GEAR["vanguard"],               # what comes off in a fall: lying on his back he
              "sentinel": ("shield", "bow", "bowstring", "quiver")}   # would be on it (the quiver sits behind his hip);
#                                                                 look 2's belt scabbard stays on him


def belt_follow(kit):
    """For a kit with look 2's belt scabbard (the Vanguard's): a function of a turn (deg out, back; None for none)
    that sets the scabbard on him as its render handler would (scabbard.follow: lifted where the ground is in the
    way), since the shared motions pose him without changing frames. Otherwise None."""
    if "belt_scabbard" not in kit:
        return None
    import scabbard                                     # art/vanguard/gear, on the path through vanguard_gear()
    scabbard.sync()

    def follow(turn=None):
        scabbard.follow(turn)
        bpy.context.view_layer.update()
    return follow


class FallGear:
    """Render hook for a fall: the gear on his back comes off in one piece (FALL_GROUP: the shield with what
    is strapped over it, and the Sentinel's quiver) and lands on the ground by his right side, face up;
    everything else stays on him. `release` is the share of the way to the ground per phase (0 on him, 1
    landed); `spot` the landing's distance out from his right hip (m). A piece on another bone than the
    shield's settles into its place against the shield in `start_pose` as it goes."""

    def __init__(self, ctx, kit, unit, lying_pose, start_pose, release, spot=0.50, arc=0.45):
        self.ctx, self.release, self.arc = ctx, release, arc
        self.objs = [kit[k] for k in FALL_GROUP[unit] if k in kit]
        self.anchor = kit["shield"]
        self.basis = {o: o.matrix_basis.copy() for o in self.objs}
        b1.apply_pose(ctx, start_pose)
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
            bow = (self.out * self.arc + vc.UP * self.arc / 3.0) * math.sin(math.pi * t)          # clear of him
            now = (Matrix.Translation(on.translation.lerp(self.land.translation, t) + bow)
                   @ a.slerp(b, t).to_matrix().to_4x4())
            rel = {}
            for o in self.objs:                         # from its place on him now to its place in the group
                r0, r1 = on.inverted() @ o.matrix_world, self.rel[o]
                q0, q1 = r0.to_quaternion(), r1.to_quaternion()
                if q0.dot(q1) < 0.0:
                    q1 = -q1
                rel[o] = Matrix.Translation(r0.translation.lerp(r1.translation, t)) @ q0.slerp(q1, t).to_matrix().to_4x4()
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
