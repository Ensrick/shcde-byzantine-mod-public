"""Icon Bearer deaths: three falls of 24 phases x 8 facings on the Bedouin healer carrier (icon-helper).

Carrier (art/hoplite/CARRIER_BEDOUIN_HEALER.md, "Deaths"): slot = 8 x phase + base + facing, phases 1-24.
  arrow    state 111       slots 896-1087    3 updates a phase: 1-23 once (1.7 s), 24 held 180 updates (4.5 s)
  struck   states 114-116  slots 1088-1279   1-23 twice each at 2 updates (4 a phase, 2.3 s), 24 held 60
  doubled  state 113       slots 1280-1471   as 114
The native deaths grow a blood pool from about phase 19-20; here it spreads from 19 and is full in 24.

  - arrow:   an arrow (the Hoplite B2 size: 14 mm thick, 0.58 m showing) in his right breast from phase 1,
             standing out and up; his right hand goes under the wound and stays there, the left to his belly;
             the knees buckle and he falls on his back (UAL1 Death01, as the Hoplite's backward deaths, the
             upright layer fading as he folds).
  - struck:  the same backward fall without the arrow; his right hand goes to his belly, the left to his breast;
             they come off him once he lies still and flop to the ground beside him.
  - doubled: he doubles over, both hands to his belly, sinks to his knees (UAL1 Fixing_Kneeling) and topples
             forward onto his face (the Hoplite B3 gravity topple on the knees), the hands leaving the belly
             only as he goes down.
  The arms are ours, not the donor's (Death01 flings them overhead): each hand has a few keyed goals that lie
  on his chest or belly, or on the ground; a goal is solved exactly (a free arm, ibd_common.solve_free, the
  fingers laid along the forearm so the wrist stays nearly straight); while a goal holds, the arm is solved
  again on every frame; between two goals the arm's joints turn from one solution to the other (slerp), so
  no elbow can flip. A hand laid on him lies flat (ibd_common.flat_digits: this rig's rest hand is cupped)
  and rides the patch of coat under it, not a bone, since the body bends under it (patch_frame), eased out
  along the surface wherever it would still sink in. The left fist keeps the icon in the B3 power grip
  (mirrored) until it lets go. Every pose is set exactly on the ground (floor_low: his lowest point, the arms
  and the tunic's skirt left out), so he neither floats nor sinks as he lands.
  - Standard: let go early (as the knees buckle; as he doubles over) it drops onto its butt under gravity,
    drifting clear of his feet, and topples over it like a rod (theta'' = g / l sin theta), in game time, away
    from the body; it lands with its back (+Y) up and the banner under it, with one small bounce, and lies on
    its ferrule and the banner's pinned edge (icon_drop).
  - Spathion: the scabbard hangs from his belt by its mouth; it turns about that point as he goes down, only as
    far as it must to stay out of his legs, arms and the ground, and ends lying flat beside his left leg.
  - Outfit: the brass lamellar coat and helmet (outfit_icon_bearer_brass.blend, ib_common.OUTFIT), as the
    idle, walk and run.

Run from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 art/icon_bearer/outfit_icon_bearer_brass.blend \
      --python art/icon_bearer/deaths/ib_deaths.py [-- quick | render | data]
then:  py -3 art/icon_bearer/deaths/sheet.py deaths
("quick": solved and checked, nothing written; "render": the saved data rendered again, nothing solved, as when
only the look changes; "data": solved, checked and saved, no review renders. The banner's cloth is run and saved
in every mode but "quick", from the idle's phase 1 in data/idle.json.)

The banner (ib_banner.py; the author, 2026-09-27: the standard is the cross with four golden discs, the cloth in
front of the pole): each death runs the cloth through its phases at its game time from the idle's phase 1, without
the loops' shape spring, so it falls with him: it comes down first, as the standard falls toward its front, and lies
on the ground under the lying standard, clear of his body, his gear, the arrow and the blood (banner_fall). The rigid
standard (pole, crossbar, finial) is checked again with it, as it no longer has the painted panel.
"""

import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ibd_common as c  # noqa: E402
from ibd_common import ib, b1, b2, vc, d2, uvec, FRONT, RIGHT, UP  # noqa: E402
import b3_death as d3  # noqa: E402  (the gravity topple and the prone arms; read only)
import ib_banner as bn  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
QUICK = "quick" in ARGS
RENDER_ONLY = "render" in ARGS          # the saved data (data/deaths.json) rendered again, nothing solved
DATA_ONLY = "data" in ARGS              # solved, checked and saved; no review renders
STATE = "deaths"
PHASES, TIME_WEIGHT = 24, 0.3
IDLE_JSON = Path(ib.__file__).resolve().parent / "data" / "idle.json"
KINDS = {
    "arrow": {"title": "arrow in the chest", "carrier": "state 111", "slots": "896-1087", "motion": "back",
              "arrow": True, "updates": 3, "corpse": 180, "action": "Icon_Bearer_Death_Arrow",
              "table": "1-23 once at 3 updates, 24 held 60 entries (180 updates)"},
    "struck": {"title": "struck down", "carrier": "states 114-116", "slots": "1088-1279", "motion": "back",
               "arrow": False, "updates": 4, "corpse": 60, "action": "Icon_Bearer_Death",
               "table": "1-23 twice each at 2 updates, 24 held 30 entries (60 updates)"},
    "doubled": {"title": "doubled over", "carrier": "state 113", "slots": "1280-1471", "motion": "forward",
                "arrow": False, "updates": 4, "corpse": 60, "action": "Icon_Bearer_Death_Doubled",
                "table": "1-23 twice each at 2 updates, 24 held 30 entries (60 updates)"},
}
ONLY = [a for a in ARGS if a in KINDS] or list(KINDS)
# the backward fall (b2_death.BACK): donor frames 0-45; the left hand lets go of the icon at `release`
BACK = {"donor": ("UAL1", "Death01"), "last": 45, "fade": (14, 28), "arm_l_fade": (2, 12), "release": 8}
# the forward fall (b3_death.body_forward): kneel 0-21, topple 21-33, still by 40. He doubles over first:
# spine_01-03 bend `double` deg further forward (in over frames double_in, handed over to the kneel's own lean
# over double_out), the head `head` deg more; the icon goes at `release`
FWD = {"kneel": ("UAL1", "Fixing_Kneeling", 21), "prone": ("UAL1", "Swim_Fwd_Loop", 16), "fade": (6, 18),
       "topple": (21, 33), "last": 40, "release": 3, "double": 26.0, "double_in": (1, 7), "double_out": (12, 21),
       "head": 10.0}
TOPPLE_FROM_DEG = 22.0                  # the rod's start angle: he is already bent over when the knees land
# the icon's fall: direction (forward, right), how far it drifts that way before its butt lands (m, clear of his
# feet), how fast it tips as it leaves the hand (deg/s); its centre of mass up the pole from the butt (m), the
# rod's effective length (m) and the landing bounce (deg)
ICON_FALL = {"back": ((0.75, -0.65), 0.5, 40.0), "forward": ((0.55, -0.85), 0.55, 45.0)}
ICON_COM, ICON_ROD_M, ICON_BOUNCE_DEG = 0.95, 1.1, 4.0
SCABBARD_PIVOT = 0.07                  # m up the sword's axis from its grip socket: the scabbard's mouth
SWING_PELVIS_Z = (0.44, 0.20)          # it swings from hanging to lying as the pelvis comes down these (m)
SCABBARD_OUT = {"crouch": 22.0, "lie": 35.0}   # deg its chape splays out from the leg: sinking; lying
SCABBARD_CLEAR = 0.22                  # m from the mouth beyond which contacts with the body count
SCABBARD_AVOID = ("Male_Peasant_Legs", "Male_Peasant_Body", "Male_Peasant_Feet", "Male_Peasant_Arms",
                  "Byzantine_Padded_Sleeve_L", "Byzantine_Padded_Sleeve_R", "Sol_Lamellar_Coat",
                  "Sol_Lamellar_Plates", "Byzantine_Mail_Front_Slit_Liner")
BLOOD_GROWTH = {19: 0.22, 20: 0.42, 21: 0.6, 22: 0.76, 23: 0.9, 24: 1.0}
# the arrow sticks out of his right breast (forward, right, up): shot from ahead and above, so it stands up and
# out, clear of the forearm under it when he hunches (the B2 arrow sticks out nearly level)
ARROW_OUT = (1.0, 0.30, 0.55)
KEY_PHASES = [1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 24]
RELAXED, ON_BODY = 0.3, -1.0            # digits' share of the grip: a relaxed hand; a hand laid flat (FLAT)
STANDOFF = 0.03                         # m from the body's surface to the middle of a hand laid on it (the
                                        # palm's skin stands 30 mm out of the hand bone)
DEPTH_OK = 0.003                        # m a hand laid on the body may sink behind its outer surface
SWIVEL_NEAR = 45.0                      # deg a held goal's elbow may swivel from its key's
WRIST_PRESS, FINGER_REACH = 28.0, 0.10  # a pressed hand's wrist bends at most this (deg); palm to fingertip (m)
LIFT_OFF = 0.09                         # m a hand comes off the body before it goes elsewhere
REACH_OFF = 0.10                        # m off the body a hand passes on its way to press on it
RELEASE_OPEN = 0.5                      # donor frames the fist takes to open as it lets go of the icon
HAND_OFF = [0.06]                       # m from the wrist to the middle of the palm (measured in main)
SKIP_RAY = ("Male_Peasant_Arms", "Byzantine_Padded_Sleeve_L", "Byzantine_Padded_Sleeve_R")
# the rendered trunk a hand is laid on: the brass coat (shell and plates) over the tunic, the mail
TRUNK = ("Sol_Lamellar_Plates", "Sol_Lamellar_Coat", "Male_Peasant_Body", "Byzantine_Mail_Gorget",
         "Byzantine_Mail_Front_Slit_Liner")
