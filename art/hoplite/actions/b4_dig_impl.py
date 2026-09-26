"""Isolated B4 fork of the B3 dig builder for the back-shield orientation correction.

This file is intentionally a separate copy: the approved B3 source and saved action stay untouched.
The B4 wrapper changes the grip stations, breakout reach, and soil visibility; this fork also keeps
the board's long axis visibly upright while the spine bends. No game files are written here.

Stage B3 dig and fill moat (item 4): a shovel instead of the spear, the shield on his back, a natural
two-handed dig, the shovel rigid and smooth.

The author (2026-09-26): "The shovel doesn't need to spastically wiggle around like that. When units in
this game take out the shovel to fill the moat, they don't holster, or set down their gear. They just
appear to have a shovel instead of a weapon. The shield goes over the back, and you don't need the spear
for the digging animation ... The way he's digging is unnatural as well. He's digging reverse grip, like
you would with an earth auger."

Carrier (../CARRIER_PIKEMAN.md): slots 482-601, 15 phases x 8 facings, delay 3 (4 updates per entry), dig
plays 1 to 15 in a loop and fill plays 15 to 1; the dig sound is at counter 5 (phase 6 when digging).

What changes from b2_dig:
  - Gear: no spear (hidden in every phase); the shield rides at the gear file's upper-back sling
    socket (spine_03), with its long axis kept near world-vertical as the torso bends. The board
    remains clear of the body in all 15 phases.
  - Grip: one hand near the top of the shaft, the other lower down on it: the left hand at the top, on
    his left hip, the right hand lower, both thumbs toward the blade; the shaft slopes from his hip to
    the blade in front of him instead of standing upright in front of his belly with the hands one above
    the other (B2: the earth auger).
  - Motion: B2 searched a new shovel line for every phase, so the shovel jumped between neighbouring
    phases. The shovel now follows keyed places (SHOVEL_KEYS: blade tip, shaft elevation and heading,
    blade roll; each key searched a little for a line both hands reach clear of the body) through a
    smooth closed loop (cubic through the keys), and the body follows keyed lean, chest turn, knee bend,
    weight and gaze (BODY_KEYS) the same way. Each hand's turn on the shaft and each elbow's swivel are
    chosen for the whole loop at once (arm_path: the arm's cost per phase plus a cost on turning the hand,
    swinging the elbow or twisting the forearm between phases), then smoothed over the loop, so the arms
    follow the rigid shovel without jumps.
  - Phases: 1 ready; 2-3 the blade lowered; 4 it meets the ground; 5-6 pushed in, weight on it (the dig
    sound at 6); 7-8 levered (the top hand pushes down); 9 the load breaks out; 10 lifted; 11 swung to
    his right; 12 thrown (the blade turns over, the soil leaves); 13 follow-through; 14-15 back to the
    ready. Played backwards (fill) he scoops from the pile on his right and puts it down in front.

Run the B4 wrapper from the repository root (add "quick" for the checks only):
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/actions/b4_dig.py
then:  py -3 art/hoplite/actions/b4_dig/compose_facing_sheet.py
"""

import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402
import b3_common as b3  # noqa: E402
import b2_dig as d2  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
QUICK = "quick" in ARGS
STATE = "dig"
PHASES = 15
# body per key phase: lean (deg, + forward), chest turn (deg, + right shoulder forward), knee bend (pelvis
# down, m), weight (pelvis forward, m) and gaze (deg, + up); phases between follow a smooth loop
BODY_KEYS = {1: {"lean": 24.0, "twist": 6.0, "drop": 0.05, "shift": 0.00, "gaze": -30.0},
             4: {"lean": 38.0, "twist": 8.0, "drop": 0.10, "shift": 0.03, "gaze": -40.0},
             6: {"lean": 46.0, "twist": 8.0, "drop": 0.14, "shift": 0.05, "gaze": -42.0},
             8: {"lean": 44.0, "twist": 2.0, "drop": 0.15, "shift": -0.03, "gaze": -40.0},
             10: {"lean": 34.0, "twist": -8.0, "drop": 0.10, "shift": -0.02, "gaze": -28.0},
             12: {"lean": 18.0, "twist": -30.0, "drop": 0.05, "shift": 0.02, "gaze": -12.0},
             14: {"lean": 22.0, "twist": -6.0, "drop": 0.05, "shift": 0.00, "gaze": -24.0}}
