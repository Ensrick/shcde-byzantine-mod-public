"""Shared motion: climbing a ladder (up and down) and the fall off a ladder, built once on the shared body
and rendered for the Vanguard (Skirmisher carrier) and the Sentinel (Archer carrier) in their kits.

The lead (2026-09-26): hand-over-hand on the rungs, feet on the rungs, weight close to the ladder; weapons
slung (the Vanguard's javelins and sword stowed, his kite shield on his back; the Sentinel's bow over his
shoulder, shield on his back); build it once on the base body, then render it for each unit in its kit. The
Vanguard's look 2 (the lead, 2026-09-27): the war helmet, look 2's colours and the sword sheathed on his belt,
not on his back (BELT_TURN, BELT_ARM keep the belt scabbard off his coat and arm in the fall).

Carrier (art/hoplite/CARRIER_SKIRMISHER.md and CARRIER_ARCHER.md): climbing (state 104, drawn by the ladder
code) uses slots 888-983 in both, 12 phases x 8 facings, each phase shown 8 updates, one 12-phase cycle
per rung (96 updates, 2.4 s); up plays 1-12 and down 12-1, looping every rung. The unit faces the ladder
(the ladder holder's direction) and the game draws the ladder itself; it raises the whole figure by a
per-rung offset (15 height units a rung). So one cycle here climbs exactly one rung (LADDER rung, 0.30 m,
about 15 px at the game scale) and phase 12 leads into phase 1 one rung higher; played backwards it climbs
down. The fall (state 112) has 8 phases x 8 facings, 2 updates per entry, 1-7 once, then 8 held
(Skirmisher slots 2364-2427, Archer 984-1047). The game shows it with the facing turned by 4 (a unit that
climbed facing the wall falls towards the viewer), so the frames rendered for a climber facing f belong in
facing (f + 4) mod 8's slots.

The climb: each limb moves one rung per cycle, the diagonal pairs together so he always hangs on two
limbs: 1 set (left hand and right foot one rung above the others); 2-4 the right hand and the left foot
move up a rung, clearing the rungs on a short arc; 5-6 the legs push him up half a rung; 7-9 the left hand
and the right foot move up; 10-12 the push to the next rung. The hips sway over the standing foot, the
chest leans in on each push, a reaching shoulder lifts, the gaze is on the rungs above. The balls of the
feet stand on the rungs, the heel rising before a foot leaves its rung; the knees bend toward the ladder,
a little turned out; the hips stay in close and pull back only as a knee comes up past a rung (the unit
climbs facing a wall: CARRIER_ARCHER.md, "a unit that climbed facing the wall"). Both hands grip the
rungs in the B3 power grip (the left mirrored), knuckle rows along the rung, wrists straight; each hand's
turn on the rung is kept near its first phase's so the arms cannot flip. The fall: 1-3 off the ladder
backwards, arms flung up, blended from climb phase 1 into the Hoplite B3 backward death's landing
(art/hoplite/actions/b3/death_back.json), 4 landing on his back, 5-8 that death's settling; each unit's
render rests phases 4-8 on the ground for its own outfit.

Run from the repository root with the unit's outfit (the first run builds data/ladder.json, which every
later run reuses; add "build" to rebuild it, "quick" for the checks only; for the Vanguard, add javelin2,
javelin1 or sword to render that javelin-count kit as ladder_vanguard_<kit>; his three is the default):
  blender --background -t 2 --factory-startup --python-exit-code 1 art/outfits/outfit_vanguard.blend \
      --python art/shared_motions/sm_ladder.py -- vanguard
then:  py -3 art/shared_motions/sm_sheet.py ladder_vanguard          (and the same for sentinel)
"""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sm_common as sm  # noqa: E402
from sm_common import b1, b2, vc, uvec  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
UNIT = sm.unit_arg(ARGS)
QUICK = "quick" in ARGS
STATE = "ladder"
# the Vanguard's javelin-count kit ("-- vanguard javelin2"; none or javelin3: his three, as Sol's kit), each
# other kit rendered as its own set, ladder_vanguard_<kit>
KIT = sm.vanguard_kit(ARGS) if UNIT == "vanguard" else None
JAVELINS = sm.vanguard_gear().KITS[KIT] if KIT else 3
NAME = f"ladder_{UNIT}" + (f"_{KIT}" if KIT and JAVELINS != 3 else "")
L = sm.LADDER
PHASES = 12
HAND_X, FOOT_X = 0.15, 0.11                 # m from the ladder's centre line to each grip and each foot
PELVIS_UP = 1.08                            # m, the pelvis's height at phase 1
FWD = [-0.20, -0.23, -0.245, -0.27, -0.26, -0.245, -0.25, -0.245, -0.24, -0.215, -0.20, -0.20]   # m, the pelvis
#   forward of the stance centre: in close, pulled back while a knee comes up past a rung (the least that
#   keeps each knee 0.07 m off the rungs, searched per phase)
RISE = [0.0, 0.005, 0.02, 0.045, 0.095, 0.14, 0.15, 0.155, 0.17, 0.215, 0.265, 0.295]   # m, up to one rung
SHARE = [0.0, 0.18, 0.62, 1.0]              # a limb's move over its four phases (eased)
LIMBS = {"hand_r": (1, 4), "foot_l": (1, 0), "hand_l": (6, 5), "foot_r": (6, 1)}   # first phase, rung
CHEST = [3.0, 3.0, 4.0, 5.0, 6.0, 5.0, 4.0, 5.0, 6.0, 7.0, 6.0, 4.0]          # deg toward the ladder
SWAY = [0.0, 0.015, 0.02, 0.01, 0.0, 0.0, 0.0, -0.015, -0.02, -0.01, 0.0, 0.0]  # m, the pelvis to his right
SHRUG = {"l": {8: 0.02, 9: 0.04, 10: 0.03, 11: 0.01}, "r": {3: 0.01, 4: 0.025, 5: 0.015}}   # m, a reaching shoulder up
GAZE = 16.0                                 # deg up, on the rungs above
ARC = {"hand": 0.06, "foot": 0.14}          # m a moving limb clears the rungs by (the toes past the rung above)
POLE = {"r": (-0.2, 1.0, -0.8), "l": (-0.2, -1.0, -0.8)}   # elbows down and out
POLE_WEIGHT = 0.1                           # per deg of elbow swivel off POLE, against the wrist's deg
KNEE_SPLAY = 0.12                           # each knee's bend: toward the ladder, turned out by this much
HEEL = {"foot_l": {11: 6.0, 12: 14.0, 1: 22.0}, "foot_r": {5: 6.0, 6: 14.0}}   # deg, heel up before a foot lifts
ROLL_KEEP = 40.0                            # deg a hand may turn on its rung from phase 1's (first pass)
ROLL_FINE = 6.0                             # deg either side of the smoothed turn (second pass)
FALL = {"rot": [0.08, 0.35, 0.75], "pelvis": [(-0.27, 1.04), (-0.37, 0.86), (-0.47, 0.50)]}   # share; (fwd, up)
STOW = {"vanguard": (0.062, 2.0, (-0.30, 0.76), 0.0, 0.0),   # back gear: moved in (m), top turned in (deg) about
        "sentinel": (-0.05, -6.0, (-0.25, 0.80), 0.0, -0.10)}      # (fwd, up m), raised, to his right (m)
