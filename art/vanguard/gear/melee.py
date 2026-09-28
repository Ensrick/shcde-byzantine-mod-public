"""Look 2's sword attacks, reworked (NOTES.md, "The sword attacks"). The author (2026-09-27, relayed by the lead): "The
sword swings on the Vanguard are a bit weak looking. He swings slow, and doesn't follow through, the stab he doesn't
telegraph enough and pull back enough before the thrust". The lead: the swing with a clear wind-up (the sword back,
the torso coiled), a fast strike (the big change in one or two phases about the contact), a strong follow-through
(the blade well past the contact line, the torso still turning, the weight onto the front foot), then the recovery;
the stab with a visible pull-back (the sword arm drawn back, the shoulder turned away, the weight sunk onto the back
foot, held a beat), then a fast thrust to full reach with the shoulder driving and the front foot lunging, a brief
hold at full reach, and the recovery. Spacing gives the speed: few phases in the fast part, held ones in the
anticipation and the settle. The wrists stay natural, the shield arm guards and moves with him, nothing crosses.

The carrier's melee (CARRIER_SKIRMISHER.md, state 106): the thrust is variant A (phases 1-16), the swing variant B
(17-32), 4 updates (0.1 s) a phase; the target's hit sound comes as the counter reaches 11, so the contact is phase
12 of each. Both keep that timing, and both start and end on the current guard exactly (phases 1 and 16 of each).

Each attack is built on the current one (Vanguard_Sword_Thrust or _Swing: build_melee_b3.py's), retimed (PLAN's
"time": the time in it each phase takes its body from, which also brings its stepping lead foot), with layers on top:
  - the torso: a turn about the vertical ("coil", degrees: - the sword shoulder back, + driving it forward) and a lean
    ("lean", + forward), shared over the pelvis and spine (COIL_SHARE), the neck and head turned back by the same, so
    his eyes stay on the target;
  - the weight: the pelvis moved ("shift": forward, up m), both feet held where the current attack has them (leg IK),
    the lead foot stepping further ("step");
  - the sword arm: at key phases (KEYS) held weapon-led (b2.place_spear_line with the Vanguard's power grip: the
    straightest wrist for the grip there and a blade within a cone of the one asked for), the elbow within SWIVEL of
    the current attack's own at that time (or of a direction the key names) and the forearm's twist in a range, so no
    phase flips the arm over by chance. The thrust (drawn back, held, at full reach) keeps the current thrust's way
    of moving: each key is kept as its change to the current arm, and between the keys (ARM) the current arm at that
    phase's time carries the keys' changes eased from one to the next. The swing is keyed through its wind-up, strike
    and follow-through, its keys' own arms eased into each other between them ("blend"): the current swing wound up
    with the elbow up beside his head, and the look-2 war helmet is wider than that, so its sleeve went into the
    helmet at phases 20-26; here the sword is wound back over his right shoulder with the elbow out to his side, and
    comes over on his right, the forearm turning over into the hit (26 to 27);
  - the shield: held on the left forearm as at the guard (the current swing's path let it drift up to 9 cm off the
    arm, the sleeve through its face), the shield arm raised forward and out a few degrees ("guard") where the lunge
    brings the lead leg up under it.

Written at render time in place of the two actions and the melee shield's path (renamed <name>_Sol until any save):

  import melee               # vanguard_gear.install does this in look 2
  melee.install()
"""
import math

import bpy
import numpy as np
from bpy.app.handlers import persistent
from mathutils import Matrix, Quaternion, Vector

import core_common as c                          # noqa: E402  (art/vanguard, on the path through kits)
import b2_common as b2                           # noqa: E402  (on the path through core_common)
import right_hold                                # noqa: E402

TAG = "vanguard_melee"
ACTIONS = {"thrust": ("Vanguard_Sword_Thrust", 1), "swing": ("Vanguard_Sword_Swing", 17)}
SHIELD, SHIELD_PATH = "Vanguard_Kite_Shield_Melee", "Vanguard_Kite_Shield_Melee_Path"
FRONT, RIGHT, UP = Vector((0.0, -1.0, 0.0)), Vector((-1.0, 0.0, 0.0)), Vector((0.0, 0.0, 1.0))
COIL_SHARE = {"pelvis": 0.2, "spine_01": 0.25, "spine_02": 0.25, "spine_03": 0.3}
LEAN_SHARE = {"spine_01": 0.3, "spine_02": 0.35, "spine_03": 0.35}
HEAD_SHARE = {"neck_01": 0.4, "Head": 0.6}