# shovel per key phase: blade tip (forward, right, up from the stance centre on the ground, m; below 0 =
# in the soil), shaft elevation and heading from the top toward the blade (deg; heading + toward his
# right) and the blade's roll (deg; 0 = scoop face on the blade's upper side, + turns it over toward his
# right)
SHOVEL_KEYS = {1: {"tip": (0.88, 0.10, 0.20), "elev": -45.0, "azim": 15.0, "roll": 0.0},
               3: {"tip": (0.87, 0.10, 0.06), "elev": -48.0, "azim": 15.0, "roll": 0.0},
               5: {"tip": (0.86, 0.10, -0.04), "elev": -50.0, "azim": 15.0, "roll": 0.0},
               6: {"tip": (0.86, 0.10, -0.08), "elev": -52.0, "azim": 15.0, "roll": 0.0},
               7: {"tip": (0.87, 0.10, -0.07), "elev": -46.0, "azim": 15.0, "roll": 0.0},
               8: {"tip": (0.88, 0.10, -0.04), "elev": -40.0, "azim": 15.0, "roll": 0.0},
               9: {"tip": (0.90, 0.12, 0.08), "elev": -32.0, "azim": 18.0, "roll": 0.0},
               10: {"tip": (0.86, 0.20, 0.32), "elev": -24.0, "azim": 25.0, "roll": 0.0},
               11: {"tip": (0.70, 0.48, 0.55), "elev": -15.0, "azim": 45.0, "roll": 15.0},
               12: {"tip": (0.52, 0.72, 0.75), "elev": -10.0, "azim": 70.0, "roll": 45.0},
               13: {"tip": (0.48, 0.72, 0.70), "elev": -14.0, "azim": 72.0, "roll": 60.0},
               14: {"tip": (0.66, 0.50, 0.50), "elev": -28.0, "azim": 50.0, "roll": 30.0},
               15: {"tip": (0.80, 0.25, 0.32), "elev": -38.0, "azim": 28.0, "roll": 10.0}}
# around each key the line is searched (the tip's height kept) for one both hands reach with the shaft
# clear of the body; the solved keys then make the smooth loop
KEY_SEARCH = {"tip_m": (-0.10, -0.05, 0.0, 0.05, 0.10), "elev_deg": (-8.0, -4.0, 0.0, 4.0, 8.0),
              "azim_deg": (-16.0, -8.0, 0.0, 8.0, 16.0), "reach_m": 0.52, "arm_checks": 8, "arm_weight": 1.0}
SHOVEL = dict(d2.SHOVEL, length=1.30)     # 10 cm longer than B2's, a long-handled spade
# the left hand on the top of the shaft, over it (the back of the hand up, pressing down); the right hand
# lower down, under it (palm up, carrying the load); both thumbs toward the blade. Grips in m down the
# shaft from its top; the right hand is 0.28 m below the left, as in B2 (a wider spacing puts the lower
# hand out of reach while the shaft is steep).
GRIP_AT = {"l": 0.06, "r": 0.34}
HAND_SIDE = {"l": 1.0, "r": -1.0}         # which side of the shaft each hand is on: +1 over it, -1 under it
HAND_ROLL_WINDOW = 35.0                   # deg a hand may turn off its side in the key search
GRIP_FAMILY = 60.0                        # deg a hand may turn off its side in the loop before it costs
POLE = {"r": (-0.3, 1.0, -0.6), "l": (0.2, -1.0, -0.8)}      # preferred elbow directions (fwd, right, up)
PATH_STEP = 10.0                          # deg grid of hand turns and elbow swivels for arm_path
# per deg past the family; per deg^2 of hand turn, elbow swing or forearm twist between phases
PATH_WEIGHTS = {"side": 0.2, "roll": 0.01, "swivel": 0.04, "twist": 0.03}
HARMONICS = 3
SLING_DOWN = 0.10                         # m the board hangs below the sling's standing place
# Counter-pitch range for the back shield. The original B3 fixed quarter-turn
# left it nearly horizontal during the bend; these limits remained collision-free.
PITCH_MIN_DEG, PITCH_MAX_DEG = -75.0, -45.0


def back_pitch_deg(chest, sling, strap_prop):
    """Counter the bent spine so the board stays tall in world space.

    The pre-pitch board is `chest @ sling @ strap_prop.inverted()`. Rotation about
    the sling X axis changes its +Z long axis along the board's local +Y/+Z
    plane. atan2 chooses the pitch that maximizes that long axis's world Z.
    Clamp it to the collision-cleared -45..-75-degree range: standing phases
    need less counter-pitch than the fully bent digging phases.
    """
    base = (chest @ sling @ strap_prop.inverted()).to_3x3()
    desired = math.degrees(math.atan2(base.col[1].z, base.col[2].z))
    return max(PITCH_MIN_DEG, min(PITCH_MAX_DEG, desired))