NAMES = ["set", "reach", "reach", "grip", "push", "push", "reach", "reach", "grip", "push", "push", "push"]
FALL_NAMES = ["off", "falling", "falling", "landing", "lying", "lying", "lying", "lying"]
RELEASE = [0.0, 0.25, 0.65, 1.0, 1.0, 1.0, 1.0, 1.0]   # the back gear's way to the ground in the fall
BACK_3Q = (2.7, -5.0, -0.85)                # the three-quarter camera from behind him (he faces the ladder)
# the Vanguard in look 2 wears the sword sheathed on his belt at his left hip (sm_common.belt_follow). As he folds in
# the fall the hilt met his coat (phases 3-5), and at the landing his left arm came down over hilt and scabbard (4):
# per fall phase, the scabbard's turn about its mouth (deg: its end away from his body, toward his back) and his
# left arm's lift off it (deg: out from his side, forward)
BELT = UNIT == "vanguard" and sm.vanguard_gear() is not None and sm.vanguard_gear().LOOK == "2"
BELT_TURN = {3: (5.0, 10.0), 4: (10.0, 25.0), 5: (35.0, 20.0), 6: (15.0, 10.0), 7: (5.0, 5.0)}
BELT_ARM = {3: (8.0, 2.0), 4: (20.0, 5.0), 5: (12.0, 3.0), 6: (5.0, 1.0)}