def uvec(fwd=0.0, right=0.0, up=0.0):
    return FRONT * fwd + RIGHT * right + UP * up


# per phase of a variant (1-16): the time in the current attack its body comes from; the added coil and lean (deg);
# the weight's shift (forward, up m); the front (left) foot's added step forward (m)
PLAN = {
    "thrust": {
        "time": (1, 2.2, 3.6, 5.2, 6.6, 7.5, 8, 8, 8.3, 10, 11, 12, 12.3, 13.8, 15, 16),
        "coil": (0, -1, -3, -5.5, -7.5, -8.5, -9, -9.5, -10, -4, 3, 8, 8, 4, 1, 0),
        "lean": (0, -0.5, -1.5, -2.5, -3, -3.5, -4, -4, -4, 0, 4, 7, 7, 4, 1, 0),
        "shift": ((0, 0), (-0.005, -0.005), (-0.015, -0.013), (-0.028, -0.025), (-0.04, -0.036), (-0.045, -0.042),
                  (-0.047, -0.044), (-0.049, -0.046), (-0.05, -0.048), (-0.01, -0.04), (0.03, -0.035),
                  (0.05, -0.03), (0.05, -0.03), (0.03, -0.02), (0.01, -0.008), (0, 0)),
        "step": (0, 0, 0, 0, 0, 0, 0, 0, 0, 0.02, 0.06, 0.08, 0.08, 0.05, 0.02, 0),
        "guard": ((0, 0),) * 9 + ((3, 2), (8, 3), (7, 8), (7, 6), (7, 6), (8, 3), (0, 0)),
    },
    "swing": {
        "time": (1, 2, 3, 4.2, 5.2, 6, 6.5, 6.8, 7, 8.5, 10, 12, 13, 13.2, 15, 16),
        "coil": (0, -1.5, -4, -6.5, -8.5, -9.5, -10, -10.5, -11, -4, 4, 9, 16, 16, 6, 0),
        "lean": (0, -0.5, -1.5, -2.5, -3, -3.5, -3.5, -4, -4, 0, 5, 9, 15, 15, 5, 0),
        "shift": ((0, 0), (-0.005, -0.005), (-0.015, -0.012), (-0.027, -0.022), (-0.036, -0.031), (-0.04, -0.036),
                  (-0.042, -0.038), (-0.043, -0.04), (-0.045, -0.042), (-0.01, -0.035), (0.03, -0.03),
                  (0.05, -0.03), (0.06, -0.04), (0.06, -0.04), (0.02, -0.015), (0, 0)),
        "step": (0, 0, 0, 0, 0, 0, 0, 0, 0, 0.02, 0.05, 0.07, 0.07, 0.07, 0.03, 0),
        "guard": ((0, 0),) * 9 + ((3, 2), (8, 5), (5, 8), (5, 8), (6, 8), (8, 8), (0, 0)),
    },
}
# the sword arm's keys: the phase it is solved at; the grip (forward, right, up m, where he stands); the blade's
# direction and how far off it (deg) the straightest wrist may take it; the forearm's twist range (deg, as
# b2.arm_candidates counts it: -90 turned palm-down, as the current attacks strike; +90 palm-up); and, where given,
# the direction (forward, right, up) the elbow keeps to instead of the current attack's own
KEYS = {
    "thrust": {
        "P": (6, (-0.24, 0.36, 0.97), (0.93, 0.03, 0.36), 10, (-50.0, -20.0)),     # drawn back, the point on target
        "P2": (9, (-0.28, 0.36, 0.99), (0.94, 0.02, 0.33), 10, (-50.0, -20.0)),    # held a beat, a little more
        "E": (12, (0.70, -0.08, 0.96), (0.90, 0.10, 0.42), 12, (-90.0, -70.0)),    # full reach
        "E2": (13, (0.68, -0.07, 0.96), (0.90, 0.10, 0.42), 12, (-90.0, -60.0)),
    },
    "swing": {
        "W": (6, (-0.12, 0.32, 1.60), (-0.72, 0.30, 0.62), 10, (30.0, 90.0), (-0.3, 1.0, 0.4)),   # wound up over
        "W2": (9, (-0.16, 0.34, 1.58), (-0.80, 0.30, 0.52), 10, (30.0, 90.0), (-0.3, 1.0, 0.4)),  # the shoulder, held
        "M1": (10, (0.10, 0.32, 1.62), (-0.35, 0.30, 0.89), 12, (30.0, 90.0), (0.0, 1.0, 0.2)),   # coming over by his
        "M2": (11, (0.60, 0.10, 1.22), (0.50, 0.10, 0.86), 12, (-90.0, -60.0)),   # over the top, turning over
        "C": (12, (0.74, 0.02, 0.95), (0.85, 0.10, 0.52), 14, (-90.0, -60.0)),    # the hit
        "F": (13, (0.40, 0.18, 0.62), (0.85, 0.20, -0.45), 20, (-90.0, -60.0)),   # past the line, the point low
        "F2": (14, (0.40, 0.20, 0.64), (0.86, 0.20, -0.42), 20, (-90.0, -60.0)),  # the settle
    },
}
SWIVEL = 45.0          # how far (deg) a key's elbow may swing from its direction
# per phase between the keys (the guard, "G", is the current attack's own at phase 1): the keys it goes from and to
# and how far; the arm is the current attack's at that phase's time with the keys' change to it eased between them, or
# with "blend" the two keys' own arms eased into each other
ARM = {
    "thrust": {2: ("G", "P", 0.12), 3: ("G", "P", 0.38), 4: ("G", "P", 0.68), 5: ("G", "P", 0.9),
               7: ("P", "P2", 0.5), 8: ("P", "P2", 0.85), 10: ("P2", "E", 0.3), 11: ("P2", "E", 0.75),
               14: ("E2", "G", 0.4), 15: ("E2", "G", 0.8)},
    "swing": {2: ("G", "W", 0.12, "blend"), 3: ("G", "W", 0.38, "blend"), 4: ("G", "W", 0.68, "blend"),
              5: ("G", "W", 0.9, "blend"), 7: ("W", "W2", 0.5, "blend"), 8: ("W", "W2", 0.85, "blend"),
              15: ("F2", "G", 0.55, "blend")},
}
_STATE = {"on": False, "report": {}}


