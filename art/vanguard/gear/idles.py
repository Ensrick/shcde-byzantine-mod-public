"""The Vanguard's relaxed idles, for the author's review (NOTES.md, "The relaxed idles"). The author (2026-09-27): "For
the relaxed idles when he has no javelins have him resting with the sword pointed down at his side occasionally
looking at it, and taking a practice swing. When he has his javelins have him do a little spin of the javelins in
relaxed stance." The lead: loop B (phases 17-32) of each kit's idle becomes a calm, relaxed standing loop, the ready
javelin held easy, the sword pointed down at his side; and occasional clips, each 16 to 32 phases, start and end
exactly on loop B's first pose: "javelin spin" in the javelin kit, "glance at the sword" and "practice swing" in the
sword kit (the runtime plays one every 6-16 s).

Built in memory on the open Vanguard_Actions.blend, never saved (strip() before any save, build() again after):

  Vanguard_Idle_<Kit>_Relaxed   loop B: 16 phases and the closure, phase 17 = phase 1
  Vanguard_Idle_Javelin_Spin    16 phases and the closure (phases 1 and 17 are loop B's first pose)
  Vanguard_Idle_Sword_Glance    32 phases and the closure (phases 1 and 33 are loop B's first pose)
  Vanguard_Idle_Sword_Swing     32 phases and the closure (phases 1 and 33 are loop B's first pose)

and each javelin action's <name>_Javelin_Path (the javelin on the right palm's grip, core_common.socket_path). The
closure is not a phase of a clip: after its 16 or 32 phases the plugin goes on with loop B's phase 17, which draws
that pose (runtime/units/IDLE_CLIPS.md, units-runtime's contract for the slots and the schedule).

Loop B keeps Sol's loop B body (Vanguard_Idle_<Kit> phases 17-32: its breathing, the feet locked) and his shield
arm; only the right arm changes, solved each phase to a relaxed hold fixed in the pelvis's frame (with a slow
drift): the javelin upright at his right side, the fist at his hip (HOLDS["javelin"]); the sword pointed down and
forward at his side (HOLDS["sword"]). The clips run the same body poses on (phase i of a clip has loop B's body
phase i mod 16), so the body breathes through them and each ends on loop B's first pose; their right arm (and, in
the glance, the head) follow keyed holds in the pelvis's frame, eased between; the practice swing takes UAL2
Sword_Regular_A and its recovery (retargeted): the right arm wholly, the spine, neck and head about a third
(SWING_KEEP), eased in from the hold and back to it, the legs and the shield arm left in loop B's.

Look 2 also carries the ready javelin this way in the guard (the lead, 2026-09-27: the author read the ready
javelin, held across his chest with its head over his left shoulder by the spares' heads, as a third spare):
install_guard() writes Vanguard_Idle_Javelin in place of Sol's (and its javelin path), both loops with
HOLDS["javelin"] on Sol's bodies (loop B is relaxed()). vanguard_gear.install() calls it in look 2 before kits, whose
throw starts from the idle's first pose.

  import idles                  # art/vanguard/gear on sys.path, after vanguard_gear.install()
  idles.build()                 # -> {action name: frames}
"""
import math

import bpy
from bpy.app.handlers import persistent
from mathutils import Matrix, Quaternion, Vector

import core_common as c                          # noqa: E402  (art/vanguard, on the path through kits)
import right_hold                                # noqa: E402

TAG = "vanguard_idles"
GUARD = "Vanguard_Idle_Javelin"                  # Sol's javelin-kit idle; install_guard() writes look 2's in its place
GUARD_TAG = "vanguard_guard"
FRONT, RIGHT, UP = Vector((0.0, -1.0, 0.0)), Vector((-1.0, 0.0, 0.0)), Vector((0.0, 0.0, 1.0))


def uvec(fwd=0.0, right=0.0, up=0.0):
    return FRONT * fwd + RIGHT * right + UP * up