# --------------------------------------------------------------------------- the climb

def limb_rung(limb, k):
    """(rung, arc share) of a limb at phase k: its rung index (fractional while it moves) and how far along
    its clearing arc it is (0 on a rung)."""
    first, n0 = LIMBS[limb]
    j = k - first
    if j < 0:
        return float(n0), 0.0
    if j >= len(SHARE):
        return float(n0 + 1), 0.0
    s = SHARE[j]
    return n0 + s, math.sin(math.pi * s)


def hand_point(n, arc, side):
    return uvec(fwd=L["fwd"] - ARC["hand"] * arc, right=HAND_X if side == "r" else -HAND_X,
                up=L["rung0"] + n * L["rung"])


def ankle_point(n, arc, side):
    """The ankle over a rung: the ball of the foot on the rung's top (the sole 0.094 m below the ankle, as
    standing, plus 4 mm, the ball 0.13 m ahead of it)."""
    return uvec(fwd=L["fwd"] - 0.14 - ARC["foot"] * arc, right=FOOT_X if side == "r" else -FOOT_X,
                up=L["rung0"] + n * L["rung"] + 0.017 + 0.098 + 0.04 * arc)


def foot_pitch(limb, k):
    """deg the heel is raised at phase k (HEEL), unwinding while the foot swings to its next rung."""
    first, _n0 = LIMBS[limb]
    j = k - first
    if 0 < j < len(SHARE):
        return HEEL[limb].get(first, 0.0) * (1.0 - SHARE[j])
    return HEEL[limb].get(k, 0.0)


def foot_turn(pitch):
    """World rotation that raises the heel by `pitch` deg about the ball of the foot's cross axis."""
    return Matrix.Rotation(math.radians(pitch), 3, uvec(right=-1.0))


def foot_point(n, arc, side, pitch):
    """The ankle with the heel raised by `pitch` deg about the ball (0.13 m ahead of the ankle, on the rung)."""
    flat = ankle_point(n, arc, side)
    ball = flat + uvec(fwd=0.13, up=-0.098)
    return ball + foot_turn(pitch) @ (flat - ball)


def grip_frame(point, side):
    """A rung's frame at the grip: +Z along the rung toward his midline (each fist's index side)."""
    along = uvec(right=-1.0) if side == "r" else uvec(right=1.0)
    return b2.strap_frame(point, vc.UP, along)


def foot_yaws(body):
    """deg that turn each stance foot to point straight at the ladder (and body.toes: each standing toe
    bone's armature rotation, for toes_flat)."""
    ctx = body.ctx
    b1.apply_pose(ctx, body.base)
    mw, pb = ctx.rig.matrix_world, ctx.rig.pose.bones
    out = {}
    body.toes = {s: pb[f"ball_{s}"].matrix.to_quaternion() for s in "lr"}
    for s in "lr":
        d = (mw @ pb[f"ball_{s}"].head) - (mw @ pb[f"foot_{s}"].head)
        d.z = 0.0
        f = uvec(fwd=1.0)
        out[s] = math.degrees(math.atan2(d.cross(f).z, d.dot(f)))
    return out


def toes_flat(body, s, yaw):
    """Side s's toes flat on the rung again, as standing (turned by yaw), while its heel is up."""
    pb = body.ctx.rig.pose.bones[f"ball_{s}"]
    pb.matrix = Matrix.Translation(pb.head.copy()) @ (Quaternion(b1.UP, math.radians(yaw)) @ body.toes[s]).to_matrix().to_4x4()
    bpy.context.view_layer.update()