def _ctx():
    import kits
    return kits._ctx()


def _sol(name):
    return bpy.data.actions.get(name + "_Sol") or bpy.data.actions[name]


def _world(fwd, right, up):
    return uvec(fwd, right, up)


def _layer(ctx, pose, coil, lean, shift, step=0.0, guard=(0.0, 0.0)):
    """`pose` with `coil` and `lean` (deg) shared over the torso, the head turned back by the coil, and the pelvis
    moved by `shift` (forward, up m), both feet held where they were (the left `step` m further forward); the shield
    arm raised forward and out from the shoulder by `guard` (deg)."""
    rig = ctx.rig
    c.b1.apply_pose(ctx, pose)
    mw = rig.matrix_world
    feet = {s: ((mw @ rig.pose.bones[f"foot_{s}"].head).copy(), rig.pose.bones[f"foot_{s}"].matrix.to_quaternion())
            for s in "lr"}
    feet["l"] = (feet["l"][0] + FRONT * step, feet["l"][1])
    pel = rig.pose.bones["pelvis"]
    move = mw.inverted().to_3x3() @ uvec(fwd=shift[0], up=shift[1])
    pel.matrix = Matrix.Translation(move) @ pel.matrix
    bpy.context.view_layer.update()
    for bone, share in COIL_SHARE.items():
        c.b1.rotate_local(rig, bone, Vector((0.0, 0.0, 1.0)), math.radians(coil * share))
    for bone, share in LEAN_SHARE.items():
        c.b1.rotate_local(rig, bone, Vector((1.0, 0.0, 0.0)), math.radians(lean * share))
    for bone, share in HEAD_SHARE.items():
        c.b1.rotate_local(rig, bone, Vector((0.0, 0.0, 1.0)), -math.radians(coil * share))
    for s, (at, rot) in feet.items():
        c.b1.solve_leg(ctx, s, at, rot)
    _guard(rig, *guard)
    return c.b1.capture(rig)