def back_pitch(chest, sling, strap_prop):
    return Matrix.Rotation(math.radians(back_pitch_deg(chest, sling, strap_prop)), 4, "X")
SLING_OUT_MAX = 0.20                      # m the board may stand off the back at most
SOIL_ON = range(8, 12)                    # the load on the blade
CLODS_ON = (12, 13)                       # the soil in the air
NAMES = {1: "ready", 2: "lower", 3: "lower", 4: "blade in", 5: "push", 6: "push", 7: "lever", 8: "lever",
         9: "break out", 10: "lift", 11: "swing", 12: "throw", 13: "follow", 14: "back", 15: "back"}


# --------------------------------------------------------------------------- smooth loops

def hermite_loop(keys, period=PHASES):
    """Values at phases 1..period through the keyed ones (dict phase -> array): a closed cubic Hermite
    curve whose tangents are the neighbouring keys' slopes (Catmull-Rom on uneven spacing)."""
    ks = sorted(keys)
    vals = {k: np.asarray(v, dtype=float) for k, v in keys.items()}
    n = len(ks)
    out = {}
    for i, k1 in enumerate(ks):
        k0, k2, k3 = ks[i - 1], ks[(i + 1) % n], ks[(i + 2) % n]
        t0 = k0 - (period if k0 >= k1 else 0)
        t2 = k2 + (period if k2 <= k1 else 0)
        t3 = k3 + (period if k3 <= k1 else 0)
        t3 = t3 + (period if t3 < t2 else 0)
        m1 = (vals[k2] - vals[k0]) / (t2 - t0)
        m2 = (vals[k3] - vals[k1]) / (t3 - k1)
        span = t2 - k1
        for t in range(k1, int(t2)):
            s = (t - k1) / span
            h00, h10, h01, h11 = 2 * s ** 3 - 3 * s ** 2 + 1, s ** 3 - 2 * s ** 2 + s, -2 * s ** 3 + 3 * s ** 2, s ** 3 - s ** 2
            out[(t - 1) % period + 1] = h00 * vals[k1] + h10 * span * m1 + h01 * vals[k2] + h11 * span * m2
    return [out[k] for k in range(1, period + 1)]


def shovel_frame(centre, spec):
    """World frame of the shovel (its own frame: +Z from the top of the shaft to the blade tip, +Y the
    scoop face) for a (tip forward, right, up, elevation, heading, roll) spec, the tip from the stance
    centre."""
    fwd, right, up = b2.FRONT, b2.RIGHT, b2.UP
    tip = centre + fwd * spec[0] + right * spec[1] + up * spec[2]
    e, a, r = (math.radians(v) for v in spec[3:6])
    heading = fwd * math.cos(a) + right * math.sin(a)
    z = (heading * math.cos(e) + up * math.sin(e)).normalized()
    y0 = (up - z * up.dot(z)).normalized()            # scoop face: the blade's upper side
    y = (Quaternion(z, r) @ y0).normalized()
    rot = Matrix((y.cross(z), y, z)).transposed()
    return Matrix.Translation(tip - z * SHOVEL["length"]) @ rot.to_4x4()


# --------------------------------------------------------------------------- body

def body_pose(ctx, refs, base, spec):
    """The standing guard with the keyed knee bend, weight, lean, chest turn and gaze, feet planted."""
    b1.apply_pose(ctx, base)
    pb = ctx.rig.pose.bones["pelvis"]
    to_rig = ctx.rig.matrix_world.inverted().to_3x3()
    pb.matrix = Matrix.Translation(to_rig @ (b2.FRONT * spec["shift"] - b2.UP * spec["drop"])) @ pb.matrix
    bpy.context.view_layer.update()
    pose = b1.place_feet(ctx, b1.capture(ctx.rig), dict(refs["canonical_ankles"]))
    pose = b1.set_lean(ctx, pose, spec["lean"])
    pose = b1.set_twist(ctx, pose, spec["twist"])
    return b1.set_gaze(ctx, pose, spec["gaze"])


# --------------------------------------------------------------------------- arms

def pole_dir(side):
    v = Vector(POLE[side])
    return (b2.FRONT * v[0] + b2.RIGHT * v[1] + b2.UP * v[2]).normalized()


def palm_side_angle(ctx, side):
    """Angle (rad) about the socket's +Z, from its +X, of the direction from the shaft to the middle of the
    hand (the wrist to the middle knuckle): the side of the shaft the hand is on."""
    bones = ctx.rig.data.bones
    mid = bones[f"hand_{side}"].matrix_local.inverted() @ bones[f"middle_01_{side}"].head_local
    p = b2.palm_socket(side).inverted() @ (mid * 0.5)
    return math.atan2(p.y, p.x)