def legs_on_rungs(body, pose, k, yaws):
    """Both ankles onto their rungs at phase k, each knee bent toward the ladder and turned out by KNEE_SPLAY
    (b1.solve_leg alone keeps the stance's bend plane, which turns a knee backwards once its foot is up on a
    rung). Returns (pose, mm the farther ankle was out of reach)."""
    ctx, rig = body.ctx, body.ctx.rig
    b1.apply_pose(ctx, pose)
    to_rig = rig.matrix_world.inverted().to_3x3()
    short = 0.0
    for s in "lr":
        n, arc = limb_rung(f"foot_{s}", k)
        pitch = foot_pitch(f"foot_{s}", k)
        thigh, calf = (rig.pose.bones[b] for b in b1.LEGS[s][:2])
        pole = (to_rig @ uvec(fwd=1.0, right=KNEE_SPLAY if s == "r" else -KNEE_SPLAY)).normalized()
        b1.aim(rig, thigh.name, calf.head.copy(), thigh.head + pole * (calf.head - thigh.head).length)
        m = rig.matrix_world.to_3x3().normalized()
        turn = (m.inverted() @ foot_turn(pitch) @ m).to_quaternion()
        rot = turn @ Quaternion(b1.UP, math.radians(yaws[s])) @ body.foot_rot[s]
        short = max(short, b1.solve_leg(ctx, s, foot_point(n, arc, s, pitch), rot))
        if arc == 0.0 and pitch:
            toes_flat(body, s, yaws[s])
    return b1.capture(rig), round(short * 1000, 1)


def climb_pose(body, k, yaws, rolls=None):
    """Phase k: the body on its feet, then each hand on its rung. Returns (pose, report)."""
    ctx = body.ctx
    b1.apply_pose(ctx, body.base)
    stance_pelvis = ctx.rig.matrix_world @ ctx.rig.pose.bones["pelvis"].head
    target = uvec(fwd=FWD[k - 1], right=SWAY[k - 1], up=PELVIS_UP + RISE[k - 1])
    rep = {"k": k}
    pose, _short = body.pose({"pelvis": vc.unit_of(target - stance_pelvis), "chest_pitch": CHEST[k - 1], "gaze": GAZE,
                              "shrug": {s: SHRUG[s][k] for s in "lr" if k in SHRUG[s]}})
    pose, rep["leg_short_mm"] = legs_on_rungs(body, pose, k, yaws)
    for s in "rl":
        n, arc = limb_rung(f"hand_{s}", k)
        fr = grip_frame(hand_point(n, arc, s), s)
        if rolls is None:
            kw = {"rolls": range(-180, 180, 10), "swivels": range(-180, 180, 6)}
        else:                                           # (centre, half width) of the hand's turn on the rung
            c, w = rolls[s]
            fine = w <= ROLL_FINE
            kw = {"rolls": np.arange(c - w, c + w + 0.01, 1.5 if fine else 5.0),
                  "swivels": range(-180, 180, 3 if fine else 6), "refine": not fine}
        b1.apply_pose(ctx, pose)
        best = b2.shaft_hand(ctx, s, fr, uvec(*POLE[s]).normalized(), pole_weight=POLE_WEIGHT,
                             limit=b2.WRIST_LIMIT - 0.5, **kw)
        b2.apply_arm(ctx, s, best)
        pose = b1.capture(ctx.rig)
        sock = vc.socket_world(ctx, s)
        rep[s] = {"roll": round(float(best["roll"]), 1), "wrist_deg": round(b2.wrist_bend(ctx, s), 2),
                  "knuckle_deg": round(vc.knuckle_deg(ctx, s, fr.to_3x3().col[2]), 2),
                  "miss_mm": round((sock.translation - fr.translation).length * 1000, 1), "on_rung": arc == 0.0}
    return pose, rep


def cyclic_smooth(values, passes=2):
    v = np.array(values, dtype=float)
    for _ in range(passes):
        v = 0.25 * np.roll(v, 1) + 0.5 * v + 0.25 * np.roll(v, -1)
    return [float(x) for x in v]


def build_climb(body):
    """Each hand's turn on its rung: phase 1 free, every phase within ROLL_KEEP of it, then the turns
    smoothed round the loop and every phase solved again within ROLL_FINE of its smoothed turn (a hand
    that turns far between two phases swings its elbow)."""
    yaws = foot_yaws(body)
    _p, rep1 = climb_pose(body, 1, yaws)
    keep = {s: (rep1[s]["roll"], ROLL_KEEP) for s in "rl"}
    first = [climb_pose(body, k, yaws, keep)[1] for k in range(1, PHASES + 1)]
    smooth = {s: cyclic_smooth([r[s]["roll"] for r in first]) for s in "rl"}
    poses, reps = [], []
    for k in range(1, PHASES + 1):
        pose, rep = climb_pose(body, k, yaws, {s: (smooth[s][k - 1], ROLL_FINE) for s in "rl"})
        poses.append(pose)
        reps.append(rep)
    return poses, reps, yaws


