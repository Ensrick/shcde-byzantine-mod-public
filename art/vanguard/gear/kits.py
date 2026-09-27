"""The Vanguard's javelin-count kits, and the shield-hand bundle on its new socket, for any render of
art/vanguard/Vanguard_Actions.blend (NOTES.md). Nothing here is saved: before any save the spares go back on
Sol's socket, Sol's throw path comes back and every action built here leaves the file (and all of it comes
back after the save).

Kits (the author, DESIGN.md, 2026-09-26: sprites for 3, 2, 1 and 0 javelins; one javelin ready in the throwing
hand whenever he has one, the rest in the shield hand, the sword when he has none):

  kit        right hand      shield hand (the bundle's slots)
  javelin3   the javelin     spares B and C
  javelin2   the javelin     spare B (by the hand)
  javelin1   the javelin     none
  sword      the sword       none

  - walk, run and idle: Sol's javelin-kit actions for javelin3/2/1, his sword-kit ones for sword (show());
  - the throw starts with the javelin in the right hand, as the idle holds it (the lead, 2026-09-27: "the throw
    must start with the javelin in the right hand. There should be no draw from the shield hand and no pop
    between idle and throw"). throw_action rebuilds Sol's throw: phases 1-12 go from the idle's first pose
    (the ready hold) into his cock (12), 13-23 are his (the draw, the release at 20, the follow), and 24-32
    return from his recovery to the ready hold, so the throw loops and hands back to the idle without a pop
    (the right hand is empty after the release; the next javelin is in it when the idle comes back). The
    javelin rides the right fist from phase 1 to the release (throw_path); the shield hand keeps the kit's
    spares throughout (spares(); slot A is no longer used); there is no throw at 0. In look 2 the right arm
    aims the javelin along his forward from the cock to the release, the point leading (aim_arm; Sol's let it
    go pointing backward), and its flight keeps the point first;
  - the sword attacks: the sword kit only (the author: melee always with the sword);
  - the deaths: each of Sol's three in every kit (death()). Sol built the arrow death in the javelin kit's
    guard and the back and forward deaths in the sword kit's; the other guard of each is built here the way
    build_deaths.py built his (the same B3 fall, the arms blended out of that kit's guard). Every falling
    prop's path is built again here as build_deaths.py builds it, for the models' own ground contact and the
    spares' new socket.

The bundle (fit_bundle.py, bundle_socket.json): the three slot props (A, B, C) go on the new socket.

  import kits                   # vanguard_gear.install() installs the bundle
  kits.show(2)                  # a walk, run or idle frame in the 2-javelin kit
  spec = kits.death("back", "javelin3")
"""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from bpy.app.handlers import persistent
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import core_common as c  # noqa: E402
import b2_common as b2  # noqa: E402  (on the path through core_common)
import right_hold  # noqa: E402
from vanguard_gear import KITS, LOOK  # noqa: E402,F401  (kit: javelins)
SOCKET = HERE / "bundle_socket.json"
GRIP = HERE / "grip_socket.json"             # look 2: the spares through the shield hand's fist (fit_grip.py)
THROW = "Vanguard_Throw"
THROW_PATH = "Vanguard_Throw_Javelin_Path"
READY = ("Vanguard_Idle_Javelin", 1)          # the ready hold the throw starts from and returns to
OPEN, RETURN = (1, 12), (23, 32)               # the phases blended from and back to it; 13-23 are Sol's
RELEASE_PHASE = 20
# look 2 (the lead, 2026-09-27): from the cock to the release the javelin points at the target, the point leading.
# Sol's throw held it pointing to his left at the cock and let it go pointing backward (NOTES.md, "The aimed throw")
AIM = Vector((0.0, -0.98, -0.18)).normalized()   # his flight line (build_vanguard.py): his forward, 10 deg down
COCK = 12
HAND_OPEN = 0.8              # how far toward the rest the right fingers open after the release (1 = the rest)
HAND_CLOSES = (26, 32)       # the phases over which they close into the grip again
FOLLOW = 28                # after the release, the arm's change fades into Sol's follow-through and recovery by here
TAG = "vanguard_kits"
# build_deaths.py's: the ground, the phases each prop leaves the hand and falls over, and its gear
GROUND = 0.006
RELEASE = {"shield": (2, 5), "sword": (6, 5), "javelin": (6, 5), "spare_b": (3, 5), "spare_c": (3, 5)}
PROPS = {3: ("shield", "javelin", "spare_b", "spare_c"), 2: ("shield", "javelin", "spare_b"),
         1: ("shield", "javelin"), 0: ("shield", "sword")}