# the relaxed holds, standing (m and directions in his forward, right, up; the palm point relative to the ground under
# his pelvis): "palm" the grip's centre, "axis" the shaft's direction (the javelin's head, the sword's point),
# "wrist" the side of the shaft the fist's turn is drawn toward (solve_right). The javelin is held as the Hoplite
# carries his spear (b2.CARRY, the author-driven standing carry: the forearm a little above level, the shaft upright,
# the wrist straight): its grip where that carry puts it on Sol's loop B first pose (0.332 m forward, 0.285 m out,
# 1.165 m up). With the fist by his hip instead, the wrist bent 40 degrees (84 as first built), and at 0.20 m forward
# and out the shaft ran through the front of his right thigh
HOLDS = {"javelin": {"palm": (0.332, 0.285, 1.165), "axis": (0.0, 0.0, 1.0), "wrist": (-1.0, 0.25, -0.35)},
         "sword": {"palm": (0.10, 0.25, 0.90), "axis": (0.62, 0.12, -0.78), "wrist": (-0.3, 0.05, 1.0)}}
DRIFT = 0.006                    # m: the relaxed fist's slow drift over loop B
# the spin: the javelin's head circles this far off its upright (degrees), while the fist comes this far forward and
# out (m) and lifts. Its butt circles the other way, low in front of his legs, where the spares' butts come out
# past the shield: at 18 degrees or more, or with the fist brought forward, it met them (or, from the fist by his
# hip as first built, his thigh and lamellar)
SPIN_CONE = 14.0
SPIN_REACH = (0.0, 0.08, 0.05)   # forward, out, up
# how much of the donor swing's motion each region takes: the arm all of it; the spine and neck a third, since the
# donor's cut comes with a deep crouch that, on his straight legs, folded him forward
SWING_KEEP = {"arm_r": 1.0, "spine": 0.35, "neck": 0.3}
# on the swing's way up (phases, 0-based, between SWING_OUT's first pair) and down (its second) the fist comes this far
# forward and out (m) at most, so the blade clears his hip: turned straight between the rest and the donor's cut,
# and in the donor's recovery, it passed through it by up to 14 mm
SWING_CLEAR = (0.15, 0.06)
SWING_OUT = ((0, 8), (21, 32))
ELBOW = uvec(fwd=-0.6, right=0.45, up=-0.65).normalized()   # where a relaxed hold's elbow is drawn: back and out
_STATE = {"built": {}, "ctx": None, "carried": {}}


def _ctx():
    if _STATE["ctx"] is None:
        _STATE["ctx"] = c.b1.Ctx()
    return _STATE["ctx"]


def _palm():
    p = c.PALM
    return Matrix.Translation(p["translation_m"]) @ Quaternion(p["rotation_wxyz"]).to_matrix().to_4x4()


def _frame(z, toward):
    z = z.normalized()
    y = (toward - z * toward.dot(z)).normalized()
    return Matrix((y.cross(z), y, z)).transposed()


def hold_world(ctx, pose, hold):
    """(palm point, palm rotation) in the world for `hold` ({"palm", "axis", "wrist"} standing values) on `pose`:
    carried by the pelvis's turn about the vertical and its place, so the hold rides his hips."""
    c.b1.apply_pose(ctx, pose)
    rig = ctx.rig
    pelvis = rig.matrix_world @ rig.pose.bones["pelvis"].head
    ground = Vector((pelvis.x, pelvis.y, 0.0))
    point = ground + uvec(*hold["palm"])
    palm = _palm()
    wrist_p = palm.inverted() @ Vector((0.0, 0.0, 0.0))
    across = Vector((wrist_p.x, wrist_p.y, 0.0)).normalized()
    rot = _frame(uvec(*hold["axis"]), uvec(*hold["wrist"])) @ Vector((0.0, 1.0, 0.0)).rotation_difference(across).to_matrix().inverted()
    return point, rot