ARM_BONES = {s: (f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}") for s in "lr"}
KEYS_HAND = {}                          # the hands' anatomical keys (main)


# --------------------------------------------------------------------------- body

PATCHES = {}                            # "patch:<n>" -> (its triangles {part: indices}, bone, normal in its frame)


class Frames(dict):
    """The body frames a goal can ride, as posed now: bones, and the surface patches hands are laid on
    ("patch:<n>", patch_frame), measured when first asked for."""

    def __init__(self, ctx, bones):
        super().__init__(bones)
        self.ctx = ctx

    def __missing__(self, key):
        patch, bone, normal = PATCHES[key]
        self[key] = patch_frame(self.ctx, patch, self[bone], normal)
        return self[key]


def frames_now(ctx):
    pb, mw = ctx.rig.pose.bones, ctx.rig.matrix_world
    return Frames(ctx, {n: mw @ pb[n].matrix for n in ("spine_03", "spine_01", "pelvis")})


def frames_at(ctx, pose):
    b1.apply_pose(ctx, pose)
    return frames_now(ctx)


def idle_shoulders(seq, clav):
    """The clavicles as in the idle (clav): the donors' shrug with the arms they fling, which are not used."""
    return [dict(p, **{n: (q.copy(), l.copy()) for n, (q, l) in clav.items()}) for p in seq]


def body_back(ctx, refs, clav):
    """b2_death.body_back: Death01 on the upright layer fading as he folds, feet pinned, the idle's shoulders,
    then the floor."""
    action, first, _last = ctx.retarget(*BACK["donor"])
    donor = b1.sample(ctx, action, range(first, BACK["last"] + 1))
    ref = donor[0]
    pres, upright = b1.upright_full(ctx, ref, refs["chain_rot"])
    posture = b1.posture_from(ref, pres, refs["arms"])
    layered = d2.layer_fading(donor, ref, posture, BACK["fade"], BACK["arm_l_fade"])
    layered = b1.calibrate(ctx, layered, refs["calibration_dz"])
    locked, lock = b1.lock_feet(ctx, layered, pins=refs["canonical_ankles"])
    grounded, floor = body_floor(ctx, idle_shoulders(locked, clav))
    return grounded, {"upright": upright, "feet": lock, "floor": floor,
                      "source": f"UAL1 Death01 f{first}-f{BACK['last']}, the upright layer fading f{BACK['fade'][0]}-"
                                f"f{BACK['fade'][1]}"}


def body_forward(ctx, refs, clav):
    """b3_death.body_forward with a double-over first, the idle's shoulders, then the floor."""
    F = FWD
    kneel_action, _f, _l = ctx.retarget(*F["kneel"][:2])
    donor = b1.sample(ctx, kneel_action, range(0, F["kneel"][2] + 1))
    prone_action, _f, _l = ctx.retarget(*F["prone"][:2])
    prone = b1.sample(ctx, prone_action, [F["prone"][2]])[0]
    ref = donor[0]
    pres, upright = b1.upright_full(ctx, ref, refs["chain_rot"])
    posture = b1.posture_from(ref, pres, refs["arms"])
    kneel = d2.layer_fading(donor, ref, posture, F["fade"], (2, 12))
    kneel = b1.calibrate(ctx, kneel, refs["calibration_dz"])
    bent, leans = [], []
    for f, pose in enumerate(kneel):            # the double-over, eased in and handed over to the kneel's lean
        b1.apply_pose(ctx, pose)
        s = c.ramp(f, *F["double_in"]) * (1.0 - c.ramp(f, *F["double_out"]))
        for bone, w in zip(("spine_01", "spine_02", "spine_03"), (0.3, 0.35, 0.35)):
            b1.rotate_local(ctx.rig, bone, b1.LAT, math.radians(F["double"] * s * w))
        b1.rotate_local(ctx.rig, "Head", b1.LAT, math.radians(F["head"] * s))
        leans.append(round(b1.lean_deg(ctx.rig), 1))
        bent.append(b1.capture(ctx.rig))
    kneel, lock = b1.lock_feet(ctx, bent, pins=refs["canonical_ankles"])
    last = kneel[-1]
    shift = d2.knees_xy(ctx, last) - d2.knees_xy(ctx, prone)
    prone = d2.move_pelvis_world(ctx, prone, (shift.x, shift.y, 0.0))
    prone = d3.prone_arms(ctx, prone)
    lift = b1.CONTACT_Z - (b1.lowest_mm(ctx, prone) / 1000.0 + b1.GROUND_Z)
    prone = d2.move_pelvis_world(ctx, prone, (0.0, 0.0, lift))
    feet = {}
    for key, pose in (("kneel", last), ("prone", prone)):
        b1.apply_pose(ctx, pose)
        mw = ctx.rig.matrix_world
        feet[key] = {s: (mw @ ctx.rig.pose.bones[f"foot_{s}"].head, ctx.rig.pose.bones[f"foot_{s}"].matrix.to_quaternion())
                     for s in "lr"}
    seq = list(kneel)
    t0, t1 = F["topple"]
    d3.TOPPLE = dict(d3.TOPPLE, from_deg=TOPPLE_FROM_DEG)
    fall, seconds = d3.topple_curve(t1 - t0 + 1)
    bounce, settle = d3.TOPPLE["bounce_m"], d3.TOPPLE["settle_frames"]
    for t in range(t0 + 1, F["last"] + 1):
        i = t - t0
        s = float(fall[i]) if i < len(fall) else 1.0
        pose = {n: (last[n][0].slerp(prone[n][0], s), last[n][1].lerp(prone[n][1], s)) for n in last}
        after = i - (len(fall) - 1)
        if 1 <= after <= settle:
            up = bounce * math.sin(math.pi * after / settle) * (1.0 - after / (settle + 1))
            pose = d2.move_pelvis_world(ctx, pose, (0.0, 0.0, up))
        b1.apply_pose(ctx, pose)
        for side in "lr":
            (a0, r0), (a1, r1) = feet["kneel"][side], feet["prone"][side]
            goal, rot = a0.lerp(a1, s), r0.slerp(r1, s)
            b1.solve_leg(ctx, side, goal, rot)
            under = b1.CONTACT_Z - b1.sole_min(ctx, side)
            if under > 0.0:
                b1.solve_leg(ctx, side, goal + Vector((0.0, 0.0, under)), rot)
        seq.append(b1.capture(ctx.rig))
    grounded, floor = body_floor(ctx, idle_shoulders(seq, clav))
    return grounded, {"upright": upright, "feet": lock, "floor": floor, "kneel_lean_deg": leans,
                      "topple_seconds": round(seconds, 3), "prone_lift_m": round(lift, 3),
                      "source": f"UAL1 Fixing_Kneeling f0-f{F['kneel'][2]} doubled over a further {F['double']:.0f} "
                                f"deg, a gravity topple on the knees f{t0}-f{t1} ({seconds:.2f} s, from "
                                f"{TOPPLE_FROM_DEG:.0f} deg) to UAL1 Swim_Fwd_Loop f{F['prone'][2]} face down, one bounce"}


def floor_low(ctx, pose):
    """The lowest point of the body in `pose` (world z) and its part: the solid body of b1 (the tunic's skirt
    left out) without the arms and sleeves, which are placed afterwards, on the ground."""
    b1.apply_pose(ctx, pose)
    low, owner = math.inf, None
    for obj in ctx.solid_objects:
        if obj.name in SKIP_RAY:
            continue
        co = b1.ac.world_mesh(obj)[0]
        mask = ctx.solid.get(obj.name)
        z = float((co[mask] if mask is not None else co)[:, 2].min())
        if z < low:
            low, owner = z, obj.name
    return low, owner


def grounded(ctx, pose):
    """`pose` moved straight up or down so that its lowest point (floor_low) is on the ground. Returns (pose,
    the move in m, the part on the ground)."""
    low, owner = floor_low(ctx, pose)
    dz = b1.CONTACT_Z - low
    p = dict(pose)
    p["pelvis"] = (pose["pelvis"][0], pose["pelvis"][1] + b1.pelvis_shift(ctx, pose, dz))
    return p, dz, owner


def body_floor(ctx, seq):
    """Every pose on the ground, exactly (grounded): a dying man is always on it, by his feet, knees or body.
    (b1.body_floor only raises, easing each lift over the neighbouring frames, which leaves him floating just
    before he lands.)"""
    out, moves, owners = [], [], []
    for pose in seq:
        p, dz, owner = grounded(ctx, pose)
        out.append(p)
        moves.append(dz)
        owners.append(owner)
    return out, {"moved_mm": [round(v * 1000, 1) for v in moves], "on_the_ground": owners,
                 "raised_max_mm": round(max(moves) * 1000, 1), "lowered_max_mm": round(-min(moves) * 1000, 1)}


# --------------------------------------------------------------------------- arm goals

class Target:
    """A hand's goal riding a body frame (bone None: fixed in the world): the wrist point, the hand bone's
    rotation and the elbow's preferred direction, in that frame; `share` is the digits' curl. A hand laid on a
    surface also keeps the surface's normal there (`normal`, same frame): it is laid along its forearm again
    wherever it is solved (ArmTrack.solve_goal)."""

    def __init__(self, bone, wrist, hand, pole, share, normal=None, press_out=0.0, press_limit=None, press_back=False):
        self.bone, self.wrist, self.hand, self.pole, self.share = bone, Vector(wrist), hand.copy(), Vector(pole), share
        self.normal = Vector(normal) if normal is not None else None
        self.press_out, self.press_limit, self.press_back = press_out, press_limit, press_back

    @staticmethod
    def of(frames, bone, wrist_w, hand_w, pole_w, share, normal_w=None, press_out=0.0, press_limit=None,
           press_back=False):
        """The goal given in the world now, riding `bone` from here on."""
        if bone is None:
            return Target(None, wrist_w, hand_w, pole_w, share, normal_w, press_out, press_limit, press_back)
        m = frames[bone]
        r = m.to_3x3().normalized().inverted()
        return Target(bone, m.inverted() @ Vector(wrist_w), r @ hand_w, r @ Vector(pole_w), share,
                      r @ Vector(normal_w) if normal_w is not None else None, press_out, press_limit, press_back)

    def moved(self, frames, offset_w, share=None):
        """A limp copy (no surface; its fingers follow the forearm wherever it is solved) with the wrist moved by
        a world offset measured on `frames`."""
        r = frames[self.bone].to_3x3().normalized().inverted() if self.bone else Matrix.Identity(3)
        goal = Target(self.bone, self.wrist + r @ Vector(offset_w), self.hand, self.pole,
                      self.share if share is None else share)
        goal.limp = True
        return goal

    def at(self, frames):
        if self.bone is None:
            return self.wrist.copy(), self.hand.copy(), self.pole.normalized()
        m = frames[self.bone]
        r = m.to_3x3().normalized()
        return m @ self.wrist, r @ self.hand, (r @ self.pole).normalized()

    def normal_at(self, frames):
        if self.normal is None:
            return None
        return (self.normal if self.bone is None else frames[self.bone].to_3x3().normalized() @ self.normal).normalized()


def anat_along(side, hand_w):
    """The fingers' direction of a hand bone at the world rotation hand_w (hand_world's inverse)."""
    return (hand_w @ KEYS_HAND[side].inverted()).col[1].normalized()


def press(f, normal, limit=None, back=False):
    """A hand pressed on a surface (normal) at the end of a forearm pointing f: the fingers follow the forearm
    turned toward the surface by at most `limit` deg (WRIST_PRESS; so the wrist bends no more than that), the
    palm facing it (with `back`, the back of the hand on it, the palm up). Returns (fingers' direction, palm
    direction, how far the middle of the palm must stand out along the normal so the fingertips only reach the
    surface)."""
    limit = math.radians(WRIST_PRESS if limit is None else limit)
    face = normal if back else -normal
    p = f - normal * f.dot(normal)
    if p.length < 1e-6:
        return f.copy(), face, 0.0
    p.normalize()
    tilt = f.angle(p)
    if tilt <= limit:
        return p, face, 0.0
    axis = f.cross(p).normalized()
    along = (Quaternion(axis, limit) @ f).normalized()
    palm = (face - along * face.dot(along)).normalized()
    return along, palm, math.sin(tilt - limit) * FINGER_REACH


def relay(ctx, side, wrist, hand, pole, normal, swivels=None, prefer=None, lift=0.0, limit=None, back=False):
    """Solve the arm, then press the hand on the surface of `normal` along its forearm (press: the middle of
    the palm kept where it was, `lift` m further out) and solve again. Returns (wrist, hand, report)."""
    centre = wrist + anat_along(side, hand) * HAND_OFF[0] - normal * lift
    c.solve_free(ctx, side, wrist, hand, pole, swivels=swivels, prefer=prefer)
    along, palm, out = press(forearm_dir(ctx, side), normal, limit, back)
    hand = c.hand_world(KEYS_HAND[side], side, along, palm)
    wrist = centre + normal * out - along * HAND_OFF[0]
    rep = c.solve_free(ctx, side, wrist, hand, pole, swivels=swivels, prefer=prefer)
    return wrist, hand, dict(rep, lift_mm=round(out * 1000, 1))


def arm_rots(ctx, side):
    return [ctx.rig.pose.bones[n].rotation_quaternion.copy() for n in ARM_BONES[side]]


def with_arm(pose, side, rots):
    out = dict(pose)
    for n, q in zip(ARM_BONES[side], rots):
        out[n] = (q.copy(), pose[n][1].copy())
    return out


ARM_MASKS = []                          # (arms mesh, vc.hand_masks) once the scene is set up (main)


def arm_low_now(ctx, side):
    """The lowest point of side's arm, hand and sleeve as posed now (world z)."""
    arms, masks = ARM_MASKS[0]
    sleeve = next(o for o in ctx.skinned if o.name == b2.SLEEVE[side])
    return min(float(b1.ac.world_mesh(arms)[0][masks[f"arm_{side}"]][:, 2].min()),
               float(b1.ac.world_mesh(sleeve)[0][:, 2].min()))


def set_digits(ctx, side, share):
    for n, q in c.hand_digits(side, share).items():
        ctx.rig.pose.bones[n].rotation_quaternion = q
    bpy.context.view_layer.update()


def arm_low(ctx, pose, side, share):
    """arm_low_now in `pose`, side's digits at `share` of the grip."""
    b1.apply_pose(ctx, pose)
    set_digits(ctx, side, share)
    return arm_low_now(ctx, side)


def forearm_dir(ctx, side):
    pb, mw = ctx.rig.pose.bones, ctx.rig.matrix_world
    return ((mw @ pb[f"hand_{side}"].head) - (mw @ pb[f"lowerarm_{side}"].head)).normalized()


TRUNK_KEEP = {}                         # per trunk part, the vertices a hand may be laid on (main: trunk_masks)
PATCH_RADIUS = 0.13                     # m round the middle of a laid hand: the surface it lies on (patch_near)
PUSH_MAX = 0.05                         # m a held hand may be eased out along its surface at most


def trunk_masks(ctx):
    """Per TRUNK part, the vertices a hand may be laid on: not the tunic's sleeves (heaviest bone an arm's: a
    hand's own sleeve is not the body it lies on) and not its skirt below the belt (b1's solid mask; under the
    coat)."""
    arm = ("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")
    out = {}
    for o in ctx.skinned:
        if o.name in TRUNK:
            names = {g.index: g.name for g in o.vertex_groups}
            keep = np.array([not (len(v.groups) and names.get(max(v.groups, key=lambda e: e.weight).group,
                                                               "").split("_")[0] in arm) for v in o.data.vertices])
            if o.name in ctx.solid:
                keep &= ctx.solid[o.name]
            out[o.name] = keep
    return out


def trunk_parts(ctx):
    """The rendered trunk as posed now: [(part, world vertices, triangles kept by TRUNK_KEEP)]."""
    out = []
    for o in ctx.skinned:
        if o.name in TRUNK and not o.hide_render:
            co, t = b1.ac.world_mesh(o)
            out.append((o.name, co, t[TRUNK_KEEP[o.name][t].all(axis=1)]))
    return out


def trunk_tree(ctx, patch=None, parts=None):
    """One BVH of the rendered trunk as posed now (only a patch's triangles, when given: {part: indices into
    trunk_parts' triangles}). Returns (tree, each part's first triangle, part names)."""
    cos, tris, base, starts, names = [], [], 0, [], []
    for name, co, t in parts or trunk_parts(ctx):
        if patch is not None:
            if name not in patch:
                continue
            t = t[patch[name]]
        starts.append(sum(len(x) for x in tris))
        names.append(name)
        cos.append(co)
        tris.append(t + base)
        base += len(co)
    return BVHTree.FromPolygons(np.vstack(cos).tolist(), np.vstack(tris).tolist(), all_triangles=True), starts, names


def patch_near(ctx, point, radius=PATCH_RADIUS):
    """The trunk's triangles with a corner within `radius` of a point, as posed now: {part: indices}."""
    out = {}
    for name, co, t in trunk_parts(ctx):
        near = np.linalg.norm(co - np.array(point), axis=1) < radius
        idx = np.nonzero(near[t].any(axis=1))[0]
        if len(idx):
            out[name] = idx
    return out


def patch_frame(ctx, patch, bone_m, normal_local):
    """The frame of a surface patch as posed now (the body bends under a laid hand, so the hand rides the
    patch, not a bone): origin its centroid, z its mean normal (each triangle's taken on the side of the laid
    hand's normal, carried by the bone), y the bone's y turned into its plane; area weighted."""
    ref = (bone_m.to_3x3().normalized() @ normal_local).normalized()
    cen, nrm, area = np.zeros(3), np.zeros(3), 0.0
    for name, co, t in trunk_parts(ctx):
        if name not in patch:
            continue
        tri = co[t[patch[name]]]
        cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        a = np.linalg.norm(cross, axis=1)
        cross *= np.sign(cross @ np.array(ref))[:, None]
        nrm += cross.sum(axis=0)
        cen += (tri.mean(axis=1) * a[:, None]).sum(axis=0)
        area += float(a.sum())
    z = Vector(nrm).normalized()
    y = bone_m.to_3x3().col[1]
    y = (y - z * y.dot(z)).normalized()
    return Matrix.Translation(Vector(cen / area)) @ Matrix((y.cross(z), y, z)).transposed().to_4x4()


def hand_depth(ctx, side, normal, trunk, reach=0.10):
    """How far (m) side's hand, as posed now, sinks behind the surface of `trunk` (trunk_tree of the patch it
    lies on) along `normal`; 0 when it rests on it or stands off: per hand vertex, a ray cast back in from
    `reach` m out along the normal. Returns (depth, the part it sinks into)."""
    arms, masks = ARM_MASKS[0]
    tree, starts, names = trunk
    n = Vector(normal).normalized()
    worst, owner = 0.0, None
    for v in b1.ac.world_mesh(arms)[0][masks[f"hand_{side}"]]:
        hit = tree.ray_cast(Vector(v) + n * reach, -n, reach)
        if hit[0] is not None and reach - hit[3] > worst:
            worst, owner = reach - hit[3], names[int(np.searchsorted(starts, hit[2], side="right")) - 1]
    return worst, owner


def laid_goal(ctx, pose, side, bone, point_w, pole_w, normal_w=None, palm_w=None, flex_deg=12.0, share=ON_BODY,
              point_is_palm=True, clear_of=None, pole_weight=0.25, press_limit=None, back_down=False):
    """A goal whose fingers continue the forearm: with `normal_w` the hand lies on that surface (press: palm onto
    it, the middle of the palm at point_w, the wrist bent at most press_limit deg), else it hangs limp (fingers
    along the forearm, curled flex_deg toward the palm, the palm facing palm_w as nearly as it can). Solved a
    few times, laying the hand along the forearm found. With clear_of "trunk" the hand backs off along the
    normal until it sinks no more than DEPTH_OK behind the trunk's surface (hand_depth); with clear_of
    "ground" it rises until the whole arm is on or above the ground. Returns (Target riding `bone`, report)."""
    fr = frames_at(ctx, pose)
    sh = ctx.rig.matrix_world @ ctx.rig.pose.bones[f"upperarm_{side}"].head
    n = Vector(normal_w).normalized() if normal_w is not None else None
    patch = patch_near(ctx, point_w) if clear_of == "trunk" else None
    trunk = trunk_tree(ctx, patch) if patch else None

    def solve_at(point):
        """The hand laid at `point`: (wrist, hand, report, press offset, the arm's lowest z, its depth in the
        trunk)."""
        b1.apply_pose(ctx, pose)
        along = (point - sh).normalized()
        palm = (n * (1.0 if back_down else -1.0)) if n is not None else Vector(palm_w).normalized()
        out = 0.0
        for _ in range(3):
            wrist = point + (n * out if n is not None else Vector()) - along * HAND_OFF[0] if point_is_palm else point
            c.solve_free(ctx, side, wrist, c.hand_world(KEYS_HAND[side], side, along, palm), pole_w,
                         pole_weight=pole_weight)
            f = forearm_dir(ctx, side)
            if n is not None:
                along, palm, out = press(f, n, press_limit, back_down)
            else:
                p = palm - f * palm.dot(f)
                p = p.normalized() if p.length > 1e-6 else palm
                along = (f * math.cos(math.radians(flex_deg)) + p * math.sin(math.radians(flex_deg))).normalized()
                palm = p
        wrist = point + (n * out if n is not None else Vector()) - along * HAND_OFF[0] if point_is_palm else point
        hand = c.hand_world(KEYS_HAND[side], side, along, palm)
        rep = c.solve_free(ctx, side, wrist, hand, pole_w, pole_weight=pole_weight)
        set_digits(ctx, side, share)
        low = arm_low_now(ctx, side)
        depth = hand_depth(ctx, side, n, trunk)[0] if trunk is not None else 0.0
        return wrist, hand, rep, out, low, depth

    point, backed = Vector(point_w), 0.0
    wrist, hand, rep, out, low, depth = solve_at(point)
    if clear_of == "ground" and low < b1.CONTACT_Z:
        lo, hi = 0.0, 0.16                                   # bisect the least rise that keeps the arm off it
        for _ in range(9):
            mid = 0.5 * (lo + hi)
            if solve_at(point + Vector((0.0, 0.0, mid)))[4] >= b1.CONTACT_Z:
                hi = mid
            else:
                lo = mid
        backed = hi
        wrist, hand, rep, out, low, depth = solve_at(point + Vector((0.0, 0.0, hi)))
    elif trunk is not None:
        for _ in range(5):                                   # out along the normal until it rests on the body
            if depth <= DEPTH_OK:
                break
            backed += depth - 0.5 * DEPTH_OK
            wrist, hand, rep, out, low, depth = solve_at(point + n * backed)
    rep = dict(rep, backed_off_mm=round(backed * 1000, 1), press_out_mm=round(out * 1000, 1),
               arm_low_mm=round((low - b1.GROUND_Z) * 1000, 1), depth_mm=round(depth * 1000, 1))
    if patch:                                                # it rides the surface it lies on
        key = f"patch:{len(PATCHES)}"
        PATCHES[key] = (patch, bone, fr[bone].to_3x3().normalized().inverted() @ n)
        bone = key
    goal = Target.of(fr, bone, wrist, hand, pole_w, share, normal_w, out, press_limit, back_down)
    goal.swivel = rep["swivel"]                              # a goal on the ground is solved again exactly so
    goal.patch = patch                                       # the surface it lies on, for the held frames
    return goal, rep


def best_goal(ctx, pose, side, bone, point_w, variants, **common):
    """laid_goal for each variant (a dict of its arguments over `common`); the one with the straightest wrist,
    a forearm twist past 85 deg counting double, out of reach shut out. Returns (Target, report)."""
    best = None
    for v in variants:
        goal, rep = laid_goal(ctx, pose, side, bone, point_w, **dict(common, **{k: a for k, a in v.items()
                                                                                if k != "name"}))
        score = rep["wrist_deg"] + 2.0 * max(0.0, abs(rep["twist"]) - 85.0) + 100.0 * (rep["short_mm"] > 0.0)
        if best is None or score < best[0]:
            best = (score, goal, dict(rep, variant=v.get("name", "")))
    return best[1], best[2]


class ArmTrack:
    """One arm over donor time. keys: [(frame, goal, ease exponent)], a goal a Target, or "HOLD" (the left fist on
    the icon, `hold(pose, t)` applies it). A goal repeated on two keys holds: the arm is solved on every frame
    between them at the first key's swivel. Between two different goals the arm's joints slerp from the first
    goal's solution (at its frame) to the second's (at its frame), eased (smoothstep ** exponent)."""

    def __init__(self, ctx, side, keys, body_at, hold=None):
        self.ctx, self.side, self.keys, self.body_at, self.hold = ctx, side, keys, body_at, hold
        self.cache = {}

    def solution(self, k):
        """(joint rotations, swivel, report) of key k solved on its own frame's body."""
        if k not in self.cache:
            f, goal, _e = self.keys[k]
            pose = self.body_at(f)
            if goal == "HOLD":
                p, rep = self.hold(pose, f)
                b1.apply_pose(self.ctx, p)
                self.cache[k] = (arm_rots(self.ctx, self.side), None, rep)
            else:
                rep = self.solve_goal(goal, pose)
                self.cache[k] = (arm_rots(self.ctx, self.side), rep["swivel"], rep)
        return self.cache[k]

    def solve_goal(self, goal, pose, swivel=None):
        """Apply `pose` and solve this arm to `goal` (a laid hand is laid along its forearm again); with a
        swivel, only within SWIVEL_NEAR deg of it, preferring it. Returns the report."""
        fr = frames_at(self.ctx, pose)
        wrist, hand, pole = goal.at(fr)
        near = dict(swivels=swivel + np.arange(-SWIVEL_NEAR, SWIVEL_NEAR + 0.1, 3.0), prefer=swivel) \
            if swivel is not None else {}
        normal = goal.normal_at(fr)
        if goal.bone is None:                                # lying still on the ground, exactly as it was laid
            return c.solve_free(self.ctx, self.side, wrist, hand, pole, getattr(goal, "swivel", swivel))
        if normal is None:                                   # limp: the fingers follow the forearm, a little curled
            rep = c.solve_free(self.ctx, self.side, wrist, hand, pole, **near)
            if getattr(goal, "limp", False):
                f = forearm_dir(self.ctx, self.side)
                p = (hand @ KEYS_HAND[self.side].inverted()).col[2].normalized()        # the palm's direction
                p = (p - f * p.dot(f)).normalized()
                along = (f * math.cos(math.radians(12.0)) + p * math.sin(math.radians(12.0))).normalized()
                rep = c.solve_free(self.ctx, self.side, wrist, c.hand_world(KEYS_HAND[self.side], self.side, along, p),
                                   pole, **near)
            return rep
        press_kw = dict(lift=goal.press_out, limit=goal.press_limit, back=goal.press_back, **near)
        rep = relay(self.ctx, self.side, wrist, hand, pole, normal, **press_kw)[2]
        # the body bends under the hand: out along the normal until it rests on the surface again
        if not getattr(goal, "patch", None):
            return rep
        set_digits(self.ctx, self.side, goal.share)
        trunk = trunk_tree(self.ctx, goal.patch)
        (depth, owner), pushed = hand_depth(self.ctx, self.side, normal, trunk), 0.0
        for _ in range(4):
            if depth <= DEPTH_OK or pushed >= PUSH_MAX:
                break
            pushed = min(PUSH_MAX, pushed + depth - 0.5 * DEPTH_OK)
            rep = relay(self.ctx, self.side, wrist + normal * pushed, hand, pole, normal, **press_kw)[2]
            set_digits(self.ctx, self.side, goal.share)
            depth, owner = hand_depth(self.ctx, self.side, normal, trunk)
        return dict(rep, pushed_mm=round(pushed * 1000, 1), depth_mm=round(depth * 1000, 1), depth_in=owner)

    def apply(self, pose, t):
        """`pose` with this arm at donor time t. Returns (pose, digit share, report)."""
        keys = self.keys
        k = 0
        while k + 1 < len(keys) and t > keys[k + 1][0]:
            k += 1
        if t <= keys[0][0] or k + 1 >= len(keys):
            k = 0 if t <= keys[0][0] else len(keys) - 1
            return self._hold(pose, t, k, k)
        fa, ga, _ea = keys[k]
        fb, gb, eb = keys[k + 1]
        if ga is gb:
            return self._hold(pose, t, k, k)
        s = c.smoothstep((t - fa) / (fb - fa)) ** eb
        if ga == "HOLD":
            ra = self.solution(k)[0]
        else:                                                # from where the hold would have the arm now
            self.solve_goal(ga, pose, self.solution(k)[1])
            ra = arm_rots(self.ctx, self.side)
        rb, _sb, _repb = self.solution(k + 1)

        def turned(u):
            out = []
            for qa, qb in zip(ra, rb):
                out.append(qa.slerp(-qb if qa.dot(qb) < 0.0 else qb, u))
            return with_arm(pose, self.side, out)

        def share_at(u):
            return self._share(ga) + (self._share(gb) - self._share(ga)) * u

        out, waited = turned(s), 0.0
        if s > 0.0 and ga != "HOLD" and arm_low(self.ctx, out, self.side, share_at(s)) < b1.CONTACT_Z:
            u = s                                            # it waits above the ground
            while u > 0.0 and arm_low(self.ctx, out, self.side, share_at(u)) < b1.CONTACT_Z:
                u = max(0.0, u - 0.05)
                out = turned(u)
            waited, s = s - u, u
        share = share_at(s)
        if ga == "HOLD":                                     # the fist opens at once as it lets go
            share = self._share(gb) + (1.0 - self._share(gb)) * max(0.0, 1.0 - (t - fa) / RELEASE_OPEN)
        return out, share, {"slerp": round(s, 3), "held_off_ground": round(waited, 3)}

    def _share(self, goal):
        return 1.0 if goal == "HOLD" else goal.share

    def _hold(self, pose, t, k, _k2):
        goal = self.keys[k][1]
        if goal == "HOLD":
            p, rep = self.hold(pose, t)
            b1.apply_pose(self.ctx, p)
            return with_arm(pose, self.side, arm_rots(self.ctx, self.side)), 1.0, rep
        _r, swivel, _rep = self.solution(k)
        rep = self.solve_goal(goal, pose, swivel)
        return with_arm(pose, self.side, arm_rots(self.ctx, self.side)), goal.share, rep


def surface(ctx, inside, outward):
    """The trunk's outer surface over a point inside it: a ray cast back in from 0.6 m out along `outward`, its
    first hit on the rendered trunk (trunk_tree). Returns (point, normal facing out)."""
    d = Vector(outward).normalized()
    hit, normal, _i, _dist = trunk_tree(ctx)[0].ray_cast(Vector(inside) + d * 0.6, -d)
    assert hit is not None, "no body surface on the ray"
    n = normal if normal.dot(d) > 0.0 else -normal
    return hit, n.normalized()


def lateral(ctx, pose):
    """The body's right (world) in `pose`: from the left shoulder to the right."""
    b1.apply_pose(ctx, pose)
    pb, mw = ctx.rig.pose.bones, ctx.rig.matrix_world
    return ((mw @ pb["upperarm_r"].head) - (mw @ pb["upperarm_l"].head)).normalized()


def lying_frame(ctx, pose):
    """(head direction, the body's right, shoulders) of a corpse, flat on the ground."""
    b1.apply_pose(ctx, pose)
    pb, mw = ctx.rig.pose.bones, ctx.rig.matrix_world
    sh = {s: mw @ pb[f"upperarm_{s}"].head for s in "lr"}
    axis = (mw @ pb["neck_01"].head) - (mw @ pb["pelvis"].head)
    head_dir = Vector((axis.x, axis.y, 0.0)).normalized()
    lat = sh["r"] - sh["l"]
    lat = Vector((lat.x, lat.y, 0.0))
    return head_dir, (lat - head_dir * lat.dot(head_dir)).normalized(), sh


# --------------------------------------------------------------------------- props

def icon_drop(m0, fall_dir, drift, spin_dps, dt, n, verts):
    """Armature-space icon matrices for the n phases after the release (game time dt s a phase). Let go, the
    standard falls under gravity turning about its centre of mass (ICON_COM up the pole from the butt): it
    leaves the hand tipping toward fall_dir at spin_dps deg/s, drifting `drift` m that way by the time its butt
    lands; then it topples over its butt like a rod (theta'' = g / l sin theta) until it lies along fall_dir, the
    face that tips toward the fall down; one small bounce; then it lies still. Lying, it rests on its lowest points
    at both ends (`verts`: the standard and the banner's pinned edge, which lies under it), its top end raised as
    much as they differ. Its turn from the held orientation to the lying one follows its tilt. Returns (matrices,
    report)."""
    g, lz = 9.81, ib.ICON["grip_z"]
    com_obj, butt_obj = Vector((0.0, 0.0, ICON_COM - lz)), Vector((0.0, 0.0, -lz))
    q0 = m0.to_quaternion()
    d = Vector((fall_dir[0], fall_dir[1], 0.0)).normalized()
    y0 = q0 @ Vector((0.0, 1.0, 0.0))
    y_land = UP if y0.dot(d) < 0.0 else -UP                    # the face that tips toward the fall lands down
    q_land = Matrix((y_land.cross(d), y_land, d)).transposed().to_quaternion()
    down = -1.0 if y_land.dot(UP) > 0.0 else 1.0               # its own Y toward the ground, lying
    depth, mid = down * verts[:, 1], 0.5 * (verts[:, 2].min() + verts[:, 2].max())
    low_b = int(np.argmax(np.where(verts[:, 2] < mid, depth, -np.inf)))
    low_t = int(np.argmax(np.where(verts[:, 2] >= mid, depth, -np.inf)))
    lift = math.atan2(depth[low_t] - depth[low_b], verts[low_t, 2] - verts[low_b, 2])
    q_land = q_land @ Quaternion((1.0, 0.0, 0.0), down * lift)
    if q0.dot(q_land) < 0.0:
        q_land = -q_land
    th_start = (q0 @ Vector((0.0, 0.0, 1.0))).angle(UP)
    ground = b1.GROUND_Z + 0.026                                 # the ferrule's radius
    w0 = math.radians(spin_dps)
    c0 = m0 @ com_obj

    def orient(th):
        f = (th - th_start) / (math.pi / 2 - th_start) if th_start < math.pi / 2 - 1e-6 else 1.0
        return q0.slerp(q_land, min(1.0, max(0.0, f)))

    def free(t, v):
        """(orientation, centre of mass) t s after the release, drifting v m/s along d."""
        return orient(th_start + w0 * t), c0 + d * v * t - UP * 0.5 * g * t * t

    t_hit = 0.0                                                  # when the butt meets the ground
    while t_hit < 2.0:
        q, com = free(t_hit, 0.0)
        if com.z + (q @ (butt_obj - com_obj)).z <= ground:
            break
        t_hit += 0.001
    v = drift / max(t_hit, 1e-3)
    q_hit, com_hit = free(t_hit, v)
    b_hit = com_hit + q_hit @ (butt_obj - com_obj)
    b_hit.z = ground
    th_hit = th_start + w0 * t_hit
    ts, ths, th, w, t, step = [0.0], [th_hit], th_hit, w0, 0.0, 0.0005
    while th < math.pi / 2:
        w += g / ICON_ROD_M * math.sin(th) * step
        th += w * step
        t += step
        ts.append(t)
        ths.append(min(th, math.pi / 2))
    t_topple, bounce_t = t, 0.2
    mats, stages = [], []
    for k in range(1, n + 1):
        tk = k * dt
        if tk <= t_hit:
            q, com = free(tk, v)
            m, stage = Matrix.Translation(com) @ q.to_matrix().to_4x4() @ Matrix.Translation(-com_obj), "fall"
        else:
            if tk <= t_hit + t_topple:
                ang, stage = float(np.interp(tk - t_hit, ts, ths)), "topple"
            elif tk <= t_hit + t_topple + bounce_t:
                u = (tk - t_hit - t_topple) / bounce_t
                ang, stage = math.pi / 2 - math.radians(ICON_BOUNCE_DEG) * math.sin(math.pi * u), "bounce"
            else:
                ang, stage = math.pi / 2, "still"
            m = Matrix.Translation(b_hit) @ orient(ang).to_matrix().to_4x4() @ Matrix.Translation(-butt_obj)
        mats.append(b2.settle(verts, m, exact=stage == "still"))
        stages.append(stage)
    return mats, {"butt_lands_s": round(t_hit, 3), "tilt_at_landing_deg": round(math.degrees(th_hit), 1),
                  "topple_s": round(t_topple, 3), "stages": stages,
                  "lands_face_up": "back (+Y)" if y_land.z > 0 else "front (-Y)",
                  "lying_top_raised_deg": round(math.degrees(lift), 2)}


def prop_mesh(objs):
    """Object-space vertices and triangles of objects sharing one frame (the sword and its scabbard)."""
    cos, tris, base = [], [], 0
    for o in objs:
        me = o.data
        me.calc_loop_triangles()
        co = np.array([list(v.co) for v in me.vertices])
        cos.append(co)
        tris.append(np.array([list(t.vertices) for t in me.loop_triangles]) + base)
        base += len(co)
    return np.vstack(cos), np.vstack(tris)


def scabbard_path(ctx, poses, rigid, mesh, hook):
    """The sheathed spathion hanging from its mouth (SCABBARD_PIVOT up the sword's axis), turned about the mouth
    in the pelvis's frame, so it rides his hip smoothly: as he sinks (the pelvis from 0.80 to 0.55 m) its
    chape splays out from the leg by SCABBARD_OUT["crouch"]; as the pelvis comes down to the ground
    (SWING_PELVIS_Z) it swings out to SCABBARD_OUT["lie"] and levels to lie on the ground beside his left leg,
    a flat side down. Where the ground is in the way the chape tilts back, just enough. Contacts with his legs,
    arms and body are counted beyond SCABBARD_CLEAR m from the mouth (the mouth itself rides the belt, against
    the tunic). `rigid`: pelvis-carried armature-space matrices; `hook(i)` places pose i's digits and props.
    Returns (matrices, report)."""
    co, tris = mesh
    pivot_obj = Vector((0.0, 0.0, SCABBARD_PIVOT))
    mw = ctx.rig.matrix_world
    pb = ctx.rig.pose.bones
    pel, heights = [], []
    for p in poses:
        b1.apply_pose(ctx, p)
        pel.append(pb["pelvis"].matrix.copy())
        heights.append(round((mw @ pb["pelvis"].head).z - b1.GROUND_Z, 3))
    rel = pel[0].inverted() @ rigid[0]                      # the scabbard in the pelvis's frame
    pv = rel @ pivot_obj
    r0 = pel[0].to_3x3().normalized().inverted()
    back_ax = (r0 @ Vector((1.0, 0.0, 0.0))).normalized()   # + tilts the chape back (the unit's left axis)
    out_ax = (r0 @ Vector((0.0, -1.0, 0.0))).normalized()   # + swings the chape out to his left (forward axis)

    def place(i, back, out, roll):
        swing = Matrix.Rotation(math.radians(out), 4, out_ax) @ Matrix.Rotation(math.radians(back), 4, back_ax)
        spin = Matrix.Translation(pivot_obj) @ Matrix.Rotation(math.radians(roll), 4, "Z") @ \
            Matrix.Translation(-pivot_obj)
        return pel[i] @ Matrix.Translation(pv) @ swing @ Matrix.Translation(-pv) @ rel @ spin

    chape = co[:, 2] > 0.45                                  # the scabbard's lower half

    def low(m, part=None):
        p = co if part is None else co[part]
        return float((p @ np.array(m.to_3x3()).T + np.array(m.translation))[:, 2].min())

    # the corpse: swung out, rolled flat side down, tilted until its chape (not its hilt) rests on the ground
    last = len(poses) - 1
    out_lie, roll, back = SCABBARD_OUT["lie"], 0.0, 0.0
    for _ in range(3):
        rolls = np.arange(-90.0, 90.1, 2.0)
        roll = float(rolls[int(np.argmax([abs(place(last, back, out_lie, r).to_3x3().col[0].normalized().z)
                                          for r in rolls]))])
        tilts = np.arange(-80.0, 80.1, 0.5)
        gap = np.array([low(place(last, a, out_lie, roll), chape) - (b1.CONTACT_Z + 0.002) for a in tilts])
        ok = [k for k in range(len(tilts)) if gap[k] >= 0.0 and low(place(last, tilts[k], out_lie, roll)) >= b1.CONTACT_Z]
        back = float(tilts[min(ok, key=lambda k: gap[k])]) if ok else 0.0
    back_lie, roll_lie = back, roll

    def lifted(i, back, out, roll, step):
        """Off the ground: first the chape splays further out (up to 85 deg), then it tilts (either way)."""
        while low(place(i, back, out, roll)) < b1.CONTACT_Z and out < 85.0:
            out += step
        for e in np.arange(0.0, 80.0 + step, step):
            for sgn in (1.0, -1.0):
                if low(place(i, back + sgn * e, out, roll)) >= b1.CONTACT_Z:
                    return back + sgn * e, out
        return back, out

    hi, lo = SWING_PELVIS_Z
    mats, backs, outs, rolls, hits = [], [], [], [], []
    far = np.array([t for t in tris if (co[t][:, 2] > SCABBARD_PIVOT + SCABBARD_CLEAR).all()])
    for i in range(len(poses)):
        z = heights[i]
        s = c.smoothstep((hi - z) / (hi - lo)) if i < last else 1.0
        crouch = SCABBARD_OUT["crouch"] * c.smoothstep((0.80 - z) / 0.25)
        rolls.append(roll_lie * s)
        b, o = lifted(i, back_lie * s, crouch + (out_lie - crouch) * s, rolls[i], 1.0)
        backs.append(b)
        outs.append(o)
    backs = list(c.smooth_series(backs, 0.8, angle=False))
    outs = list(c.smooth_series(outs, 0.8, angle=False))
    for i, pose in enumerate(poses):
        backs[i], outs[i] = lifted(i, backs[i], outs[i], rolls[i], 0.5)   # the smoothing must not dip it
        m = place(i, backs[i], outs[i], rolls[i])
        b1.apply_pose(ctx, pose)
        hook(i)
        w_co = (co @ np.array((mw @ m).to_3x3()).T + np.array((mw @ m).translation))
        tree = BVHTree.FromPolygons(w_co.tolist(), far.tolist(), all_triangles=True)
        n = 0
        for o in ctx.skinned:
            if o.name in SCABBARD_AVOID and not o.hide_render:
                wco, wtris = b1.ac.world_mesh(o)
                n += len(tree.overlap(BVHTree.FromPolygons(wco.tolist(), wtris.tolist(), all_triangles=True)))
        mats.append(m)
        hits.append(n)
    return mats, {"pelvis_height_m": heights, "back_deg": [round(float(v), 1) for v in backs],
                  "out_deg": [round(float(v), 1) for v in outs], "roll_lie_deg": round(roll_lie, 1),
                  "back_lie_deg": round(back_lie, 1), "far_contacts": hits}


def make_arrow(ctx, pose):
    """b2_death.make_arrow (the B2 arrow: 14 mm thick, 0.70 m, 0.12 m of it in the body), aimed into the
    brass coat over his right breast, named IB_Arrow; it rides the coat where it went in (a surface patch, as
    the hand laid under it does), not a bone. Returns (arrow, its patch frame's key, its matrix in that frame,
    report)."""
    b1.apply_pose(ctx, pose)
    chest = ctx.rig.matrix_world @ ctx.rig.pose.bones["spine_03"].head
    right, up = d2.ARROW["ray_from_chest"]
    hit, normal = surface(ctx, chest + Vector((-right, 0.0, up)), Vector((0.0, -1.0, 0.0)))
    out = uvec(fwd=ARROW_OUT[0], right=ARROW_OUT[1], up=ARROW_OUT[2]).normalized()
    tip = hit - out * d2.ARROW["embed"]
    bm = bmesh.new()
    r, length, ring = d2.ARROW["radius"], d2.ARROW["length"], 6
    bottom = [bm.verts.new((r * math.cos(2 * math.pi * j / ring), r * math.sin(2 * math.pi * j / ring), 0.0))
              for j in range(ring)]
    top = [bm.verts.new((v.co.x, v.co.y, length)) for v in bottom]
    for j in range(ring):
        bm.faces.new((bottom[j], bottom[(j + 1) % ring], top[(j + 1) % ring], top[j]))
    bm.faces.new(list(reversed(bottom)))
    bm.faces.new(top)
    shaft_faces = len(bm.faces)
    vane_len, vane_h = d2.ARROW["vane"]
    for j in range(3):
        a = 2 * math.pi * j / 3
        dv = Vector((math.cos(a), math.sin(a), 0.0))
        z0, z1 = length - 0.02 - vane_len, length - 0.02
        bm.faces.new([bm.verts.new(dv * r + Vector((0, 0, z0))), bm.verts.new(dv * r + Vector((0, 0, z1))),
                      bm.verts.new(dv * (r + vane_h) + Vector((0, 0, z1 - 0.02))),
                      bm.verts.new(dv * (r + vane_h) + Vector((0, 0, z0 + 0.03)))])
    mesh = bpy.data.meshes.new("IB_Arrow")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(d2.material("B2_Arrow_Shaft", (0.52, 0.38, 0.22, 1.0)))
    mesh.materials.append(d2.material("B2_Arrow_Fletching", (0.86, 0.85, 0.80, 1.0)))
    for f in mesh.polygons:
        f.material_index = 0 if f.index < shaft_faces else 1
    arrow = bpy.data.objects.new("IB_Arrow", mesh)
    ctx.scene.collection.objects.link(arrow)
    arrow.parent, arrow.parent_type, arrow.parent_bone = ctx.rig, "BONE", "spine_03"
    bpy.context.view_layer.update()
    arrow.matrix_world = Matrix.Translation(tip) @ Vector((0.0, 0.0, 1.0)).rotation_difference(out).to_matrix().to_4x4()
    bpy.context.view_layer.update()
    ctx.meshes.append(arrow)
    key = f"patch:{len(PATCHES)}"
    fr = frames_at(ctx, pose)
    PATCHES[key] = (patch_near(ctx, hit, 0.08), "spine_03", fr["spine_03"].to_3x3().normalized().inverted() @ normal)
    return arrow, key, fr[key].inverted() @ arrow.matrix_world, {
        "entry_point_m": [round(v, 3) for v in hit], "out_dir": [round(v, 3) for v in out],
        "thickness_mm": round(2000 * r, 1), "length_m": length, "visible_length_m": round(length - d2.ARROW["embed"], 3)}


def make_blood(ctx, pose, bone="spine_02"):
    """b2_death's flat blood pool, built round its own centre so it can spread (scale) from phase 19."""
    b1.apply_pose(ctx, pose)
    centre = ctx.rig.pose.bones[bone].head.copy()
    rng = np.random.default_rng(d2.BLOOD["seed"])
    n = 28
    lo, hi = d2.BLOOD["radius"]
    radii = lo + (hi - lo) * (0.5 + 0.5 * np.sin(np.linspace(0, 2 * np.pi, n, endpoint=False) * 3 + 0.7))
    radii = radii * (0.85 + 0.3 * rng.random(n))
    radii = np.convolve(np.concatenate([radii[-2:], radii, radii[:2]]), np.ones(5) / 5, mode="valid")
    bm = bmesh.new()
    bm.faces.new([bm.verts.new((radii[j] * math.cos(2 * math.pi * j / n), radii[j] * math.sin(2 * math.pi * j / n), 0.0))
                  for j in range(n)])
    mesh = bpy.data.meshes.new("IB_Blood")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(d2.material("B2_Blood", d2.BLOOD["colour"]))
    obj = bpy.data.objects.new("IB_Blood", mesh)
    ctx.scene.collection.objects.link(obj)
    obj.parent = ctx.rig
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.hide_render = True
    ctx.meshes.append(obj)
    base = Matrix.Translation((centre.x, centre.y, b1.GROUND_Z + 0.0015))
    mats = [base @ Matrix.Diagonal((BLOOD_GROWTH.get(p, 1e-3),) * 2 + (1.0, 1.0)) for p in range(1, PHASES + 1)]
    visible = [p in BLOOD_GROWTH for p in range(1, PHASES + 1)]
    return obj, mats, visible, {"centre_m": [round(centre.x, 3), round(centre.y, 3)],
                                "radius_m": [round(float(radii.min()), 3), round(float(radii.max()), 3)],
                                "growth": {str(k): v for k, v in BLOOD_GROWTH.items()}}


# --------------------------------------------------------------------------- one death

def build(ctx, refs, kit, kind, bodies):
    spec = KINDS[kind]
    motion = spec["motion"]
    if motion not in bodies:
        clav = {n: kit["idle_p1"][n] for n in ("clavicle_l", "clavicle_r")}
        bodies[motion] = (body_back if motion == "back" else body_forward)(ctx, refs, clav)
    seq, info = bodies[motion]
    last = len(seq) - 1
    release = BACK["release"] if motion == "back" else FWD["release"]
    pb, mw = ctx.rig.pose.bones, ctx.rig.matrix_world
    fwd, left, up = FRONT, -RIGHT, UP

    def body_at(t):
        """The body at donor time t; between two frames set on the ground again (grounded)."""
        pose = b1.interp(seq, t)
        return pose if abs(t - round(t)) < 1e-6 else grounded(ctx, pose)[0]

    # the idle's hanging right hand (the left, let go of the icon, goes to his belly: a hand hanging at his left
    # side would sit in the sword's hilt)
    hang = kit["hang"]
    f0 = frames_at(ctx, seq[0])

    # goals on the body, laid on its surface where the hand gets there: the chest wound, the belly (riding the
    # bone under it, backed off until the hand only touches the tunic)
    arrow = arrow_info = None
    goals, reps = {}, {}

    def elbows(b_side, b_up, b_fwd):
        """The elbow preferences tried for a hand on the body: down and back, down and out, out and forward."""
        return [{"name": "elbow down-back", "pole_w": (b_side - b_up * 0.6 - b_fwd * 0.4).normalized()},
                {"name": "elbow down-out", "pole_w": (b_side * 0.7 - b_up).normalized()},
                {"name": "elbow out-forward", "pole_w": (b_side + b_fwd * 0.3 - b_up * 0.4).normalized()}]

    def belly_goal(side, at, rise, across):
        """The hand pressed on his belly `rise` m above spine_01 and `across` m to its own side, laid where the
        body is at donor frame `at`, riding spine_01, with the elbow that leaves the straightest wrist."""
        fr_at = frames_at(ctx, seq[at])
        turn = fr_at["spine_01"].to_3x3().normalized() @ f0["spine_01"].to_3x3().normalized().inverted()
        b_fwd, b_up = (turn @ fwd).normalized(), (turn @ up).normalized()
        b_side = b_up.cross(b_fwd).normalized() * (1.0 if side == "l" else -1.0)
        spot, n = surface(ctx, (mw @ pb["spine_01"].head) + b_up * rise + b_side * across, b_fwd)
        return best_goal(ctx, seq[at], side, "spine_01", spot + n * STANDOFF, elbows(b_side, b_up, b_fwd),
                         normal_w=n, clear_of="trunk")

    def chest_goal(side, at, lateral=0.07, down=0.035):
        """The hand pressed on his breast (`lateral` m to its side, `down` m under spine_03), riding the coat
        there."""
        b_side = left if side == "l" else -left
        spot, n = surface(ctx, frames_at(ctx, seq[at])["spine_03"].translation + b_side * lateral - up * down, fwd)
        return best_goal(ctx, seq[at], side, "spine_03", spot + n * STANDOFF, elbows(b_side, up, fwd), normal_w=n,
                         clear_of="trunk")

    if spec["arrow"]:
        arrow, arrow_key, arrow_rel, arrow_info = make_arrow(ctx, seq[0])
    # arrow: the right on the wound, the left on his belly; struck: mirrored (the right on his belly, the left
    # on his breast); doubled: both on his belly, the left above the right
    if motion == "back":
        chest_side = "r" if spec["arrow"] else "l"
        belly_side = "l" if chest_side == "r" else "r"
        goals[chest_side], reps[f"chest_{chest_side}"] = (chest_goal("r", 0, 0.06, 0.06) if spec["arrow"] else
                                                          chest_goal("l", release + 4))   # the arrow's: under it
        goals[belly_side], reps[f"belly_{belly_side}"] = belly_goal(
            belly_side, 6 if belly_side == "r" else release + 4,
            *((0.05, 0.11) if spec["arrow"] else (0.08, 0.10)))    # low, clear of the hand under the arrow
    else:
        goals["r"], reps["belly_r"] = belly_goal("r", 8, 0.07, 0.07)
        goals["r2"], reps["belly_r2"] = belly_goal("r", 17, 0.07, 0.07)        # the same spot, doubled further
        goals["l"], reps["belly_l"] = belly_goal("l", 8, 0.23, 0.07)            # above and beside it

    def off(goal, frame, out, side_m, side, up_m=0.0, limp=True, elbow_out=False):
        """A copy of a goal on the body, its wrist `out` m off the surface, side_m m to its side and up_m m up
        (the body's up), measured on donor frame `frame`; limp (its fingers following the forearm) or keeping
        the pressed hand's turn; with elbow_out the elbow prefers to go out to that side, a little off the body."""
        fr_ = frames_at(ctx, seq[frame])
        lat = lateral(ctx, seq[frame]) * (1.0 if side == "r" else -1.0)
        body_up = (fr_["spine_03"].translation - fr_["pelvis"].translation).normalized()
        normal = goal.normal_at(fr_)
        goal = goal.moved(fr_, normal * out + lat * side_m + body_up * up_m, RELAXED)
        goal.limp = limp
        if elbow_out:
            goal.pole = fr_[goal.bone].to_3x3().normalized().inverted() @ (lat + normal * 0.3).normalized()
        return goal

    def on_ground(pose, side, point, out_dir):
        """A hand on the ground by the corpse: palm down, palm up or on its side (the palm to the body), with the
        elbow on the ground; whichever leaves the straightest wrist."""
        common = dict(clear_of="ground", pole_weight=1.0, press_limit=90.0)
        return best_goal(ctx, pose, side, None, point, [
            {"name": "palm down", "normal_w": UP, "share": ON_BODY},
            {"name": "palm up", "normal_w": UP, "back_down": True, "share": RELAXED},
            {"name": "on its side", "palm_w": -out_dir, "point_is_palm": False, "share": RELAXED}],
            pole_w=(out_dir - UP * 0.5).normalized(), **common)

    # the icon while held: the idle's hold riding the chest, the elbow's preference with it
    grip_local = kit["idle_chest"].inverted() @ kit["idle_icon_world"]
    pole_local = kit["idle_chest"].to_3x3().normalized().inverted() @ ib.POLE_L

    def grip(frames):
        return frames["spine_03"] @ grip_local, (frames["spine_03"].to_3x3().normalized() @ pole_local).normalized()

    first_held = []
    for f in range(release + 1):
        g, pole = grip(frames_at(ctx, seq[f]))
        best = b2.shaft_hand(ctx, "l", g, pole, rolls=range(-180, 180, 10), swivels=range(-180, 180, 6),
                             pole_weight=0.3, limit=b2.WRIST_LIMIT - 0.5)
        first_held.append((float(best["roll"]), float(best["swivel"])))
    held_roll = c.smooth_series([r for r, _s in first_held], 1.0)
    held_swivel = c.smooth_series([s for _r, s in first_held], 1.0)

    def hold_left(pose, t):
        """`pose` with the left fist on the icon at donor time t (<= release). Returns (pose, report)."""
        g, pole = grip(frames_at(ctx, pose))
        roll = float(np.interp(t, range(release + 1), held_roll))
        swivel = float(np.interp(t, range(release + 1), held_swivel))
        p, rep = ib.left_fixed(ctx, pose, g, roll, swivel, pole)
        return p, dict(rep, grip=g)

    # the keys: (donor frame, goal, ease exponent). A hand reaches (REACH_OFF off the body) before it presses
    # on it, and comes off it (LIFT_OFF) before it goes anywhere else.
    if motion == "back":
        # on his back: the hands come off the belly as he topples and are held there, riding the chest, while
        # he goes down; once he lies still they flop onto the ground beside him
        head_dir, lat, sh = lying_frame(ctx, seq[-1])
        ground = {}
        for s in "lr":
            o = lat if s == "r" else -lat
            point = sh[s] - head_dir * 0.40 + o * 0.19
            point.z = b1.GROUND_Z + 0.03
            ground[s], reps[f"ground_{s}"] = on_ground(seq[-1], s, point, o)
        # the hands stay pressed on him as he goes down; once he lands they come off, out to his sides and down
        def flop(s):
            return [(31, goals[s], 1.0), (34, off(goals[s], 34, LIFT_OFF, 0.04, s, limp=False, elbow_out=True), 1.0),
                    (37, off(goals[s], 37, 0.10, 0.16, s, elbow_out=True), 1.0), (41, ground[s], 1.0),
                    (last, ground[s], 1.0)]
        keys_l = [(release, "HOLD", 1.0), (release + 2, off(goals["l"], release + 2, REACH_OFF, 0.0, "l", limp=False),
                                            1.0), (release + 4, goals["l"], 1.0)] + flop("l")
        if spec["arrow"]:
            keys_r = [(0, hang, 1.0), (1, hang, 1.0), (6, goals["r"], 1.0), (last, goals["r"], 1.0)]
        else:
            keys_r = [(0, hang, 1.0), (1, hang, 1.0), (3, off(goals["r"], 3, REACH_OFF, 0.0, "r", limp=False), 1.0),
                      (6, goals["r"], 1.0)] + flop("r")
    else:
        # face down: the hands leave the belly out to his sides as he topples and land beside his chest and head
        b1.apply_pose(ctx, seq[-1])
        prone = {}
        for s, (fw, rt, _u) in d3.PRONE_HANDS.items():
            o = RIGHT if s == "r" else -RIGHT
            point = mw @ pb[f"upperarm_{s}"].head + uvec(fwd=fw, right=rt)
            point.z = b1.GROUND_Z + 0.03
            prone[s], reps[f"prone_{s}"] = on_ground(seq[-1], s, point, o)
        t0, t1 = FWD["topple"]
        last_on = {"l": goals["l"], "r": goals["r2"]}
        lift = {s: off(last_on[s], t0 + 2, 0.06, 0.15, s, 0.08, limp=False, elbow_out=True) for s in "lr"}
        # out in front of him and to his sides, toward the ground he is falling onto, to break the fall
        spread = {s: off(last_on[s], t0 + 6, 0.18, 0.12, s, -0.05, elbow_out=True) for s in "lr"}
        keys_l = [(release, "HOLD", 1.0),
                  (release + 2, off(goals["l"], release + 2, REACH_OFF, 0.0, "l", limp=False), 1.0),
                  (release + 4, goals["l"], 1.0), (t0 - 1, goals["l"], 1.0), (t0 + 2, lift["l"], 1.0),
                  (t0 + 6, spread["l"], 1.0), (t1, prone["l"], 1.2), (last, prone["l"], 1.0)]
        keys_r = [(0, hang, 1.0), (1, hang, 1.0), (3, off(goals["r"], 3, REACH_OFF, 0.0, "r", limp=False), 1.0),
                  (5, goals["r"], 1.0), (12, goals["r"], 1.0), (16, goals["r2"], 1.0), (t0 - 1, goals["r2"], 1.0),
                  (t0 + 2, lift["r"], 1.0), (t0 + 6, spread["r"], 1.0), (t1, prone["r"], 1.2), (last, prone["r"], 1.0)]
    tracks = {"l": ArmTrack(ctx, "l", [(0, "HOLD", 1.0)] + keys_l, body_at, hold_left),
              "r": ArmTrack(ctx, "r", keys_r, body_at)}

    def arms_at(pose, t):
        out, shares, rep = pose, {}, {}
        for s in "lr":
            out, shares[s], rep[s] = tracks[s].apply(out, t)
        return out, shares, rep

    # every donor frame with its arms, then 24 phases by motion, the arms placed on each
    armed = [arms_at(seq[f], f)[0] for f in range(last + 1)]
    picks, travel = b1.pick_by_motion(ctx, armed, PHASES, start=0, end=last, time_weight=TIME_WEIGHT)
    phases, reports, digits, held = [], [], [], []
    for t in picks:
        p, shares, rep = arms_at(body_at(t), t)
        phases.append(p)
        reports.append(rep)
        held.append(t <= release)
        d = {}
        for s in "lr":
            d.update(c.hand_digits(s, shares[s]))
        digits.append(d)
    n_held = sum(held)
    assert all(held[:n_held]) and 0 < n_held < PHASES

    # the props per phase
    inv = mw.inverted()
    icon, sword, scabbard = kit["icon"], kit["sword"], kit["scabbard"]
    icon_m = [inv @ reports[i]["l"]["grip"] for i in range(n_held)]
    fall_dir, drift, nudge = ICON_FALL[motion]
    drop, drop_info = icon_drop(icon_m[-1], uvec(fwd=fall_dir[0], right=fall_dir[1]), drift, nudge,
                                spec["updates"] / 40.0, PHASES - n_held, kit["icon_verts"])
    icon_m += drop
    rigid = []
    for p in phases:
        b1.apply_pose(ctx, p)
        rigid.append(inv @ sword.matrix_world)
    blood, blood_m, blood_vis, blood_info = make_blood(ctx, phases[-1])
    mats = {icon: icon_m, blood: blood_m}
    visible = {blood: blood_vis}
    arrow_m = None
    if arrow is not None:
        arrow_m = []
        for p in phases:
            arrow_m.append(inv @ frames_at(ctx, p)[arrow_key] @ arrow_rel)
        mats[arrow] = arrow_m
        visible[arrow] = [True] * PHASES
    placing = c.Hook(ctx, dict(mats), dict(visible), digits)
    sword_m, scab_info = scabbard_path(ctx, phases, rigid, kit["sword_mesh"], placing)
    placing.restore(hide=[o for o in (blood, arrow) if o is not None])
    mats[sword] = sword_m
    mats[scabbard] = sword_m
    hook = c.Hook(ctx, mats, visible, digits)

    # the checks, per phase
    arms, masks = ARM_MASKS[0]
    group = {g.index: g.name for g in arms.vertex_groups}
    heavy = [group.get(max(v.groups, key=lambda e: e.weight).group, "") if len(v.groups) else ""
             for v in arms.data.vertices]
    def arm_contacts(obj, aco, atris, skip=()):
        """Triangle pairs where obj meets the arms mesh, per bone (each arm triangle's first corner's)."""
        oco, otris = b1.ac.world_mesh(obj)
        out = {}
        for _a, k in BVHTree.FromPolygons(oco.tolist(), otris.tolist(), all_triangles=True).overlap(
                BVHTree.FromPolygons(aco.tolist(), atris.tolist(), all_triangles=True)):
            bone = heavy[int(atris[k][0])]
            if bone not in skip:
                out[bone] = out.get(bone, 0) + 1
        return out

    per = []
    for i, p in enumerate(phases):
        b1.apply_pose(ctx, p)
        hook(i)
        row = {"t": round(picks[i], 2)}
        aco, atris = b1.ac.world_mesh(arms)
        touch = ib.overlaps(ctx, icon, skip=(arms.name,))
        held_hand = {h for h in set(heavy) if h.endswith("_l") and (h.startswith("hand") or h.split("_")[0] in
                                                                    c.FINGERS)} if held[i] else set()
        if n := arm_contacts(icon, aco, atris, skip=held_hand):
            touch["arms"] = n
        row["icon_body"] = touch
        row["icon_low_mm"] = round((b2.lowest(kit["icon_verts"], icon_m[i]) - b1.GROUND_Z) * 1000, 1)
        row["sword_body"] = {f"{o.name}|{k}": v for o in (sword, scabbard) for k, v in ib.overlaps(ctx, o).items()}
        row["sword_low_mm"] = round((b2.lowest(kit["sword_mesh"][0], sword_m[i]) - b1.GROUND_Z) * 1000, 1)
        row["icon_sword"] = b2.overlap_count(icon, sword) + b2.overlap_count(icon, scabbard)
        hand_trees = [BVHTree.FromPolygons(aco.tolist(), atris[masks[f"hand_{s}"][atris].all(axis=1)].tolist(),
                                           all_triangles=True) for s in "lr"]
        row["hands_in_body"] = {}
        for name, co, t in trunk_parts(ctx):
            part = BVHTree.FromPolygons(co.tolist(), t.tolist(), all_triangles=True)
            for k, s in enumerate("lr"):
                if n := len(part.overlap(hand_trees[k])):
                    row["hands_in_body"][f"{s}|{name}"] = n
        row["hand_depth_mm"] = {s: reports[i][s].get("depth_mm") for s in "lr"}
        row["hand_pushed_mm"] = {s: reports[i][s].get("pushed_mm") for s in "lr"}
        row["hand_depth_in"] = {s: reports[i][s].get("depth_in") for s in "lr"}
        row["coat"] = ib.coat_checks(ctx, (arms, masks))
        row["hands_touch"] = len(hand_trees[0].overlap(hand_trees[1]))
        if arrow is not None:
            row["arrow_arms"] = arm_contacts(arrow, aco, atris)
            row["arrow_props"] = b2.overlap_count(arrow, icon) + b2.overlap_count(arrow, scabbard)
        row["lowest_mm"] = round((float(b1._solid_points(ctx)[:, 2].min()) - b1.GROUND_Z) * 1000, 1)   # this digits
        arm_z = b1.ac.world_mesh(arms)[0][:, 2]
        row["arm_low_mm"] = round((float(arm_z.min()) - b1.GROUND_Z) * 1000, 1)
        if row["arm_low_mm"] < 1.0:
            row["arm_low_bone"] = heavy[int(np.argmin(arm_z))]
        pelvis = mw @ pb["pelvis"].head
        row["hands_from_pelvis_m"] = round(max((mw @ pb[f"hand_{s}"].head - pelvis).length for s in "lr"), 2)
        row["wrist_deg"] = {s: reports[i][s].get("wrist_deg") for s in "lr"}
        per.append(row)
    hook.restore(hide=[o for o in (blood, arrow) if o is not None])
    steps = ib.joint_steps(ctx, phases, cyclic=False)
    checks = {"floor": info["floor"], "motion_m": round(travel, 3), "phase_source_frames": [round(t, 2) for t in picks],
              "icon_held_phases": n_held, "icon_drop": drop_info, "scabbard": scab_info, "blood": blood_info,
              "arrow": arrow_info, "joint_step_px": steps, "goals": reps,
              "held_left_grip": {k: max(reports[i]["l"][k] for i in range(n_held)) for k in ("wrist_deg", "knuckle_deg",
                                                                                            "miss_mm")},
              "per_phase": per, **{k: v for k, v in info.items() if k not in ("source", "floor")}}
    print(f"## {kind} floor", info["floor"], "## icon held", n_held, "## drop",
          {k: v for k, v in drop_info.items() if k != "stages"}, drop_info["stages"])
    print(f"## {kind} steps", steps)
    print(f"## {kind} goals", reps)
    print(f"## {kind} held grip", checks["held_left_grip"], "## scabbard", scab_info)
    for i, r in enumerate(per):
        print(f"## {kind} phase {i + 1}", {k: v for k, v in r.items() if v not in (None, {}, 0)})
    return {"phases": phases, "picks": picks, "digits": digits, "mats": mats, "visible": visible, "arrow": arrow,
            "blood": blood, "checks": checks, "source": info["source"], "icon_m": icon_m, "sword_m": sword_m,
            "arrow_m": arrow_m, "blood_m": blood_m, "blood_vis": blood_vis, "n_held": n_held}


# --------------------------------------------------------------------------- main

def main():
    ctx = b1.Ctx()
    assert ctx.uniform and Path(bpy.data.filepath).name == ib.OUTFIT.name, f"open {ib.OUTFIT}"
    ctx.solid_objects = [o for o in ctx.solid_objects if not o.hide_render]   # the hidden helmet and cuirass out
    refs = b1.references(ctx)
    body = vc.Body(ctx, refs)
    grip_check = ib.setup(ctx)
    b1.apply_pose(ctx, body.base)
    sword, scabbard = ib.attach_sword(ctx)
    icon = ib.build_icon(ctx)

    # the idle's phase 1: where every death starts (its hanging right arm, its icon)
    idle = json.loads(IDLE_JSON.read_text(encoding="utf-8"))
    ia = idle["actions"]["Icon_Bearer_Idle_Phases"]
    idle_p1 = {n: (Quaternion(ia["rotation_quaternion"][n][0]),
                   Vector(ia["location"][n][0]) if n in ia["location"] else Vector()) for n in b1.BODY}
    frames = frames_at(ctx, idle_p1)
    mw, pb = ctx.rig.matrix_world, ctx.rig.pose.bones
    KEYS_HAND.update({s: c.hand_key(ctx, s) for s in "lr"})
    c.FLAT.update({s: c.flat_digits(ctx, s) for s in "lr"})
    b1.apply_pose(ctx, idle_p1)
    ARM_MASKS.append(vc.hand_masks(ctx))
    TRUNK_KEEP.update(trunk_masks(ctx))
    print("## trunk a hand may lie on (vertices kept)", {k: f"{int(v.sum())}/{len(v)}" for k, v in TRUNK_KEEP.items()})
    HAND_OFF[0] = 0.6 * ((mw @ pb["middle_01_r"].head) - (mw @ pb["hand_r"].head)).length
    sh, el, wr = (mw @ pb[f"{n}_r"].head for n in ("upperarm", "lowerarm", "hand"))
    line = (wr - sh).normalized()
    hang = Target.of(frames, "spine_03", wr, (mw @ pb["hand_r"].matrix).to_3x3().normalized(),
                     ((el - sh) - line * (el - sh).dot(line)).normalized(), RELAXED)
    rest, _uv, pin, _faces = ib.banner_lattice()
    kit = {"icon": icon, "sword": sword, "scabbard": scabbard, "hang": hang, "idle_p1": idle_p1,
           "idle_chest": frames["spine_03"],
           "idle_icon_world": mw @ Matrix(ia["props_armature_space"]["icon"][0]),
           # the standard's rigid points: its own mesh and the banner's pinned edge, which it lies on when it falls
           "icon_verts": np.vstack([b2.local_verts(icon), rest[pin]]), "sword_mesh": prop_mesh((sword, scabbard)),
           "idle_banner": ib.banner_row(ia, 0)}
    assert kit["idle_banner"] is not None, "data/idle.json has no banner: build the idle first"

    if RENDER_ONLY:                          # the poses and props as saved; the banner run and the data saved again
        publish(ctx, kit, saved_results(ctx, kit), grip_check)
        return
    results, bodies = {}, {}
    j_idle = b1.joints(ctx, idle_p1)
    for kind in ONLY:
        r = build(ctx, refs, kit, kind, bodies)
        r["checks"]["idle_gap_px"] = round(float(np.linalg.norm(b1.joints(ctx, r["phases"][0]) - j_idle, axis=1).max())
                                           * vc.PPM_GAME, 1)
        print(f"## {kind} gap to the idle's phase 1 (key joints, game px)", r["checks"]["idle_gap_px"])
        results[kind] = r
    if not QUICK:
        publish(ctx, kit, results, grip_check)


def saved_results(ctx, kit):
    """build()'s results for publish, read back from data/deaths.json (the poses, digits, props and blood pool
    per phase, and the checks) instead of solved, with the arrow and the blood pools built again (their meshes
    do not depend on the pose; every phase places them from the data)."""
    d = json.loads((c.DATA / f"{STATE}.json").read_text(encoding="utf-8"))
    results = {}
    for kind in ONLY:
        a = d["actions"][KINDS[kind]["action"]]
        rot, loc = a["rotation_quaternion"], a["location"]
        phases = [{n: (Quaternion(rot[n][k]), Vector(loc[n][k]) if n in loc else Vector()) for n in b1.BODY}
                  for k in range(PHASES)]
        dig = a["digit_pose_by_frame_wxyz"]
        digits = [{n: Quaternion(dig[n][k]) for n in dig} for k in range(PHASES)]
        props = {key: [Matrix(m) for m in seq] for key, seq in a["props_armature_space"].items()}
        blood = make_blood(ctx, phases[-1])[0]
        blood_m, blood_vis = [Matrix(m) for m in a["blood_armature_space"]], a["blood_visible"]
        mats = {kit["icon"]: props["icon"], kit["sword"]: props["sword"], kit["scabbard"]: props["scabbard"],
                blood: blood_m}
        visible = {blood: blood_vis}
        arrow = None
        if "arrow" in props:
            arrow = make_arrow(ctx, phases[0])[0]
            arrow.hide_render = True
            mats[arrow], visible[arrow] = props["arrow"], [True] * PHASES
        results[kind] = {"phases": phases, "digits": digits, "mats": mats, "visible": visible, "arrow": arrow,
                         "blood": blood, "checks": d["meta"]["checks"][kind],
                         "source": d["meta"]["kinds"][kind]["source"], "icon_m": props["icon"],
                         "sword_m": props["sword"], "arrow_m": props.get("arrow"), "blood_m": blood_m,
                         "blood_vis": blood_vis, "n_held": len(a["icon_held_phases"])}
    return results


def banner_fall(ctx, kit, kind, r):
    """The banner through a death (ib_banner.simulate): from the idle's phase 1, at the death's game time, the body, his
    gear, the arrow and the blood pool as colliders at each phase. Then per phase what the banner and the rigid
    standard meet (the standard's hand while it holds it left out). Returns (nodes per phase, report, per-phase
    checks)."""
    icon, sword, scabbard = kit["icon"], kit["sword"], kit["scabbard"]
    hook = c.Hook(ctx, r["mats"], r["visible"], r["digits"])
    gear = [sword, scabbard] + [o for o in (r["arrow"], r["blood"]) if o is not None]

    def pose_at(k):
        b1.apply_pose(ctx, r["phases"][k])
        hook(k)

    cols = bn.body_colliders(ctx, PHASES, pose_at, gear=gear)
    mw = ctx.rig.matrix_world
    nodes, report = bn.simulate([mw @ m for m in r["icon_m"]], KINDS[kind]["updates"] / 40.0, False, cols,
                                start=kit["idle_banner"])
    arms, masks = vc.hand_masks(ctx)
    placing = ib.BannerHook(hook, icon, nodes)
    per = []
    for k in range(PHASES):
        b1.apply_pose(ctx, r["phases"][k])
        placing(k)
        row = bn.checks(ctx, icon, gear)
        std = ib.overlaps(ctx, icon, skip=(arms.name,))
        if n := b2.overlap_count(icon, arms, ~masks["hand_l"] if k < r["n_held"] else None):
            std["arms"] = n
        row["standard_body"] = std
        row["standard_gear"] = sum(b2.overlap_count(icon, o) for o in gear if not o.hide_render)
        row["standard_low_mm"] = round((b2.lowest(kit["icon_verts"], r["icon_m"][k]) - b1.GROUND_Z) * 1000, 1)
        per.append(row)
    placing.restore(hide=[o for o in (r["arrow"], r["blood"]) if o is not None])
    print(f"## {kind} banner", report)
    for k, row in enumerate(per):
        print(f"## {kind} banner phase {k + 1}", row)
    return nodes, report, per


def publish(ctx, kit, results, grip_check, save=True):
    """data/deaths.json (unless `save` is off), the sheet's renders and manifest, and the movie; the banner run
    through each death first (banner_fall)."""
    icon, sword, scabbard = kit["icon"], kit["sword"], kit["scabbard"]
    for kind, r in results.items():
        r["banner"], banner_report, per = banner_fall(ctx, kit, kind, r)
        r["checks"] = dict(r["checks"], banner=banner_report, banner_per_phase=per)
    actions = {}
    for kind, r in results.items():
        spec = KINDS[kind]
        props = {"icon": r["icon_m"], "sword": r["sword_m"], "scabbard": r["sword_m"]}
        if r["arrow_m"] is not None:
            props["arrow"] = r["arrow_m"]
        actions[spec["action"]] = {
            "frames": list(range(1, PHASES + 1)), "poses": r["phases"], "props": props, "digits": r["digits"],
            "extra": {"carrier": f"{spec['carrier']}, slots {spec['slots']}, 24 phases x 8 facings; {spec['table']}",
                      "blood_armature_space": [c.rows(m) for m in r["blood_m"]], "blood_visible": r["blood_vis"],
                      "icon_held_phases": list(range(1, r["n_held"] + 1)),
                      "banner_nodes_icon_space": bn.rows(r["banner"])}}
    meta = {"kinds": {k: dict(KINDS[k], source=results[k]["source"]) for k in results}, "time_weight": TIME_WEIGHT,
            "icon": ib.ICON, "banner": ib.BANNER, "icon_fall": {k: list(v) for k, v in ICON_FALL.items()},
            "sword": {k: list(v) for k, v in ib.SWORD_AT.items()}, "scabbard_pivot_m": SCABBARD_PIVOT,
            "arrow": dict({k: v for k, v in d2.ARROW.items() if k != "out_dir"}, out_fwd_right_up=list(ARROW_OUT)),
            "blood": d2.BLOOD, "left_grip_mirror": grip_check, "hand_flat_digits_wxyz": {
                s: {n: [round(v, 6) for v in q] for n, q in c.FLAT[s].items()} for s in "lr"},
            "checks": {k: r["checks"] for k, r in results.items()}}
    if save:
        c.save(STATE, actions, meta)
    if DATA_ONLY:
        return

    blocks = []
    for kind, r in results.items():
        spec = KINDS[kind]
        idx = [p - 1 for p in KEY_PHASES]
        hook = ib.BannerHook(c.Hook(ctx, r["mats"], r["visible"], r["digits"], index=lambda i, idx=idx: idx[i]),
                             icon, r["banner"], index=lambda i, idx=idx: idx[i])
        labels = [f"{p}" + (" held" if p <= r["n_held"] else "") for p in KEY_PHASES]
        block = vc.render_block(ctx, STATE, [r["phases"][k] for k in idx], labels, kind,
                                f"{spec['title']} ({spec['carrier']}, slots {spec['slots']}): key phases", hook)
        hook.restore(hide=[o for o in (r["blood"], r["arrow"]) if o])
        blocks.append(block)

    # one movie: the three deaths back to back, each at its game timing
    poses, index, seq = [], [], []
    for kind, r in results.items():
        base = len(poses)
        poses += r["phases"]
        index += [(kind, k) for k in range(PHASES)]
        upd = KINDS[kind]["updates"]
        seq += [(base + k, upd) for k in range(PHASES - 1)] + [(base + PHASES - 1, KINDS[kind]["corpse"])]
    objs = {o for r in results.values() for o in list(r["mats"]) + list(r["visible"])}
    mats = {o: [results[k]["mats"][o][p] if o in results[k]["mats"] else None for k, p in index] for o in objs}
    visible = {o: [results[k]["visible"][o][p] if o in results[k]["visible"] else False for k, p in index]
               for o in objs if o not in (icon, sword, scabbard)}
    hook = ib.BannerHook(c.Hook(ctx, mats, visible, [results[k]["digits"][p] for k, p in index]), icon,
                         [results[k]["banner"][p] for k, p in index])
    b1.PPM["mp4"] = 150.0
    movie = b1.render_mp4(ctx, STATE, poses, seq, loops=1, name=f"ib_{STATE}", hook=hook)
    hook.restore(hide=list(visible))

    notes = []
    for kind, r in results.items():
        spec, ck = KINDS[kind], r["checks"]
        per, ban = ck["per_phase"], ck["banner_per_phase"]
        icon_hits = [i + 1 for i, row in enumerate(ban) if row["standard_body"] or row["standard_gear"]]
        sunk = max((v for row in per for v in row["hand_depth_mm"].values() if v is not None), default=0.0)
        touch = (f"it touches him or his gear only in phase{'s' if len(icon_hits) > 1 else ''} "
                 f"{', '.join(map(str, icon_hits))}" if icon_hits else "it touches nothing")
        cloth = [i + 1 for i, row in enumerate(ban) if row["meets"]]
        cloth_note = (f"the banner meets something in phase{'s' if len(cloth) > 1 else ''} {', '.join(map(str, cloth))}"
                      if cloth else "the banner meets nothing")
        notes.append(f"{spec['title'].capitalize()} ({spec['carrier']}): {r['source']}. The standard let go after "
                     f"phase {r['n_held']}, flat by the end; {touch}; {cloth_note} and lies at least "
                     f"{min(row['low_mm'] for row in ban)} mm up. Hands laid on the coat sink at most {sunk} mm into "
                     f"it; scabbard at least {min(row['sword_low_mm'] for row in per)} mm off the ground.")
    notes.append(bn.note({}, sum(1 for r in results.values() for row in r["checks"]["banner_per_phase"]
                             if row["meets"]), 3 * PHASES, "phases",
                         "falls with him: it comes down first and lies on the ground under the standard"))
    notes.append(f"Arrow (state 111 only): the Hoplite B2 size, {2000 * d2.ARROW['radius']:.0f} mm thick, "
                 f"{d2.ARROW['length'] - d2.ARROW['embed']:.2f} m showing, standing out and up from his right breast. "
                 f"Blood spreads from phase 19, full in 24. Movie: the three deaths back to back at game timing (the "
                 f"arrow death 3 updates a phase and the corpse 180; the others 4 and 60), 40 per second.")
    notes.append(ib.coat_note([row for r in results.values() for row in r["checks"]["per_phase"]],
                              "as in the idle (the arms and tunic sleeves at the armpits and shoulders, the mail at "
                              "the neck), and the hem on his thighs as he sits, the helmet's mail on the collar as his "
                              "head drops; the hands laid on him rest on the plates"))
    notes.append("The tunic's skirt under the coat (base body) hangs down as a pale drum under him while he sits, "
                 "as in the Hoplite B3 deaths.")
    c.write_manifest(STATE, blocks, "Icon Bearer deaths: three falls, 24 phases each (Bedouin healer, slots 896-1471)",
                     notes, per_row=12)
    print("## movie", movie)


if __name__ == "__main__":
    main()