def hand_rots(frame, roll_list):
    """World socket rotations (N, 3, 3) at a grip: the shovel's own axes turned by each roll about +Z."""
    base = np.array(b2._np(frame.to_3x3()))
    r = np.radians(np.asarray(roll_list, dtype=float))
    rz = np.zeros((len(r), 3, 3))
    rz[:, 0, 0], rz[:, 0, 1], rz[:, 1, 0], rz[:, 1, 1], rz[:, 2, 2] = np.cos(r), -np.sin(r), np.sin(r), np.cos(r), 1.0
    return base @ rz


def side_roll(frame, side, phi):
    """The roll (deg) that puts the hand on its side of the shaft (HAND_SIDE): its palm-side direction
    along the part of world up across the shaft, or against it."""
    rot = frame.to_3x3()
    z = rot.col[2].normalized()
    want = (b2.UP - z * b2.UP.dot(z)).normalized() * HAND_SIDE[side]
    return math.degrees(math.atan2(want.dot(rot.col[1]), want.dot(rot.col[0])) - phi)


def hand_search(ctx, pose, side, frame, roll0):
    """Best roll within HAND_ROLL_WINDOW of roll0 and elbow swivel for one hand (nothing applied); its cost."""
    b1.apply_pose(ctx, pose)
    grip = frame @ Vector((0.0, 0.0, GRIP_AT[side]))
    rolls = np.arange(roll0 - HAND_ROLL_WINDOW, roll0 + HAND_ROLL_WINDOW + 0.1, 5.0)
    _n, val = b2.shaft_search(ctx, side, grip, hand_rots(frame, rolls), pole_dir(side), np.arange(-180.0, 180.0, 5.0),
                              pole_weight=0.4, limit=b2.WRIST_LIMIT - 0.5)
    return float(val["cost"])


def key_line(ctx, pose, centre, spec, phi):
    """The shovel at a key phase: around the keyed blade tip (its height kept), elevation and heading, the
    line whose grips both shoulders reach with the shaft clear of the body (as b2_dig.shaft_line), the
    best few re-scored with both arms solved at their sides of the shaft. Returns the solved spec."""
    b1.apply_pose(ctx, pose)
    mw = ctx.rig.matrix_world
    sh = {s: mw @ ctx.rig.pose.bones[f"upperarm_{s}"].head for s in "rl"}
    tree = d2.body_tree(ctx)
    cands = []
    for dfw in KEY_SEARCH["tip_m"]:
        for drt in KEY_SEARCH["tip_m"]:
            for de in KEY_SEARCH["elev_deg"]:
                for da in KEY_SEARCH["azim_deg"]:
                    v = [spec[0] + dfw, spec[1] + drt, spec[2], spec[3] + de, spec[4] + da, spec[5]]
                    m = shovel_frame(centre, v)
                    top, tip = m @ Vector((0.0, 0.0, 0.0)), m @ Vector((0.0, 0.0, SHOVEL["length"]))
                    cost = 0.0
                    for side in "rl":
                        d = ((m @ Vector((0.0, 0.0, GRIP_AT[side]))) - sh[side]).length
                        cost += 2000.0 * max(0.0, d - KEY_SEARCH["reach_m"]) + 500.0 * max(0.0, 0.20 - d)
                    cost += 3000.0 * d2.shaft_intrusion(tree, top, tip)
                    cost += 20.0 * math.hypot(dfw, drt) + abs(de) / 10.0 + abs(da) / 15.0
                    cands.append((cost, v))
    cands.sort(key=lambda c: c[0])
    best = None
    for cost, v in cands[:KEY_SEARCH["arm_checks"]]:
        m = shovel_frame(centre, v)
        total = cost + KEY_SEARCH["arm_weight"] * sum(hand_search(ctx, pose, s, m, side_roll(m, s, phi[s])) for s in "rl")
        if best is None or total < best[0]:
            best = (total, v)
    return best[1]