def solve_right(ctx, pose, point, rot, near=None):
    """`pose` with the right arm holding the grip's centre at `point`, the shaft along rot's Z (world), weapon-led
    (right_hold): the fist's turn about the shaft, the elbow's swivel and the forearm's twist for the straightest
    wrist. With no `near` (a first phase), every turn and swivel, the turn drawn to rot's +X (the hold's "wrist"
    side) and the elbow to ELBOW; after that near the phase before (`near`, right_hold's hold). Returns the pose and
    the hold."""
    if near is None:
        return right_hold.hold_free(ctx, pose, point, rot.col[2], ELBOW, rot.col[0])
    return right_hold.hold_near(ctx, pose, point, rot.col[2], near)


def _sol(name):
    """Sol's own action of that name, also while install_guard() has it renamed aside."""
    return bpy.data.actions.get(name + "_Sol") or bpy.data.actions[name]


def body_loop(ctx, kit, first=17):
    """16 poses of Sol's idle for the kit from phase `first`: 17 his loop B, 1 his loop A (the guard)."""
    return c.b1.sample(ctx, _sol("Vanguard_Idle_" + kit.capitalize()), list(range(first, first + 16)))


def relaxed(ctx, kit):
    """Loop B relaxed: Sol's loop B body with the right arm in HOLDS[kit], drifting a few mm; 16 poses."""
    return carried(ctx, kit, 17)[0]


def carried(ctx, kit, first):
    """Sol's loop from phase `first` (body_loop) with the right arm in HOLDS[kit], drifting a few mm: 16 poses and
    their holds (solve_right), kept for the build."""
    key = (kit, first)
    if key not in _STATE["carried"]:
        out, holds, near = [], [], None
        hold = HOLDS[kit]
        for i, body in enumerate(body_loop(ctx, kit, first)):
            ang = 2 * math.pi * i / 16
            drifted = dict(hold)
            drifted["palm"] = (hold["palm"][0] + DRIFT * math.sin(ang), hold["palm"][1],
                               hold["palm"][2] + 0.5 * DRIFT * (1.0 - math.cos(ang)))
            point, rot = hold_world(ctx, body, drifted)
            pose, near = solve_right(ctx, body, point, rot, near)
            out.append(pose)
            holds.append(near)
        _STATE["carried"][key] = (out, holds)
    return _STATE["carried"][key]


def _ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def keyed_holds(ctx, kit, keys, phases):
    """A clip of `phases` + 1 poses on loop B's body, the right arm through `keys` [(phase, hold)], eased between
    (the palm point linearly, the rotation by slerp) in the pelvis's frame at each phase. Its first and last poses
    are loop B's first. Each phase's arm is solved near the one before (solve_right) both ways, from the first
    pose forward and from the last backward, and the two eased into each other over the clip, so the arm leaves
    that pose and comes home to it without a jump."""
    bodies = body_loop(ctx, kit)
    loop, holds = carried(ctx, kit, 17)
    targets = {}
    for i in range(1, phases):
        body = bodies[i % 16]
        a = max((k for k in keys if k[0] <= i), key=lambda k: k[0])
        b = min((k for k in keys if k[0] >= i), key=lambda k: k[0])
        t = 0.0 if b[0] == a[0] else _ease((i - a[0]) / (b[0] - a[0]))
        pa, ra = hold_world(ctx, body, a[1])
        pb, rb = hold_world(ctx, body, b[1])
        targets[i] = (body, pa.lerp(pb, t), ra.to_quaternion().slerp(rb.to_quaternion(), t).to_matrix())
    ways = []
    for order in (range(1, phases), range(phases - 1, 0, -1)):
        near, solved = holds[0], {}
        for i in order:
            solved[i], near = solve_right(ctx, *targets[i], near)
        ways.append(solved)
    out = [loop[0]]
    for i in range(1, phases):
        w = _ease(i / phases)
        pose = dict(ways[0][i])
        for n in c.b1.ARMS["r"]:
            pose[n] = (ways[0][i][n][0].slerp(ways[1][i][n][0], w), pose[n][1])
        out.append(pose)
    out.append(loop[0])
    return out