_STATE = {"bundle": None, "throw": None, "deaths": None}


# --------------------------------------------------------------------------- kits

def spares(count):
    """The shield hand's spares for `count` javelins: B from 2, C at 3; slot A unused."""
    a, b, cc = c.SPARES
    a.hide_render = True
    b.hide_render = count < 2
    cc.hide_render = count < 3
    bpy.context.view_layer.update()


def show(count):
    """A walk, run or idle frame's props in the kit with `count` javelins (core_common.gear for 3 and 0)."""
    c.gear("javelin" if count else "sword")
    spares(count)


# --------------------------------------------------------------------------- the bundle and the throw path

def socket():
    entry = json.loads(SOCKET.read_text(encoding="utf-8"))["socket"]
    return Matrix.Translation(entry["translation_m"]) @ Quaternion(entry["rotation_wxyz"]).to_matrix().to_4x4()


def _frame(entry):
    return Matrix.Translation(entry["translation_m"]) @ Quaternion(entry["rotation_wxyz"]).to_matrix().to_4x4()


def grip():
    """Look 2: the spares B and C through the shield hand's fist, each on its own frame in it (fit_grip.py,
    grip_socket.json: angled across the shield and fanned), their meshes' slot shift (sulitsa.SPREAD) undone so
    both shafts pass through the fist's centre; A (never shown) rides with B. Returns the fist's frame."""
    entry = json.loads(GRIP.read_text(encoding="utf-8"))
    fist = _frame(entry["fist"])
    rig, hand = c.RIG, c.RIG.pose.bones["hand_l"]
    bpy.context.view_layer.update()
    if _STATE["bundle"] is None:
        _STATE["bundle"] = {s.name: s.matrix_basis.copy() for s in c.SPARES}
    for s, key in zip(c.SPARES, ("B", "B", "C")):
        xoff = float(s.data.get("gear_offset_m", 0.0))
        local = fist @ _frame(entry["spares"][key]) @ Matrix.Translation((-xoff, 0.0, 0.0))
        parent = s.matrix_world @ s.matrix_basis.inverted()
        want = rig.matrix_world @ hand.matrix @ local
        want = Matrix.LocRotScale(want.translation, want.to_quaternion(), s.matrix_world.to_scale())
        s.matrix_basis = parent.inverted() @ want
    bpy.context.view_layer.update()
    return fist


def bundle():
    """The three slot props on the new socket (their bone parent kept); returns the socket. Look 2: grip()."""
    if LOOK == "2":
        return grip()
    local = socket()
    rig, hand = c.RIG, c.RIG.pose.bones["hand_l"]
    bpy.context.view_layer.update()
    if _STATE["bundle"] is None:
        _STATE["bundle"] = {s.name: s.matrix_basis.copy() for s in c.SPARES}
    for s in c.SPARES:
        parent = s.matrix_world @ s.matrix_basis.inverted()
        want = rig.matrix_world @ hand.matrix @ local
        want = Matrix.LocRotScale(want.translation, want.to_quaternion(), s.matrix_world.to_scale())
        s.matrix_basis = parent.inverted() @ want
    bpy.context.view_layer.update()
    return local


def _sol(name):
    """Sol's own action of that name, also once it has been renamed aside here."""
    return bpy.data.actions.get(name + "_Sol") or bpy.data.actions[name]


def _ctx():
    if _STATE.get("ctx") is None:
        _STATE["ctx"] = c.b1.Ctx()
    return _STATE["ctx"]