def _guard(rig, flex, out):
    """The shield arm swung forward (flex) and out to his left (out) from the shoulder, in the chest's frame (deg)."""
    pb = rig.pose.bones
    left = (pb["upperarm_l"].head - pb["upperarm_r"].head).normalized()
    if flex:
        c.b1.rotate_local(rig, "upperarm_l", -left, math.radians(flex))
    if out:
        c.b1.rotate_local(rig, "upperarm_l", left.cross(UP).normalized(), math.radians(out))


def _key(ctx, body, grip, axis, cone, twist, elbow=None):
    """The right arm in `body` holding the sword's grip at `grip` (forward, right, up m), the blade within `cone`
    degrees of `axis` (b2.place_spear_line: the straightest wrist, then the nearest blade), the elbow within SWIVEL of
    body's own (or of the direction `elbow`, forward, right, up) and the forearm's twist in the range `twist`. Returns
    (the arm's local rotations, its report)."""
    c.b1.apply_pose(ctx, body)
    pole = right_hold.elbow_dir(ctx.rig) if elbow is None else uvec(*elbow).normalized()
    kept = b2.PALM
    b2.PALM = c.PALM                               # the Vanguard's power grip (as right_hold sets it)
    try:
        pose, got = b2.place_spear_line(ctx, body, _world(*grip), uvec(*axis).normalized(), pole, cone_deg=cone,
                                        cone_step=3.0, axis_weight=1.0,
                                        swivels=np.arange(-SWIVEL, SWIVEL + 0.1, 3.0), twist_range=twist)
    finally:
        b2.PALM = kept
    got.pop("spear", None)
    return {n: pose[n][0].copy() for n in c.b1.ARMS["r"]}, got


def _mix(a, b, t):
    """Local rotations a fraction t of the way from `a` to `b` (the short way round)."""
    out = {}
    for n, qa in a.items():
        qb = b[n].copy()
        if qa.dot(qb) < 0.0:
            qb.negate()
        out[n] = qa.slerp(qb, t)
    return out


def bodies(ctx, attack):
    """The attack's 16 bodies (the current attack retimed, with PLAN's layers; its own sword arm) and the melee
    shield's hold on the left forearm at the guard (phase 1)."""
    rig = ctx.rig
    name, first = ACTIONS[attack]
    plan = PLAN[attack]
    base_action = _sol(name)
    shield = bpy.data.objects[SHIELD]
    path = _sol(SHIELD_PATH)
    scene = bpy.context.scene
    bases = []
    for p in range(1, 17):
        t = first - 1 + plan["time"][p - 1]
        c.ac.play(rig, base_action)
        c.ac.play(shield, path)
        f = math.floor(t)
        scene.frame_set(f, subframe=t - f)
        bases.append(c.b1.capture(rig))
        if p == 1:
            hold = (rig.matrix_world @ rig.pose.bones["lowerarm_l"].matrix).inverted() @ shield.matrix_world
    return [_layer(ctx, bases[p - 1], plan["coil"][p - 1], plan["lean"][p - 1], plan["shift"][p - 1],
                   plan["step"][p - 1], plan["guard"][p - 1]) for p in range(1, 17)], hold