def _turned(hold, spin_deg, cone_deg=0.0, phase_deg=0.0, lift=0.0, fwd=0.0, out=0.0):
    """`hold` with its shaft tipped `cone_deg` from its own axis toward the direction at `phase_deg` round it, the
    shaft rolled `spin_deg` about itself, and the palm lifted `lift` m and moved `fwd` m forward and `out` m out."""
    axis = uvec(*hold["axis"]).normalized()
    a = (uvec(fwd=1.0) - axis * uvec(fwd=1.0).dot(axis)).normalized()
    b = axis.cross(a)
    ph = math.radians(phase_deg)
    tip = (a * math.cos(ph) + b * math.sin(ph))
    new_axis = (axis * math.cos(math.radians(cone_deg)) + tip * math.sin(math.radians(cone_deg))).normalized()
    wrist = Matrix.Rotation(math.radians(spin_deg), 3, new_axis) @ uvec(*hold["wrist"])
    unit = lambda v: (-v.y, -v.x, v.z)       # noqa: E731  (forward, right, up) of a world vector
    return {"palm": (hold["palm"][0] + fwd, hold["palm"][1] + out, hold["palm"][2] + lift), "axis": unit(new_axis),
            "wrist": unit(wrist)}


def spin(ctx):
    """The javelin spin, 16 phases: the fist comes a little out and up (SPIN_REACH) and twirls the javelin from the
    wrist, its head drawing one and a half circles SPIN_CONE degrees round the upright, and sets it back."""
    hold = HOLDS["javelin"]
    keys = [(0, hold)]
    reach_fwd, reach_out, lift = SPIN_REACH
    for i in range(2, 15):
        f = (i - 2) / 12.0
        k = math.sin(math.pi * f)
        keys.append((i, _turned(hold, 0.0, SPIN_CONE * k ** 0.6, 540.0 * f, lift=lift * k, fwd=reach_fwd * k,
                                out=reach_out * k)))
    keys.append((16, hold))
    return keyed_holds(ctx, "javelin", keys, 16)


def glance(ctx):
    """Glance at the sword, 32 phases: he lifts the blade to level in front of him (phases 1-10), tips its point up
    to look along it (10-16) and back (16-22), and lowers it to his side (22-33); his head turns to the blade by
    phase 8 and back by phase 31. (Turning the blade flat in the fist, as first built, bent his wrist past 110
    degrees; the weapon-led hold turns the fist for a straight wrist.)"""
    hold = HOLDS["sword"]
    up = {"palm": (0.30, 0.22, 1.10), "axis": (0.85, -0.25, 0.25), "wrist": (-0.4, 0.2, -0.8)}
    peer = {"palm": (0.28, 0.20, 1.14), "axis": (0.75, -0.35, 0.55), "wrist": (-0.4, 0.2, -0.8)}
    keys = [(0, hold), (9, up), (15, peer), (21, up), (32, hold)]
    poses = keyed_holds(ctx, "sword", keys, 32)
    return look_at_blade(ctx, poses, [(0, 0.0), (7, 1.0), (23, 1.0), (30, 0.0), (32, 0.0)])


def look_at_blade(ctx, poses, weights):
    """The neck and head turned toward the sword's middle, by the eased weight at each phase."""
    rig = ctx.rig
    out = []
    for i, pose in enumerate(poses):
        a = max((k for k in weights if k[0] <= i), key=lambda k: k[0])
        b = min((k for k in weights if k[0] >= i), key=lambda k: k[0])
        w = a[1] if b[0] == a[0] else a[1] + (b[1] - a[1]) * _ease((i - a[0]) / (b[0] - a[0]))
        c.b1.apply_pose(ctx, pose)
        bpy.context.view_layer.update()
        if w > 1e-3:
            mid = rig.matrix_world.inverted() @ (c.SWORD.matrix_world @ Vector((0.0, 0.0, 0.45)))
            for bone, share in (("neck_01", 0.4), ("Head", 1.0)):
                g = c.b1.gaze(rig)
                want = (mid - rig.pose.bones["Head"].head).normalized()
                turn = g.rotation_difference(want)
                c.b1.rotate_local(rig, bone, turn.axis, turn.angle * w * share)
        out.append(c.b1.capture(rig))
    return out