# --------------------------------------------------------------------------- the fall

def blend(a, b, t):
    out = {}
    for n in a:
        qa, qb = a[n][0], b[n][0]
        if qa.dot(qb) < 0.0:
            qb = -qb
        out[n] = (qa.slerp(qb, t), a[n][1].lerp(b[n][1], t))
    return out


def set_pelvis(ctx, pose, point):
    """`pose` with the pelvis moved so its head is at the world point."""
    b1.apply_pose(ctx, pose)
    pb = ctx.rig.pose.bones["pelvis"]
    now = ctx.rig.matrix_world @ pb.head
    delta = ctx.rig.matrix_world.inverted().to_3x3() @ (Vector(point) - now)
    pb.matrix = Matrix.Translation(delta) @ pb.matrix
    bpy.context.view_layer.update()
    return b1.capture(ctx.rig)


def build_fall(ctx, climb1):
    deaths, _d = sm.load_actions(b1.ACTIONS / "b3" / "death_back.json")
    death = next(iter(deaths.values()))
    heights = []
    for p in death:
        b1.apply_pose(ctx, p)
        heights.append((ctx.rig.matrix_world @ ctx.rig.pose.bones["pelvis"].head).z)
    rest = min(heights[-6:])
    impact = next(i for i, h in enumerate(heights) if h < rest + 0.03)
    land = death[impact]
    b1.apply_pose(ctx, land)
    land_at = vc.unit_of(ctx.rig.matrix_world @ ctx.rig.pose.bones["pelvis"].head)
    out = []
    for t, (fwd, up) in zip(FALL["rot"], FALL["pelvis"]):
        out.append(set_pelvis(ctx, blend(climb1, land, t), uvec(fwd=fwd, up=up)))
    after = np.linspace(impact, len(death) - 1, 5)
    for x in after:
        i = int(math.floor(x))
        j = min(i + 1, len(death) - 1)
        out.append(blend(death[i], death[j], x - i))
    return out, {"death_impact_phase": impact + 1, "death_rest_pelvis_m": round(rest, 3),
                 "landing_pelvis_fwd_right_up_m": [round(c, 3) for c in land_at]}


def belt_arm(ctx, fall):
    """The fall with the Vanguard's left arm lifted off his belt scabbard (BELT_ARM), in look 2."""
    if not BELT:
        return fall
    rig, out = ctx.rig, []
    for k, pose in enumerate(fall, 1):
        if k not in BELT_ARM:
            out.append(pose)
            continue
        b1.apply_pose(ctx, pose)
        pb = rig.pose.bones
        left = (pb["upperarm_l"].head - pb["upperarm_r"].head).normalized()
        front = left.cross((pb["neck_01"].head - pb["pelvis"].head).normalized()).normalized()
        away, forward = BELT_ARM[k]
        b1.rotate_local(rig, "upperarm_l", front, math.radians(away))
        b1.rotate_local(rig, "upperarm_l", -left, math.radians(forward))
        out.append(b1.capture(rig))
    return out


class BeltGear:
    """The fall's gear hook with, in look 2, the belt scabbard set on him at each phase (BELT_TURN) and back as it
    hangs on restore() (the climb); everything else is the sm.FallGear's."""

    def __init__(self, gear, belt):
        self.gear, self.belt = gear, belt

    def __call__(self, i):
        self.gear(i)
        self.belt(BELT_TURN.get(i + 1))

    def restore(self):
        self.gear.restore()
        self.belt()

    def __getattr__(self, name):
        return getattr(self.gear, name)


def land_gear(ctx, kit, fall):
    """The fall's gear hook (sm.FallGear), landing at the nearest spot where its path stays clear of him in
    every phase; with look 2's belt scabbard in the kit, a BeltGear round it."""
    gear = sm.FallGear(ctx, kit, UNIT, fall[-1], fall[0], RELEASE)
    for spot, shift in [(s, t) for s in np.arange(0.5, 1.31, 0.1) for t in (0.0, -0.3, 0.3)]:
        gear.place(spot, shift)
        hits = []
        for i, p in enumerate(fall):
            b1.apply_pose(ctx, p)
            gear(i)
            hits.append(sum(sum(vc.overlaps(ctx, o).values()) for o in gear.objs))
        if not sum(hits):
            break
        if "why" in ARGS:
            print("##   tried", gear.spot, hits)
    print(f"## fall, the gear lands at (out, along) m {gear.spot}, hits per phase {hits}")
    belt = sm.belt_follow(kit)
    if belt:
        gear = BeltGear(gear, belt)
    gear.restore()
    return gear