def build_attack(ctx, attack):
    """The attack's 16 poses, the melee shield's world matrices at each, and a report per phase."""
    rig = ctx.rig
    first = ACTIONS[attack][1]
    bodies_, hold = bodies(ctx, attack)
    own = [{n: body[n][0].copy() for n in c.b1.ARMS["r"]} for body in bodies_]    # the current attack's arm
    arms, changes = {"G": own[0]}, {"G": {n: Quaternion() for n in c.b1.ARMS["r"]}}
    keyed, report = {1: "G", 16: "G"}, {}
    for key, (phase, grip, axis, cone, twist, *elbow) in KEYS[attack].items():
        arms[key], got = _key(ctx, bodies_[phase - 1], grip, axis, cone, twist, *elbow)
        changes[key] = {n: own[phase - 1][n].inverted() @ q for n, q in arms[key].items()}
        keyed[phase] = key
        report[f"key {key}"] = {k: v for k, v in got.items() if not hasattr(v, "to_tuple")}
    out = []
    for p in range(1, 17):
        a, b, t, *how = (keyed[p], keyed[p], 0.0) if p in keyed else ARM[attack][p]
        pose = dict(bodies_[p - 1])
        if how == ["blend"]:                           # the keys' own arms eased into each other
            arm = _mix(arms[a], arms[b], t)
        else:                                          # the current arm carrying the keys' changes
            arm = {n: own[p - 1][n] @ q for n, q in _mix(changes[a], changes[b], t).items()}
        for n, q in arm.items():
            pose[n] = (q, pose[n][1])
        out.append(pose)
    shield_world = []
    for p in range(1, 17):
        twist = right_hold.arm_dirs(ctx, out[p - 1])[2]
        c.b1.apply_pose(ctx, out[p - 1])
        shield_world.append(rig.matrix_world @ rig.pose.bones["lowerarm_l"].matrix @ hold)
        got = right_hold.socket(rig)
        g, d = got.translation, got.to_3x3().col[2].normalized()
        report[first - 1 + p] = {"wrist_deg": round(b2.wrist_bend(ctx, "r"), 1), "twist": round(twist),
                                 "grip": tuple(round(v, 2) for v in (g.dot(FRONT), g.dot(RIGHT), g.z)),
                                 "blade": tuple(round(v, 2) for v in (d.dot(FRONT), d.dot(RIGHT), d.z))}
    return out, shield_world, report


def install():
    """Both attacks and the melee shield's path written in place of the current ones; the save guard registered.
    Returns {attack: its report}."""
    strip()
    ctx = _ctx()
    rig = ctx.rig
    kept = (rig.animation_data.action, rig.animation_data.action_slot) if rig.animation_data else (None, None)
    frame = bpy.context.scene.frame_current
    shield = bpy.data.objects[SHIELD]
    shield_kept = shield.animation_data.action if shield.animation_data else None
    built, paths = {}, {}
    for attack in ACTIONS:
        poses, shield_world, report = build_attack(ctx, attack)
        built[attack] = poses
        paths[attack] = shield_world
        _STATE["report"][attack] = report
    for attack, (name, first) in ACTIONS.items():
        old = bpy.data.actions[name]
        old.name = name + "_Sol"
        frames = list(range(first, first + 16))
        action = c.b1.write_action(ctx, name, frames, built[attack])
        c.add_grip_keys(action, frames)
        action[TAG] = 1
        action.use_fake_user = False
    keys = {}
    inv = rig.matrix_world.inverted()
    for attack, (name, first) in ACTIONS.items():
        prev = None
        for i, world in enumerate(paths[attack]):
            m = inv @ world
            q = m.to_quaternion()
            if prev is not None and prev.dot(q) < 0:
                q.negate()
            prev = q
            for j in range(3):
                keys.setdefault(("location", j), []).extend((first + i, m.translation[j]))
            for j in range(4):
                keys.setdefault(("rotation_quaternion", j), []).extend((first + i, q[j]))
    old_path = bpy.data.actions[SHIELD_PATH]
    old_path.name = SHIELD_PATH + "_Sol"
    path = c.ac.write_keys(SHIELD_PATH, shield, keys)
    path[TAG] = 1
    path.use_fake_user = False
    if shield_kept is not None:
        c.ac.play(shield, bpy.data.actions[SHIELD_PATH])
    if kept[0] is not None:
        rig.animation_data.action, rig.animation_data.action_slot = kept
    bpy.context.scene.frame_set(frame)
    _STATE["on"] = True
    for handlers, fn in ((bpy.app.handlers.save_pre, _before_save), (bpy.app.handlers.save_post, _after_save)):
        if fn not in handlers:
            handlers.append(fn)
    return _STATE["report"]


def strip():
    """The current attacks and the shield's path back in place of this module's. Returns whether they were in."""
    ours = [a for a in bpy.data.actions if a.get(TAG)]
    for action in ours:
        name = action.name
        sol = bpy.data.actions.get(name + "_Sol")
        for obj in bpy.data.objects:
            ad = obj.animation_data
            if ad and ad.action == action:
                ad.action = sol
                if sol is not None:
                    ad.action_slot = sol.slots[0]
        bpy.data.actions.remove(action)
        if sol is not None:
            sol.name = name
    _STATE["on"] = False
    return bool(ours)


_WAS = {"on": False}


@persistent
def _before_save(_path):
    _WAS["on"] = strip()


@persistent
def _after_save(_path):
    if _WAS["on"]:
        install()