def swing(ctx):
    """The practice swing, 32 phases: from the relaxed hold into UAL2 Sword_Regular_A's first pose (phases 1-7),
    its cut (7-14) and Sword_Regular_A_Rec's recovery (14-27), then back to the hold (27-33): the donor's right arm,
    and SWING_KEEP of its spine, neck and head; the legs, pelvis and shield arm left in loop B's."""
    rig = ctx.rig
    cut, f0, f1 = ctx.retarget("UAL2", "Sword_Regular_A")
    rec, r0, r1 = ctx.retarget("UAL2", "Sword_Regular_A_Rec")
    donor = (c.b1.sample(ctx, cut, [f0 + (f1 - f0) * k / 7 for k in range(8)])
             + c.b1.sample(ctx, rec, [r0 + (r1 - r0) * k / 13 for k in range(1, 14)]))
    upper = [n for n in c.b1.BODY if c.b1.REGION[n] in ("spine", "neck", "arm_r")]
    bodies = body_loop(ctx, "sword")
    start = relaxed(ctx, "sword")[0]
    out = []
    for i in range(33):
        body = bodies[i % 16]
        base = dict(body)
        base.update({n: start[n] for n in c.b1.ARMS["r"]})
        if i <= 6:
            src, w = donor[0], _ease(i / 6.0)
        elif i <= 26:
            src, w = donor[min(i - 6, len(donor) - 1)], 1.0
        else:
            src, w = donor[-1], 1.0 - _ease((i - 26) / 6.0)
        pose = dict(base)
        for n in upper:
            q = base[n][0].slerp(src[n][0], w * SWING_KEEP[c.b1.REGION[n]])
            pose[n] = (q, base[n][1])
        for a, b in SWING_OUT:                      # the sword brought out in front on its way up and down
            if a < i < b:
                pose = _brought_out(ctx, pose, math.sin(math.pi * (i - a) / (b - a)))
        out.append(pose)
    c.b1.apply_pose(ctx, out[0])
    return out


def _brought_out(ctx, pose, k):
    """`pose` with the right fist moved SWING_CLEAR (forward, out) times k, the hand turning with the forearm."""
    rig = ctx.rig
    c.b1.apply_pose(ctx, pose)
    target = rig.matrix_world @ rig.pose.bones["hand_r"].head + uvec(fwd=SWING_CLEAR[0] * k, right=SWING_CLEAR[1] * k)
    c.b1.solve_limb(ctx, c.b1.ARMS["r"], target)
    return c.b1.capture(rig)


def _write(ctx, name, poses, javelin):
    """The action (frames 1..n) with the grip's finger keys; the javelin's path for the javelin kit."""
    for old in (name, name + "_Javelin_Path"):
        if bpy.data.actions.get(old):
            bpy.data.actions.remove(bpy.data.actions[old])
    frames = list(range(1, len(poses) + 1))
    action = c.b1.write_action(ctx, name, frames, poses)
    c.add_grip_keys(action, frames)
    action[TAG] = 1
    action.use_fake_user = False
    if javelin:
        path = c.socket_path(ctx, poses[:-1], name + "_Javelin_Path", closure=0)
        path[TAG] = 1
        path.use_fake_user = False
    return action