def _keep_rig():
    rig, scene = c.RIG, bpy.context.scene
    kept = (rig.animation_data.action, rig.animation_data.action_slot) if rig.animation_data else (None, None)
    return kept, scene.frame_current


def _put_rig(kept):
    (action, slot), frame = kept
    if action is not None:
        c.RIG.animation_data.action, c.RIG.animation_data.action_slot = action, slot
    bpy.context.scene.frame_set(frame)


def _smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def _blend(a, b, t):
    return {n: (a[n][0].slerp(b[n][0], t), a[n][1].lerp(b[n][1], t)) for n in a}


def aim_arm(ctx, poses, sol):
    """Look 2: the throw's right arm held weapon-led (right_hold: the fist's turn about the shaft, the elbow's swivel
    and the forearm's twist for the straightest wrist) so the javelin points along AIM from the cock (12) to the
    release (20), the fist on Sol's path: the cock over every turn and swivel, each later phase near the one
    before. The opening (2-11) is arm-led (b2.arm_led): the upper arm and forearm turn from the guard's directions
    to the cock's, eased as the body is, and the forearm's twist and a wrist swing within the grip's 8 degrees
    stand the shaft as near as they can to its way from upright to AIM (right_hold.between). After the release
    the arm's change fades into Sol's follow-through and recovery by FOLLOW. Returns the poses and a report per
    solved phase."""
    rig = ctx.rig
    arm = c.b1.ARMS["r"]

    def note(p, got, point, planned):
        axis = got["socket"].to_3x3().col[2]
        report[p] = {k: got[k] for k in ("wrist_deg", "twist_deg", "elbow_bend_deg", "short_mm", "arm_in_body")}
        report[p].update(point_off_aim_deg=round(math.degrees(axis.angle(AIM)), 2),
                         point_off_planned_deg=round(math.degrees(axis.angle(planned)), 2),
                         grip_miss_mm=round((got["socket"].translation - point).length * 1000, 1))

    c.b1.apply_pose(ctx, poses[0])
    guard = right_hold.socket(rig)
    out, report, near = list(poses), {}, None
    for p in range(COCK, RELEASE_PHASE + 1):         # the cock, the draw and the release
        c.b1.apply_pose(ctx, sol[p - 1])
        point = right_hold.socket(rig).translation.copy()
        if near is None:
            out[p - 1], near = right_hold.hold_free(ctx, poses[p - 1], point, AIM, right_hold.elbow_dir(rig),
                                                    Vector((0.0, 0.0, 1.0)), weight=0.0)
            cock = near
        else:
            out[p - 1], near = right_hold.hold_near(ctx, poses[p - 1], point, AIM, near)
        note(p, near, point, AIM)
    (gu, gf, gt), (cu, cf, ct) = right_hold.arm_dirs(ctx, poses[0]), right_hold.arm_dirs(ctx, out[COCK - 1])
    for p in range(2, COCK):                         # the opening, arm-led
        t = _smooth((p - 1) / (COCK - 1))
        planned = right_hold.between(guard.to_3x3(), cock["socket"].to_3x3(), t).col[2]
        out[p - 1], got = right_hold.arm_led(ctx, poses[p - 1], gu.slerp(cu, t), gf.slerp(cf, t), gt + (ct - gt) * t,
                                             planned)
        got.update(elbow_bend_deg=round(math.degrees(gu.slerp(cu, t).angle(gf.slerp(cf, t))), 1), short_mm=0.0,
                   arm_in_body=None)
        note(p, got, got["socket"].translation, planned)
    for p in range(RELEASE_PHASE + 1, FOLLOW):       # after the release, back into Sol's
        f = 1.0 - _smooth((p - RELEASE_PHASE) / (FOLLOW - RELEASE_PHASE))
        out[p - 1] = dict(out[p - 1])
        for n in arm:
            change = sol[RELEASE_PHASE - 1][n][0].inverted() @ out[RELEASE_PHASE - 1][n][0]
            if change.w < 0:
                change.negate()
            out[p - 1][n] = (out[p - 1][n][0] @ Quaternion().slerp(change, f), out[p - 1][n][1])
    return out, report