def lift(ctx, pose, dz):
    """`pose` with the pelvis raised dz m (world)."""
    b1.apply_pose(ctx, pose)
    out = dict(pose)
    out["pelvis"] = (pose["pelvis"][0], pose["pelvis"][1] + b1.pelvis_shift(ctx, pose, dz))
    return out


def ground_fit(ctx, fall):
    """The fall (the Vanguard's in look 2 with his left arm off his belt scabbard, belt_arm) with each phase from
    the landing on (4-8) moved up or down so the lowest solid point of this outfit rests on the review ground.
    Returns (poses, mm moved per phase)."""
    out, moved = [], []
    for i, p in enumerate(belt_arm(ctx, fall)):
        dz = 0.0 if i < 3 else -b1.lowest_mm(ctx, p) / 1000.0
        out.append(lift(ctx, p, dz) if dz else p)
        moved.append(round(dz * 1000, 1))
    return out, moved


# --------------------------------------------------------------------------- checks and output

def rung_offset(ctx, pose, n):
    """`pose` raised n rungs (the game's per-rung draw offset, for the movie)."""
    return lift(ctx, pose, n * L["rung"])


def checks(ctx, kit, ladder, poses, reps):
    arms, masks = vc.hand_masks(ctx)
    hands = masks["hand_l"] | masks["hand_r"]
    sleeves = [bpy.data.objects[b2.SLEEVE[s]] for s in "lr"]
    out = {"ladder_body": [], "ladder_arms": [], "kit_body": [], "kit_ladder": []}
    for pose in poses:
        b1.apply_pose(ctx, pose)
        out["ladder_body"].append(vc.overlaps(ctx, ladder, skip=(b2.ARMS_MESH, b2.SLEEVE["l"], b2.SLEEVE["r"])))
        out["ladder_arms"].append(b2.overlap_count(ladder, arms, ~hands) + sum(b2.overlap_count(ladder, o) for o in sleeves))
        out["kit_body"].append(sm.kit_overlaps(ctx, kit))
        out["kit_ladder"].append({k: n for k, o in kit.items() if (n := b2.overlap_count(o, ladder))})
    wr = [max(r[s]["wrist_deg"] for s in "rl") for r in reps]
    on = [r[s] for r in reps for s in "rl" if r[s]["on_rung"]]
    seam = rung_offset(ctx, poses[0], 1)
    j = [b1.joints(ctx, p) for p in poses] + [b1.joints(ctx, seam)]
    steps = [round(float(np.linalg.norm(j[i + 1] - j[i], axis=1).max()) * sm.PPM_GAME, 1) for i in range(len(poses))]
    worst = [b1.KEY_JOINTS[int(np.linalg.norm(j[i + 1] - j[i], axis=1).argmax())] for i in range(len(poses))]
    print("## worst joint per step", worst)
    return {"wrist_deg_max": max(wr), "wrist_deg": wr, "knuckle_deg_max": max(max(r[s]["knuckle_deg"] for s in "rl") for r in reps),
            "grip_miss_mm_max_on_rungs": max(g["miss_mm"] for g in on), "leg_short_mm_max": max(r["leg_short_mm"] for r in reps),
            "rolls": {s: [r[s]["roll"] for r in reps] for s in "rl"},
            "joint_step_px": steps, "seam_step_px": steps[-1], **out}