def build():
    """Loop B relaxed in each kit and the three clips, as actions in memory; returns {name: frames}."""
    ctx = _ctx()
    rig = ctx.rig
    kept = (rig.animation_data.action, rig.animation_data.action_slot) if rig.animation_data else (None, None)
    frame = bpy.context.scene.frame_current
    out = {}
    for kit in ("javelin", "sword"):
        loop = relaxed(ctx, kit)
        name = f"Vanguard_Idle_{kit.capitalize()}_Relaxed"
        _write(ctx, name, loop + [loop[0]], kit == "javelin")
        out[name] = len(loop) + 1
    for name, poses, javelin in (("Vanguard_Idle_Javelin_Spin", spin(ctx), True),
                                 ("Vanguard_Idle_Sword_Glance", glance(ctx), False),
                                 ("Vanguard_Idle_Sword_Swing", swing(ctx), False)):
        _write(ctx, name, poses, javelin)
        out[name] = len(poses)
    if kept[0] is not None:
        rig.animation_data.action, rig.animation_data.action_slot = kept
    bpy.context.scene.frame_set(frame)
    _STATE["built"] = out
    _register()
    return out


def install_guard():
    """Look 2 (the lead, 2026-09-27, after the author read the ready javelin in the guard as a third spare): the
    javelin kit's idle with the ready javelin carried at his right side in the throwing hand, as loop B's relaxed
    hold carries it, in both loops: phases 1-16 (loop A, the guard) on Sol's loop A body and 17-32 on his loop B
    body (relaxed()), each with HOLDS["javelin"] and its drift. Written in place of Sol's action and its javelin
    path (renamed <name>_Sol until any save); vanguard_gear installs it before kits, so the throw, which starts from
    the idle's first pose (kits.READY), is rebuilt from it. Returns {"action", "frames"}."""
    ctx = _ctx()
    rig = ctx.rig
    kept = (rig.animation_data.action, rig.animation_data.action_slot) if rig.animation_data else (None, None)
    frame = bpy.context.scene.frame_current
    strip_guard()
    poses = carried(ctx, "javelin", 1)[0] + carried(ctx, "javelin", 17)[0]
    sol = bpy.data.actions[GUARD]
    n = int(round(sol.frame_range[1]))              # Sol's: 32 phases and the closure
    sol.name = GUARD + "_Sol"
    sol_path = bpy.data.actions.get(GUARD + "_Javelin_Path")
    if sol_path is not None:
        sol_path.name = GUARD + "_Javelin_Path_Sol"
    frames = list(range(1, n + 1))
    action = c.b1.write_action(ctx, GUARD, frames, [poses[(f - 1) % 32] for f in frames])
    c.add_grip_keys(action, frames)
    path = c.socket_path(ctx, poses, GUARD + "_Javelin_Path", closure=0)
    for a in (action, path):
        a[GUARD_TAG] = 1
        a.use_fake_user = False
    if kept[0] is not None and kept[0] == sol:
        kept = (action, action.slots[0])
    if kept[0] is not None:
        rig.animation_data.action, rig.animation_data.action_slot = kept
    bpy.context.scene.frame_set(frame)
    _register()
    return {"action": action.name, "frames": n}


def strip_guard():
    """Sol's idle and its javelin path back in place of install_guard()'s. Returns whether it was installed."""
    ours = [a for a in bpy.data.actions if a.get(GUARD_TAG)]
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
    return bool(ours)


def strip():
    """The actions build() made out of bpy.data. Returns whether there were any."""
    built = [a for a in bpy.data.actions if a.get(TAG)]
    for a in built:
        bpy.data.actions.remove(a)
    return bool(built)


def _register():
    for handlers, fn in ((bpy.app.handlers.save_pre, _before_save), (bpy.app.handlers.save_post, _after_save)):
        if fn not in handlers:
            handlers.append(fn)


_WAS = {"on": False, "guard": False}


@persistent
def _before_save(_path):
    _WAS["on"] = strip()
    _WAS["guard"] = strip_guard()


@persistent
def _after_save(_path):
    if _WAS["guard"]:
        install_guard()
    if _WAS["on"]:
        build()