def throw_action():
    """Sol's throw from and back to the ready hold (the module's notes): phases 1-12 blend the idle's first pose
    into his phase 12, 13-23 are his, 24-32 blend his recovery into the ready hold; the right hand keeps the B3
    grip keys throughout, as his. In look 2 the right arm aims the javelin (aim_arm). Written in place of his
    (renamed <name>_Sol until any save)."""
    kept = _keep_rig()
    ctx = _ctx()
    sol_action = _sol(THROW)
    sol = c.b1.sample(ctx, sol_action, range(1, 33))
    ready = c.b1.sample(ctx, bpy.data.actions[READY[0]], [READY[1]])[0]
    poses = []
    for phase in range(1, 33):
        pose = sol[phase - 1]
        if phase <= OPEN[1]:
            pose = _blend(ready, sol[OPEN[1] - 1], _smooth((phase - OPEN[0]) / (OPEN[1] - OPEN[0])))
        elif phase > RETURN[0]:
            pose = _blend(pose, ready, _smooth((phase - RETURN[0]) / (RETURN[1] - RETURN[0])))
        poses.append(pose)
    _STATE["aim"] = None
    if LOOK == "2":
        poses, _STATE["aim"] = aim_arm(ctx, poses, sol)
    sol_action.name = THROW + "_Sol"
    action = c.b1.write_action(ctx, THROW, list(range(1, 33)), poses)
    action.use_fake_user = False
    action[TAG] = 1
    c.add_grip_keys(action, list(range(1, 33)))
    if LOOK == "2":
        _hand_opens(action)
    _put_rig(kept)
    return action


def _hand_opens(action):
    """Look 2: the right fingers open as the javelin leaves the hand (from the grip toward the rest by phase 21)
    and close again into the grip by phase 32, the guard's, where the next javelin is in the hand. The stock
    Skirmisher's hand is empty from the release (phase 20), when the game spawns its javelin; the renders show
    no javelin from there (javelin_shown)."""
    keys = {}
    for n, raw in c.GRIP["digit_pose"]["rotation_wxyz"].items():
        grip, rest = Quaternion(raw), Quaternion((1.0, 0.0, 0.0, 0.0))
        path = f'pose.bones["{n}"].rotation_quaternion'
        values = []
        for frame in range(1, 33):
            opened = _smooth((frame - (RELEASE_PHASE - 1)) / 2.0) * (1.0 - _smooth((frame - HAND_CLOSES[0]) /
                                                                                    (HAND_CLOSES[1] - HAND_CLOSES[0])))
            values.append(grip.slerp(rest, HAND_OPEN * opened))
        for j in range(4):
            keys[(path, j)] = [v for f, q in enumerate(values, 1) for v in (f, q[j])]
    c.ac.replace_keys(action, keys)


def javelin_shown(phase):
    """Whether the throw shows the javelin at `phase`: in the hand up to the release, then not (the game draws its
    own; unit_vanguard.py hides it from RELEASE_PHASE in the atlas)."""
    return phase < RELEASE_PHASE