def main():
    ctx = b1.Ctx()
    assert ctx.uniform, "open art/outfits/outfit_<unit>.blend"
    b2.attach_spear_to_palm(ctx)
    grip_check = vc.left_power_grip(ctx)
    data = sm.DATA / f"{STATE}.json"
    refs = b1.references(ctx)
    body = vc.Body(ctx, refs)
    if data.exists() and "build" not in ARGS:
        actions, stored = sm.load_actions(data)
        climb, fall = actions["Shared_Ladder_Climb"], actions["Shared_Ladder_Fall"]
        reps = stored["meta"]["climb_reports"]
        fall_info = stored["meta"]["fall"]
        print("## loaded", data)
    else:
        climb, reps, yaws = build_climb(body)
        fall, fall_info = build_fall(ctx, climb[0])
        vc.save(STATE, {"Shared_Ladder_Climb": (list(range(1, PHASES + 1)), climb),
                        "Shared_Ladder_Fall": (list(range(1, 9)), fall)},
                {"Shared_Ladder_Climb": {}, "Shared_Ladder_Fall": {}},
                {"ladder": L, "hands_m": HAND_X, "feet_m": FOOT_X, "pelvis_up_m": PELVIS_UP, "pelvis_fwd_m": FWD,
                 "rise_m": RISE, "share": SHARE, "pole_weight": POLE_WEIGHT, "roll_fine_deg": ROLL_FINE,
                 "limbs": LIMBS, "chest_deg": CHEST, "sway_m": SWAY, "shrug_m": SHRUG, "knee_splay": KNEE_SPLAY,
                 "heel_deg": HEEL, "gaze_deg": GAZE, "foot_yaw_deg": yaws,
                 "left_grip_mirror": grip_check, "climb_reports": reps, "fall": fall_info,
                 "carrier": {"climb": "state 104, slots 888-983, 12 phases x 8 facings, 8 updates a phase; up 1-12, "
                                      "down 12-1, one cycle per rung (the game adds a per-rung draw offset)",
                             "fall": "state 112, 8 phases x 8 facings, 2 updates per entry, 1-7 once then 8 held; "
                                     "Skirmisher 2364-2427, Archer 984-1047; shown with the facing turned by 4"}})
    fall, ground_mm = ground_fit(ctx, fall)
    print("## fall ground fit mm", ground_mm)
    b1.apply_pose(ctx, body.base)
    kit = sm.stow_kit(ctx, UNIT, *STOW[UNIT], javelins=JAVELINS)
    names = list(kit)
    paired = ({"sword", "scabbard"}, {"belt_sword", "belt_scabbard"}, {"bow", "bowstring"})   # sheathed, strung
    kit_self = {f"{a}|{b}": n for i, a in enumerate(names) for b in names[i + 1:]
                if {a, b} not in paired and (n := b2.overlap_count(kit[a], kit[b]))}
    print("## kit pieces through each other", kit_self)
    ladder = sm.build_ladder(ctx)
    ck = checks(ctx, kit, ladder, climb, reps)
    for k in ("wrist_deg", "knuckle_deg_max", "grip_miss_mm_max_on_rungs", "leg_short_mm_max", "rolls", "joint_step_px",
              "ladder_body", "ladder_arms", "kit_body", "kit_ladder"):
        print(f"## {k}", ck[k])
    ladder.hide_render = True
    gear = land_gear(ctx, kit, fall)
    fall_ck = []
    for i, p in enumerate(fall):
        b1.apply_pose(ctx, p)
        gear(i)
        fall_ck.append({"kit_body": sm.kit_overlaps(ctx, kit), "lowest_mm": b1.lowest_mm(ctx, p)})
        if i == len(fall) - 1:
            print("## fall, gear pieces through each other on the ground",
                  {f"{a}|{b}": n for j, a in enumerate(names) for b in names[j + 1:]
                   if {a, b} not in paired and (n := b2.overlap_count(kit[a], kit[b]))})
    gear.restore()
    print("## fall", fall_info, fall_ck)
    ladder.hide_render = False
    if QUICK:
        return
    b1.THREE_Q_DIR = BACK_3Q
    labels = [f"{k} {NAMES[k - 1]}" for k in range(1, PHASES + 1)]
    blocks = [vc.render_block(ctx, NAME, climb, labels, "climb", "climb, one rung per cycle (slots 888-983; played "
                                                                   "12 to 1 to climb down)", lambda i: gear.restore())]
    ladder.hide_render = True
    blocks.append(vc.render_block(ctx, NAME, fall, [f"{k} {FALL_NAMES[k - 1]}" for k in range(1, 9)], "fall",
                                  f"fall off a ladder ({'2364-2427' if UNIT == 'vanguard' else '984-1047'}; shown "
                                  "turned by 4 facings)", gear))
    gear.restore()
    ladder.hide_render = False
    b1.PPM["mp4"] = 170.0
    movie_poses = [rung_offset(ctx, p, n) for n in range(3) for p in climb] + list(fall)
    up = [(n * PHASES + i, 8) for n in range(3) for i in range(PHASES)]
    down = [(n * PHASES + i, 8) for n in reversed(range(3)) for i in reversed(range(PHASES))]
    drop = [(3 * PHASES + i, 2) for i in range(7)] + [(3 * PHASES + 7, 60)]

    def guide(i):                                   # the guide ladder while he climbs, not while he falls
        ladder.hide_render = i >= 3 * PHASES
        if i >= 3 * PHASES:
            gear(i - 3 * PHASES)
        else:
            gear.restore()

    movie = b1.render_mp4(ctx, NAME, movie_poses, up + down + drop, loops=1, name=NAME, hook=guide)
    ladder.hide_render = False
    gear.restore()
    info = UNITS_NOTE[UNIT]
    if UNIT == "vanguard":
        info = info.replace("the three javelins", {3: "his three javelins", 2: "two javelins", 1: "one javelin",
                                                   0: "no javelin"}[JAVELINS])
        if BELT:
            info = info.replace("and the sheathed sword over them", "and the sword sheathed on his belt at his left "
                                "hip (look 2)")
        if sm.vanguard_gear():
            info += (" The author's models (art/vanguard/gear): the sulitsa, the Magpie in a scabbard cut to its "
                     "blade, mypPi's kite shield in team colour raised to the old shield's height, "
                     + ("the war helmet and look 2's colours." if BELT else "the steel helmet."))
        if BELT:
            info += (" In the fall the belt scabbard stays on him, turned about its mouth off his coat at 3-7 and "
                     "resting on the ground as he lies; his left arm lifts a little off it at 3-6.")
    notes = [f"{info} Built once on the shared body (data/ladder.json) and rendered in his kit. The guide ladder is "
             f"for review only: the game draws its own.",
             f"Climb: 12 phases x 8 updates per rung, one rung ({L['rung']:.2f} m) per cycle, 12 leading into 1 a rung "
             f"higher; each limb moves one rung per cycle, the diagonal pairs together; heels lift before a foot leaves "
             f"its rung; hips in close, pulled back as a knee passes a rung. Both hands in the B3 power grip on the "
             f"rungs: wrists at most {ck['wrist_deg_max']:.1f} deg from straight (limit 8), knuckle rows "
             f"{ck['knuckle_deg_max']:.1f} deg off the rung, grips within {ck['grip_miss_mm_max_on_rungs']:.0f} mm.",
             f"Largest joint move per phase {max(ck['joint_step_px'])} game px (the seam 12 to 1: {ck['seam_step_px']}). "
             f"Fall: 1-3 off backwards, 4 landing, 5-8 lying (the Hoplite B3 backward death's landing); the gear on his "
             f"back{' and the quiver' if 'quiver' in kit else ''} come{'' if 'quiver' in kit else 's'} off in one piece "
             f"and land{'' if 'quiver' in kit else 's'} face up {gear.spot[0]:.1f} m out from his right hip; 4-8 rest "
             f"on the ground for this outfit ({min(ground_mm):+.0f} to {max(ground_mm):+.0f} mm).",
             "Three-quarter views from behind him. Movie: up three rungs, down three, then the fall (2 updates a "
             "phase, 8 held)."]
    title = f"{UNITS_TITLE[UNIT]}: ladder climb and fall (shared motion)"
    if UNIT == "vanguard":
        title += f", {JAVELINS} javelin{'' if JAVELINS == 1 else 's'}" + (" (the sword kit)" if not JAVELINS else "")
    vc.write_manifest(NAME, "sheet", blocks, title, notes)
    print("## movie", movie)


UNITS_TITLE = {"vanguard": "Vanguard (Skirmisher carrier)", "sentinel": "Sentinel (Archer carrier)"}
UNITS_NOTE = {"vanguard": "Kit: kite shield on his back with the three javelins strapped across it and the sheathed "
                          "sword over them; for the climb it sits 62 mm closer to his back than standing, top 2 deg in.",
              "sentinel": "Kit: round shield on his back resting on its grip boss (50 mm further out and 0.10 m to his "
                          "left of Sol's place, top 6 deg out), the bow flat across it, the quiver at his right hip; no "
                          "hand axe (Sol's Sentinel shows it only in melee)."}

if __name__ == "__main__":
    main()