def grid_costs(ctx, pose, frame, side, rolls, swivels):
    """The arm's cost (b2.arm_cost) and forearm twist for every roll of the hand on the shaft and elbow
    swivel: two (R, S) arrays."""
    rig = ctx.rig
    b1.apply_pose(ctx, pose)
    rest = b2.arm_rest(rig, side)
    p_rot, p_t = b2._socket_np(side)
    inv = rig.matrix_world.inverted()
    inv_r, inv_t = b2._np(inv.to_3x3()), np.array(inv.translation)
    shoulder = np.array(rig.pose.bones[f"upperarm_{side}"].head)
    pole_a = np.array((inv.to_3x3() @ pole_dir(side)).normalized())
    grip = np.array(frame @ Vector((0.0, 0.0, GRIP_AT[side])))
    rots = hand_rots(frame, rolls)
    hand_rot = inv_r @ rots @ p_rot.T
    wrist = (grip - (rots @ p_rot.T @ p_t)) @ inv_r.T + inv_t
    c = b2.arm_candidates(rest, shoulder, wrist, hand_rot, pole_a, b2.torso_frame(ctx), swivels, 100.0)
    return b2.arm_cost(c, 0.4, b2.WRIST_LIMIT - 0.5), np.asarray(c["twist"])


def angdiff(a, b):
    return np.abs((np.asarray(a) - np.asarray(b) + 180.0) % 360.0 - 180.0)