def throw_path():
    """The thrown javelin in the right fist (the B3 palm socket) from phase 1 to its release at RELEASE_PHASE on the
    rebuilt throw; from the release on, Sol's flight. In look 2 the flight is his line and speed from the aimed
    release: 0.10 m along AIM at the release and 0.50 m more each phase, the point leading (his own turned the
    javelin over in the air, from pointing backward at the release to forward by phase 24)."""
    kept = _keep_rig()
    sol = _sol(THROW_PATH)
    sol.name = THROW_PATH + "_Sol"
    new = sol.copy()
    new.name = THROW_PATH
    new[TAG] = 1
    new.use_fake_user = False
    scene, rig = bpy.context.scene, c.RIG
    c.ac.play(rig, bpy.data.actions[THROW])
    rows = {}
    for phase in range(1, RELEASE_PHASE + (1 if LOOK == "2" else 0)):
        scene.frame_set(phase)
        m = c.ROOT.matrix_world.inverted() @ c.sockets.body_socket_world(rig, "hand_r", c.PALM)
        rows[phase] = (m.translation.copy(), m.to_quaternion())
    bag = new.layers[0].strips[0].channelbags[0]
    if LOOK == "2":
        grip, q = rows[RELEASE_PHASE]
        aim = c.ROOT.matrix_world.inverted().to_3x3() @ AIM
        q = (q.to_matrix().col[2].normalized().rotation_difference(aim) @ q).normalized()
        for phase in range(RELEASE_PHASE, 33):
            rows[phase] = (grip + aim * (0.10 + 0.50 * (phase - RELEASE_PHASE)), q.copy())
        prev = rows[1][1]
        for phase in range(2, 33):                         # quaternion signs continuous from the first phase
            q = rows[phase][1]
            if prev.dot(q) < 0:
                q.negate()
            prev = q
    else:
        prev = Quaternion([bag.fcurves.find("rotation_quaternion", index=i).evaluate(RELEASE_PHASE) for i in range(4)])
        for phase in range(RELEASE_PHASE - 1, 0, -1):     # quaternion signs continuous into Sol's release
            q = rows[phase][1]
            if prev.dot(q) < 0:
                q.negate()
            rows[phase] = (rows[phase][0], q)
            prev = q
    for fc in bag.fcurves:
        for kp in fc.keyframe_points:
            phase = int(round(kp.co[0]))
            if phase in rows:
                loc, q = rows[phase]
                kp.co[1] = (loc if fc.data_path == "location" else q)[fc.array_index]
        fc.update()
    _put_rig(kept)
    return new


# --------------------------------------------------------------------------- deaths (build_deaths.py's steps)

def _load_poses(source):
    data = json.loads((c.ART.parent / source).read_text(encoding="utf-8"))
    body = next(iter(data["actions"].values()))
    return [{n: (Quaternion(body["rotation_quaternion"][n][i]),
                 Vector(body["location"][n][i]) if n in c.b1.MOVE else Vector((0, 0, 0)))
             for n in c.b1.BODY} for i in range(24)]


def _blend_arms(poses, guard, relaxed, kind):
    out = []
    for i, pose in enumerate(poses):
        phase = i + 1
        t = max(0.0, min(1.0, (phase - 1) / 7))
        t = t * t * (3 - 2 * t)
        row = dict(pose)
        for n in ("upperarm_r", "lowerarm_r", "hand_r", "upperarm_l", "lowerarm_l", "hand_l"):
            q = guard[n][0].slerp(pose[n][0], t)
            if kind in ("arrow", "back"):
                down = max(0.0, min(1.0, (phase - 10) / 9))
                down = down * down * (3 - 2 * down)
                q = q.slerp(relaxed[n][0], 0.88 * down)
            if n == "hand_r" and phase <= 6:
                q = b2.WRIST_STRAIGHT.copy()
            row[n] = (q, pose[n][1].copy())
        out.append(row)
    return out


def _finger_release(action):
    keys = {}
    for n, raw in c.GRIP["digit_pose"]["rotation_wxyz"].items():
        a, end = Quaternion(raw), Quaternion((1, 0, 0, 0))
        path = f'pose.bones["{n}"].rotation_quaternion'
        values = []
        for frame in range(1, 25):
            t = max(0.0, min(1.0, (frame - 5) / 4))
            values.append(a.slerp(end, t * t * (3 - 2 * t)))
        for j in range(4):
            keys[(path, j)] = [v for f, q in enumerate(values, 1) for v in (f, q[j])]
    c.ac.replace_keys(action, keys)


def _bottom(obj, m):
    co = np.empty(len(obj.data.vertices) * 3)
    obj.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    return float((co @ np.array(m.to_3x3()).T + np.array(m.translation))[:, 2].min())


def _horizontal(key, fan=0):
    if key == "shield":
        return Vector((0.48, -0.15, 0))
    if key == "sword":
        return Vector((-0.48, -0.12, 0))
    if key == "javelin":
        return Vector((-0.50, -0.18, 0))
    return Vector((0.50 + 0.10 * fan, -0.08 + 0.22 * fan, 0))