def arm_path(ctx, poses, frames, side, nominal):
    """The hand's roll on the shaft and the elbow's swivel for every phase of the loop, chosen together by
    dynamic programming over the loop unrolled twice: each phase's arm cost, a soft preference for the
    hand's side of the shaft (past GRIP_FAMILY of `nominal`), and a cost on turning the hand, swinging the
    elbow or twisting the forearm between neighbouring phases, so the arm does not flip between equally
    good solutions. Returns [(roll, swivel)] per phase."""
    rolls = np.arange(-180.0, 180.0, PATH_STEP)
    swivels = np.arange(-180.0, 180.0, PATH_STEP)
    n = len(poses)
    unary, twists = [], []
    for k, (pose, frame) in enumerate(zip(poses, frames)):
        cost, twist = grid_costs(ctx, pose, frame, side, rolls, swivels)
        cost = cost + PATH_WEIGHTS["side"] * np.maximum(0.0, angdiff(rolls, nominal[k]) - GRIP_FAMILY)[:, None]
        unary.append(cost.reshape(-1))
        twists.append(twist.reshape(-1))
    rr, ss = np.meshgrid(rolls, swivels, indexing="ij")
    rr, ss = rr.reshape(-1), ss.reshape(-1)
    trans = (PATH_WEIGHTS["roll"] * angdiff(rr[:, None], rr[None, :]) ** 2
             + PATH_WEIGHTS["swivel"] * angdiff(ss[:, None], ss[None, :]) ** 2)
    value, back = unary[0].copy(), []
    for step in range(1, 2 * n):
        tw0, tw1 = twists[(step - 1) % n], twists[step % n]
        total = value[:, None] + trans + PATH_WEIGHTS["twist"] * angdiff(tw0[:, None], tw1[None, :]) ** 2
        idx = total.argmin(axis=0)
        back.append(idx)
        value = total[idx, np.arange(len(idx))] + unary[step % n]
    j = int(value.argmin())
    path = [j]
    for idx in reversed(back):
        j = int(idx[j])
        path.append(j)
    path = path[::-1]                                  # states for steps 0..2n-1
    out = [None] * n
    for step in range(n // 2, n // 2 + n):             # the middle lap
        out[step % n] = (float(rr[path[step]]), float(ss[path[step]]))
    return out


def loop_smooth(values, harmonics=HARMONICS):
    """b3_common.cyclic_smooth for an angle that may wind a whole turn over the loop: the winding is taken
    out as a steady ramp, the rest smoothed, and the ramp put back."""
    x = np.degrees(np.unwrap(np.radians(np.asarray(values, dtype=float))))
    n = len(x)
    close = (x[0] - x[-1] + 180.0) % 360.0 - 180.0      # the step from the last phase back to the first
    wind = 360.0 * round((x[-1] - x[0] + close) / 360.0)
    ramp = wind * np.arange(n) / n
    return b3.cyclic_smooth(x - ramp, harmonics, angle=False) + ramp


def wrist_swing(ctx, side):
    """The wrist's flexion and deviation from its straight line (deg; twist about the hand is free): the
    right hand from the power grip's straight channel, the left from the rest relation to the forearm."""
    if side == "r":
        return b2.wrist_bend(ctx, "r")
    lo, ha = ctx.rig.pose.bones["lowerarm_l"], ctx.rig.pose.bones["hand_l"]
    now = lo.matrix.to_quaternion().inverted() @ ha.matrix.to_quaternion()
    rest = lo.bone.matrix_local.to_quaternion().inverted() @ ha.bone.matrix_local.to_quaternion()
    return b2.swing_deg(rest.inverted() @ now)


def hand_fixed(ctx, pose, side, frame, roll, swivel):
    """Solve and apply one arm at a given roll and swivel. Returns the pose and a report."""
    b1.apply_pose(ctx, pose)
    grip = frame @ Vector((0.0, 0.0, GRIP_AT[side]))
    _n, val = b2.shaft_search(ctx, side, grip, hand_rots(frame, [roll]), pole_dir(side), [swivel])
    b2.apply_arm(ctx, side, val)
    socket = ctx.rig.matrix_world @ ctx.rig.pose.bones[f"hand_{side}"].matrix @ b2.palm_socket(side)
    return b1.capture(ctx.rig), {"roll_deg": round(roll, 1), "swivel_deg": round(swivel, 1),
                                 "wrist_bend_deg": round(wrist_swing(ctx, side), 2),
                                 "grip_miss_mm": round((socket.translation - grip).length * 1000, 1),
                                 "forearm_twist_deg": round(float(val["twist"]), 1),
                                 "elbow_bend_deg": round(float(val["bend"]), 1)}


def bone_steps(phases):
    """Each bone's largest turn between neighbouring phases of the loop (deg) and where."""
    worst = {}
    for i in range(PHASES):
        a, b = phases[i], phases[(i + 1) % PHASES]
        for n in a:
            d = math.degrees(a[n][0].rotation_difference(b[n][0]).angle)
            d = min(d, 360.0 - d)
            if d > worst.get(n, (0.0, 0))[0]:
                worst[n] = (round(d, 1), f"{i + 1}-{(i + 1) % PHASES + 1}")
    return dict(sorted(worst.items(), key=lambda kv: -kv[1][0]))


# --------------------------------------------------------------------------- build

def main():
    ctx = b1.Ctx()
    assert ctx.uniform, "open the uniform-scale base"
    b2.attach_spear_to_palm(ctx)
    refs = b1.references(ctx)
    canon = refs["canonical_ankles"]
    centre = (Vector(canon["l"]) + Vector(canon["r"])) / 2.0
    centre.z = b1.GROUND_Z

    names = ("lean", "twist", "drop", "shift", "gaze")
    body_vals = hermite_loop({k: [v[n] for n in names] for k, v in BODY_KEYS.items()})
    bodies = [body_pose(ctx, refs, refs["guard_pose"], dict(zip(names, v))) for v in body_vals]
    phi = {s: palm_side_angle(ctx, s) for s in "rl"}
    solved = {k: key_line(ctx, bodies[k - 1], centre, [*v["tip"], v["elev"], v["azim"], v["roll"]], phi)
              for k, v in SHOVEL_KEYS.items()}
    frames = [shovel_frame(centre, v) for v in hermite_loop(solved)]

    first, smooth = {}, {}
    for s in "rl":
        first[s] = arm_path(ctx, bodies, frames, s, [side_roll(f, s, phi[s]) for f in frames])
        smooth[s] = (loop_smooth([r for r, _w in first[s]]), loop_smooth([w for _r, w in first[s]]))
    phases, arms = [], []
    for k, (pose, frame) in enumerate(zip(bodies, frames)):
        rep = {}
        for s in "rl":
            pose, rep[s] = hand_fixed(ctx, pose, s, frame, smooth[s][0][k], smooth[s][1][k])
        phases.append(pose)
        arms.append(rep)

    # objects: the shovel, the shield on his back, the soil; the spear is not carried
    d2.SHOVEL = SHOVEL
    shovel = d2.make_shovel(ctx)
    shovel.name = "B3_Shovel"
    lump = d2.make_blob(ctx, "B3_Soil_Lump", d2.SOIL["lump"], 3)
    clods = [d2.make_blob(ctx, f"B3_Soil_Clod_{j}", (0.035 + 0.01 * (j % 3),) * 3, 10 + j) for j in range(d2.SOIL["clods"])]
    spear, shield = ctx.props[b2.SPEAR], ctx.props[b2.SHIELD]
    sling = b2.L(b2.GEAR["body_sockets"]["upper_back_shield_sling"])
    strap_prop = b2.L(b2.STRAP_PROP)
    inv = ctx.rig.matrix_world.inverted()
    # the sling holds the board clear of the standing body; bent over, his back rounds into it, so the
    # board stands off the back by the least distance (one for the whole loop) that clears every phase
    others = [o for o in ctx.skinned if o.name not in b2.INSIDE_HEAD] + [ctx.props[b1.HELMET]]
    stand_off = 0.0
    for pose in phases:
        b1.apply_pose(ctx, pose)
        chest = ctx.rig.matrix_world @ ctx.rig.pose.bones["spine_03"].matrix
        pitch = back_pitch(chest, sling, strap_prop)
        while stand_off < SLING_OUT_MAX:
            shield.matrix_world = chest @ sling @ Matrix.Translation((0.0, stand_off, -SLING_DOWN)) @ pitch @ strap_prop.inverted()
            bpy.context.view_layer.update()
            if not any(b2.overlap_count(shield, o) for o in others):
                break
            stand_off += 0.005
    mats = {shovel: [], shield: [], lump: [], **{c: [] for c in clods}}
    visible = {spear: [False] * PHASES, lump: [], **{c: [] for c in clods}}
    length, blade_h = SHOVEL["length"], SHOVEL["blade"][1]
    throw_from = frames[CLODS_ON[0] - 1] @ Vector((0.0, 0.0, length - blade_h * 0.45))
    throw_dir = (frames[CLODS_ON[0] - 1].to_3x3().col[2] + b2.RIGHT * 0.6).normalized()
    pitches = []
    for i, pose in enumerate(phases):
        k = i + 1
        b1.apply_pose(ctx, pose)
        mats[shovel].append(inv @ frames[i])
        chest = ctx.rig.matrix_world @ ctx.rig.pose.bones["spine_03"].matrix
        pitches.append(round(back_pitch_deg(chest, sling, strap_prop), 2))
        mats[shield].append(inv @ chest @ sling @ Matrix.Translation((0.0, stand_off, -SLING_DOWN))
                            @ back_pitch(chest, sling, strap_prop)
                            @ strap_prop.inverted())
        blade = frames[i] @ Matrix.Translation((0.0, d2.SOIL["lump"][1] + 0.01, length - blade_h * 0.45))
        mats[lump].append(inv @ blade)
        visible[lump].append(k in SOIL_ON)
        for j, c in enumerate(clods):
            t = (j + 1) / len(clods) * (0.5 if k == CLODS_ON[0] else 1.0)
            spot = throw_from + throw_dir * (0.15 + 0.7 * t) + b2.UP * (0.25 * math.sin(math.pi * t) - 0.3 * t * t)
            mats[c].append(inv @ Matrix.Translation(spot))
            visible[c].append(k in CLODS_ON)
    extras = b2.PhaseObjects(ctx, mats, visible)

    ppm = b2.game_ppm(ctx, refs["guard_pose"])
    body_objs = [o for o in ctx.skinned if o.name not in (b2.ARMS_MESH, b2.SLEEVE["l"], b2.SLEEVE["r"]) + b2.INSIDE_HEAD]
    arms_obj = next(o for o in ctx.skinned if o.name == b2.ARMS_MESH)
    overlaps, tips = {}, []
    for i, pose in enumerate(phases):
        b1.apply_pose(ctx, pose)
        extras(i)
        o = {"shovel_body": {x.name: n for x in body_objs + [ctx.props[b1.HELMET]] if (n := b2.overlap_count(shovel, x))},
             "shield_body": {x.name: n for x in body_objs + [arms_obj, ctx.props[b1.HELMET]]
                             if (n := b2.overlap_count(shield, x))},
             "shovel_shield": b2.overlap_count(shovel, shield)}
        overlaps[i + 1] = {key: v for key, v in o.items() if v}
        tips.append(frames[i] @ Vector((0.0, 0.0, length)))
    extras.restore()
    tip = np.array([list(t) for t in tips])
    tip_step = np.linalg.norm(np.roll(tip, -1, axis=0) - tip, axis=1) * ppm
    tip_kink = np.linalg.norm(np.roll(tip, -1, axis=0) - 2 * tip + np.roll(tip, 1, axis=0), axis=1) * ppm
    wrists = {s: [a[s]["wrist_bend_deg"] for a in arms] for s in "rl"}
    elbows = {s: {k: v for k, v in b3.elbow_path(ctx, phases, s).items() if k != "step_mm"} for s in "rl"}
    steps = bone_steps(phases)
    checks = {"arms": {k + 1: a for k, a in enumerate(arms)},
              "grip": {"right_wrist_deg_max": max(wrists["r"]), "left_wrist_deg_max": max(wrists["l"]),
                       "grip_miss_mm_max": max(max(a["r"]["grip_miss_mm"], a["l"]["grip_miss_mm"]) for a in arms),
                       "left": "over the shaft near its top", "right": "under the shaft, lower down"},
              "shovel_tip_height_mm": [round((t.z - b1.GROUND_Z) * 1000, 1) for t in tips],
              "shovel_tip_step_px": [round(float(v), 1) for v in tip_step],
              "shovel_tip_kink_px_max": round(float(tip_kink.max()), 1), "elbow_path": elbows,
              "bone_step_deg_max": dict(list(steps.items())[:6]), "overlap_pairs": overlaps,
              "lowest_point_mm": [b1.lowest_mm(ctx, q) for q in phases], "shield_stand_off_m": round(stand_off, 3),
              "game_px_per_m": round(ppm, 2), "shield_pitch_deg": pitches}
    print("## solved keys", {k: [round(float(x), 3) for x in v] for k, v in solved.items()})
    print("## grip", checks["grip"])
    print("## wrists", wrists)
    print("## misses", [(a["r"]["grip_miss_mm"], a["l"]["grip_miss_mm"]) for a in arms])
    print("## path", {s: [(round(r), round(w)) for r, w in first[s]] for s in "rl"})
    print("## rolls smooth", {s: [round(float(v)) for v in smooth[s][0]] for s in "rl"})
    print("## swivels smooth", {s: [round(float(v)) for v in smooth[s][1]] for s in "rl"})
    print("## twists", {s: [a[s]["forearm_twist_deg"] for a in arms] for s in "rl"})
    print("## tip heights", checks["shovel_tip_height_mm"])
    print("## tip steps px", checks["shovel_tip_step_px"], "kink max", checks["shovel_tip_kink_px_max"])
    print("## elbows", elbows)
    print("## bone steps", checks["bone_step_deg_max"])
    print("## overlaps", overlaps)
    print("## lowest", checks["lowest_point_mm"], "shield stand-off", stand_off)
    if QUICK:
        return
    meta = {"base": b2.BASE.name, "grip_file": b2.GRIP_FILE.name, "body_keys": {str(k): v for k, v in BODY_KEYS.items()},
            "shovel_keys": {str(k): v for k, v in SHOVEL_KEYS.items()},
            "shovel_keys_solved": {str(k): [round(float(x), 3) for x in v] for k, v in solved.items()},
            "grip_at_m": GRIP_AT, "shovel": SHOVEL, "path_weights": PATH_WEIGHTS, "checks": checks,
            "objects_armature_space_4x4_row_major": {o.name: [[round(v, 6) for row in m for v in row] for m in seq]
                                                     for o, seq in mats.items()},
            "visible": {o.name: flags for o, flags in visible.items()},
            "gear": "no spear (hidden); shield on the back (gear upper_back_shield_sling on spine_03, "
                    f"{SLING_DOWN} m lower, {stand_off:.3f} m off the back)",
            "carrier": "slots 482-601, 15 phases x 8 facings, delay 3, 1-15 loop (fill 15-1), sound at phase 6"}
    b2.save_state(STATE, {"Hoplite_B3_Dig_Phases": (list(range(1, PHASES + 1)), phases)}, meta)
    labels = [f"{k}  {NAMES[k]}" for k in range(1, PHASES + 1)]
    block = b1.render_views(ctx, STATE, phases, labels, ppm={"g1": ppm, "g3": ppm}, hook=extras)
    b1.PPM["mp4"] = 200.0
    seq = [(k, 4) for k in range(PHASES)] * 2 + [(k, 4) for k in reversed(range(PHASES))] * 2
    movie = b1.render_mp4(ctx, STATE, phases, seq, loops=1, name="b3_dig", hook=extras)
    extras.restore()
    notes = [f"Shovel in place of the spear (hidden); shield on his back. Left hand over the shaft at its top on his "
             f"hip, right hand under it lower down, both thumbs toward the blade. Wrists at most: right "
             f"{checks['grip']['right_wrist_deg_max']:.0f} deg, left {checks['grip']['left_wrist_deg_max']:.0f} deg from "
             f"straight; grips within {checks['grip']['grip_miss_mm_max']:.0f} mm.",
             f"The shovel follows keyed places through a smooth loop: blade tip step per phase "
             f"{min(checks['shovel_tip_step_px']):.0f}-{max(checks['shovel_tip_step_px']):.0f} game px. Elbows' largest "
             f"step: right {elbows['r']['step_mm_max']} mm, left {elbows['l']['step_mm_max']} mm.",
             "1 ready, 2-3 lower, 4 blade in, 5-6 push (dig sound at 6), 7-8 lever, 9 break out, 10 lift, 11 swing, "
             "12 throw, 13 follow, 14-15 back. Movie: dig twice (1-15), then fill twice (15-1), 4 updates per entry, "
             "40 fps."]
    b1.write_render_manifest(STATE, [block], {"title": "Hoplite B3 dig and fill moat: 15 phases (carrier 482-601)",
                                              "notes": notes, "movie": movie, "per_row": 15})


if __name__ == "__main__":
    main()