def _final_rotation(key, fan=0):
    if key == "shield":
        return Quaternion((1, 0, 0), math.radians(90))
    return Vector((0, 0, 1)).rotation_difference(Vector((-0.15 * fan, -1, 0)).normalized())


def _prop_frames(obj, held, key, release, fall_n, fan=0):
    start = held[release - 1]
    end_q = _final_rotation(key, fan)
    goal = start.translation + _horizontal(key, fan)
    goal.z = 0
    end = Matrix.Translation(goal) @ end_q.to_matrix().to_4x4()
    end.translation.z += GROUND - _bottom(obj, end)
    frames = []
    for i, hold in enumerate(held):
        phase = i + 1
        if phase <= release:
            m = hold.copy()
        else:
            u = min(1.0, (phase - release) / fall_n)
            eased = u * u * (3 - 2 * u)
            xy = start.translation.lerp(end.translation, eased)
            xy.z = start.translation.z + (end.translation.z - start.translation.z) * u * u + 0.035 * math.sin(math.pi * u)
            q = start.to_quaternion().slerp(end_q, eased)
            m = Matrix.Translation(xy) @ q.to_matrix().to_4x4()
            low = _bottom(obj, m)
            if low < GROUND:
                m.translation.z += GROUND - low
        frames.append(m)
    return frames


def _write_path(obj, name, world_matrices):
    old = bpy.data.actions.get(name)
    if old:
        bpy.data.actions.remove(old)
    keys, prev = {}, None
    for frame, world in enumerate(world_matrices, 1):
        m = c.ROOT.matrix_world.inverted() @ world
        q = m.to_quaternion()
        if prev and prev.dot(q) < 0:
            q.negate()
        prev = q.copy()
        for j in range(3):
            keys.setdefault(("location", j), []).extend((frame, m.translation[j]))
        for j in range(4):
            keys.setdefault(("rotation_quaternion", j), []).extend((frame, q[j]))
    action = c.ac.write_keys(name, obj, keys)
    action[TAG] = 1
    return action


def _build_deaths():
    """Every death in both guards, with every prop's fall; returns {kind: {guard: spec}}."""
    report = json.loads((c.HERE / "deaths_report.json").read_text(encoding="utf-8"))
    scene = bpy.context.scene
    rig = c.RIG
    keep = (rig.animation_data.action, rig.animation_data.action_slot) if rig.animation_data else (None, None)
    was_frame, was_turn = scene.frame_current, c.ROOT.rotation_euler.z
    c.ROOT.rotation_euler.z = 0
    bpy.context.view_layer.update()
    ctx = _ctx()
    relaxed = c.b1.sample(ctx, bpy.data.actions["Sol_Outfit_Idle_UAL2_Upright"], [0])[0]
    # core_common.guard_pose's guards, from Sol's own throw (the file's Vanguard_Throw is the rebuilt one here)
    ready, cock = c.b1.sample(ctx, _sol(THROW), [1, 12])
    for n in ("upperarm_r", "lowerarm_r", "hand_r"):
        ready[n] = cock[n]
    guards = {"javelin": ready, "sword": c.b1.sample(ctx, bpy.data.actions["Vanguard_Sword_Thrust"], [1])[0]}
    sources = {"shield": c.SHIELD, "sword": c.SWORD, "spare_b": c.SPARES[1], "spare_c": c.SPARES[2]}
    copies = {k: bpy.data.objects["Vanguard_Death_" + k.capitalize()] for k in RELEASE}
    out = {}
    for kind, sol in report["kinds"].items():
        out[kind] = {}
        for guard in ("javelin", "sword"):
            if guard == sol["kit"]:
                action = bpy.data.actions[sol["action"]]
                c.ac.play(rig, action)
                poses = c.b1.sample(ctx, action, range(1, 25))
                blood = sol["blood_at"]
            else:
                name = f"Vanguard_Death_{kind.capitalize()}_{guard.capitalize()}"
                old = bpy.data.actions.get(name)
                if old:
                    bpy.data.actions.remove(old)
                poses = _blend_arms(_load_poses(sol["source"]), guards[guard], relaxed, kind)
                poses, _floor = c.b1.body_floor(ctx, poses)
                action = c.b1.write_action(ctx, name, list(range(1, 25)), poses)
                action.use_fake_user = False
                action[TAG] = 1
                _finger_release(action)
                c.b1.apply_pose(ctx, poses[-1])
                pelvis = rig.matrix_world @ rig.pose.bones["pelvis"].head
                blood = [round(pelvis.x, 5), round(pelvis.y, 5), GROUND + 0.002]
            keys = PROPS[3] if guard == "javelin" else PROPS[0]
            held = {k: [] for k in keys}
            for pose in poses:
                c.b1.apply_pose(ctx, pose)
                for k in keys:
                    held[k].append((c.sockets.body_socket_world(rig, "hand_r", c.PALM) if k == "javelin"
                                    else sources[k].matrix_world).copy())
            props = {}
            for k in keys:
                at, n = RELEASE[k]
                path = _prop_frames(copies[k], held[k], k, at, n, fan=-1 if k == "spare_b" else 1)
                props[k] = _write_path(copies[k], f"Vanguard_Kit_Death_{kind.capitalize()}_{guard.capitalize()}_"
                                                  f"{k.capitalize()}_Fall", path).name
            out[kind][guard] = {"action": action.name, "built_here": guard != sol["kit"], "props": props,
                                "blood_at": blood, "arrow": kind == "arrow", "slots": sol["slots"],
                                "release_phases": {k: RELEASE[k][0] for k in keys}}
    c.ROOT.rotation_euler.z = was_turn
    if keep[0] is not None:
        c.ac.play(rig, keep[0])
    scene.frame_set(was_frame)
    return out


def death(kind, kit):
    """{action, props {copy key: path action}, blood_at, arrow, slots, release_phases} for Sol's death `kind`
    ("arrow", "back", "forward") in `kit`; the copies to show are the props' keys (Vanguard_Death_<Key>)."""
    if _STATE["deaths"] is None:
        _STATE["deaths"] = _build_deaths()
    count = KITS[kit]
    spec = dict(_STATE["deaths"][kind]["javelin" if count else "sword"])
    spec["props"] = {k: v for k, v in spec["props"].items() if k in PROPS[count]}
    spec["release_phases"] = {k: v for k, v in spec["release_phases"].items() if k in PROPS[count]}
    spec["kit"] = kit
    return spec


# --------------------------------------------------------------------------- install and the save guard

def install():
    """The spares on the new socket, the throw from the ready hold and its javelin in the fist; the save guard
    registered."""
    bundle()
    _STATE["throw"] = [throw_action().name, throw_path().name]
    for handlers, fn in ((bpy.app.handlers.save_pre, _before_save), (bpy.app.handlers.save_post, _after_save)):
        if fn not in handlers:
            handlers.append(fn)
    if LOOK == "2":
        entry = json.loads(GRIP.read_text(encoding="utf-8"))
        return {"grip": {"fist": entry["fist"]["translation_m"], "turn": entry["turn"]}, "throw": _STATE["throw"]}
    entry = json.loads(SOCKET.read_text(encoding="utf-8"))["socket"]
    return {"bundle_socket": {k: entry[k] for k in ("translation_m", "rotation_wxyz")}, "throw": _STATE["throw"]}


def strip():
    """Sol's socket, throw and throw path back; everything built here out of bpy.data."""
    for name, basis in (_STATE["bundle"] or {}).items():
        obj = bpy.data.objects.get(name)
        if obj is not None:
            obj.matrix_basis = basis
    for action in [a for a in bpy.data.actions if a.get(TAG)]:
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
    built = _STATE["deaths"] is not None
    _STATE.update(bundle=None, throw=None, deaths=None, ctx=None)
    bpy.context.view_layer.update()
    return built


_REBUILD = {"deaths": False}


@persistent
def _before_save(_path):
    _REBUILD["deaths"] = strip()


@persistent
def _after_save(_path):
    install()
    if _REBUILD["deaths"]:
        _STATE["deaths"] = _build_deaths()
