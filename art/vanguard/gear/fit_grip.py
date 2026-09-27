"""The spares held in the shield hand's fist, angled across the shield (the author, 2026-09-27: "The extra javelins
in-hand are actually not quite in the area where his grip would be, they should be at an angle with the shield so
that we see the shafts poking out from behind the shield on the lower side at an angle and the upper side"; the
lead: in the closed fist that holds the shield, tilted diagonally to the shield, heads above its top edge and butts
below its bottom edge, fanned slightly so they read as separate shafts). For the look VANGUARD_LOOK=2
(vanguard_gear.LOOK); bundle_socket.json (fit_bundle.py) stays the look-1 socket.

The fist: at the idle's first pose his left fingers curl round a channel; its centre is the mean of the four
fingers' joints (knuckle to tip) and its axis runs from the little finger's joints to the index finger's, which
leans 25 degrees out from the board's upright. The spares go through that centre, along that axis turned by
TILT (degrees in the board's plane, + toward the board's outer edge) and LEAN (degrees out of it, + toward the
board), and fanned FAN degrees either way in the board's plane (B one way, C the other). The search tries every
TILT, LEAN, FAN and a shift of the centre across the channel, over the idle, walk, run and the rebuilt throw
(javelin kits), for the most clearance from the board, his body (with the war helmet on), his right arm and his
left forearm and sleeve beyond the fist (the fist itself holds them), with each shaft showing at least SHOW m
beyond the board's outline above and below the fist at the idle.

Writes art/vanguard/gear/grip_socket.json: the fist frame in the left hand's frame, the chosen turn, each spare's
frame in it, the clearances per pose and what shows beyond the board. kits.py puts the spares on it (look 2).

  blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend \
      --python art/vanguard/gear/fit_grip.py
"""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import core_common as c  # noqa: E402  (puts art/tools on the path)
import gear_kit as gk  # noqa: E402
import magpie  # noqa: E402
import shield  # noqa: E402
import sulitsa  # noqa: E402
import war_helmet  # noqa: E402

OUT = HERE / "grip_socket.json"
FINGERS = ("index", "middle", "ring", "pinky")
TILTS = (-10.0, 0.0, 10.0, 20.0)
LEANS = (0.0, 8.0, 16.0)
FANS = (4.0,)
SHIFTS = (0.0,)                             # m across the channel, along the board's normal
SHOW = 0.15                                 # m of each shaft beyond the board's outline, above and below the fist
FIST = 0.07                                 # m: the forearm and sleeve may meet a shaft this near the fist's centre
RADIUS = ((-0.060, 0.056, 0.0155), 0.0127)  # the grip binding and the shaft (fit_bundle.py)
ALONG = np.arange(-0.74, 0.94, 0.04)
POSES = ([("idle", "Vanguard_Idle_Javelin", f) for f in range(1, 33, 8)]
         + [("walk", "Vanguard_Walk_Javelin", f) for f in range(1, 34, 4)]
         + [("run", "Vanguard_Run_Javelin", f) for f in range(1, 34, 4)]
         + [("throw", "Vanguard_Throw", f) for f in range(1, 33, 2)])
DIGITS = ("hand", "thumb", "index", "middle", "ring", "pinky")


def radius(z):
    lo, hi, r = RADIUS[0]
    return r if lo <= z <= hi else RADIUS[1]


def tree(objs, mask=None):
    """A world BVH of the objects' evaluated meshes; its .owners lists (first triangle, object name)."""
    cos, trs, base, owners, count = [], [], 0, [], 0
    for o in objs:
        co, tr = gk.world_mesh(o)
        if mask is not None:
            tr = tr[mask[tr].all(axis=1)]
        cos.append(co)
        trs.append(tr + base)
        owners.append((count, o.name))
        base += len(co)
        count += len(tr)
    bvh = BVHTree.FromPolygons(np.vstack(cos).tolist(), np.vstack(trs).tolist(), all_triangles=True)
    return bvh, owners


def owner(owners, index):
    return [name for first, name in owners if first <= index][-1]


def fist_frame(rig):
    """The fist's channel in the left hand's frame now: origin at its centre, Z along it (toward the index
    finger), Y along the board's normal made square to Z, X = Y x Z."""
    hand = rig.matrix_world @ rig.pose.bones["hand_l"].matrix
    joints = {f: [rig.matrix_world @ rig.pose.bones[f"{f}_0{i}_l"].head for i in (1, 2, 3)]
              + [rig.matrix_world @ rig.pose.bones[f"{f}_03_l"].tail] for f in FINGERS}
    means = {f: sum(js, Vector()) / len(js) for f, js in joints.items()}
    centre = sum(means.values(), Vector()) / len(means)
    z = (means["index"] - means["pinky"]).normalized()
    n = c.SHIELD.matrix_world.to_3x3().col[1].normalized()
    y = (n - z * n.dot(z)).normalized()
    x = y.cross(z)
    world = Matrix((x, y, z)).transposed().to_4x4()
    world.translation = centre
    return hand.inverted() @ world


def turn(tilt, lean, fan, shift):
    """A spare's frame in the fist frame: shifted across the channel, turned by the tilt and fan (about Y, the
    board's normal; + leans the head toward -X, the board's outer edge, see the module's notes) and the lean
    (about X; + brings the head toward the board)."""
    m = Matrix.Translation((0.0, shift, 0.0))
    m = m @ Matrix.Rotation(math.radians(-(tilt + fan)), 4, "Y") @ Matrix.Rotation(math.radians(-lean), 4, "X")
    return m


def outside(points_board, hull):
    """Which points (the board's X, Z) lie outside the board's convex outline `hull` (counter-clockwise)."""
    out = np.zeros(len(points_board), bool)
    for (x0, z0), (x1, z1) in zip(hull, np.roll(hull, -1, axis=0)):
        out |= (x1 - x0) * (points_board[:, 1] - z0) - (z1 - z0) * (points_board[:, 0] - x0) < 0
    return out


def convex_hull(p):
    p = sorted(map(tuple, p))
    def half(pts):
        h = []
        for q in pts:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(q)
        return h
    lower, upper = half(p), half(p[::-1])
    return np.array(lower[:-1] + upper[:-1])


def main():
    scene = bpy.context.scene
    sulitsa.install(), magpie.install(), shield.install("sample")
    war_helmet.install()
    import kits
    kits.throw_action()
    rig = c.RIG
    c.ac.play(rig, bpy.data.actions["Vanguard_Idle_Javelin"])
    c.ac.play(c.JAVELIN, bpy.data.actions["Vanguard_Idle_Javelin_Javelin_Path"])
    c.gear("javelin")
    scene.frame_set(1)
    bpy.context.view_layer.update()
    fist = fist_frame(rig)
    # the board's outline in its own frame at the idle (it rides the forearm, as the fist does)
    S = c.SHIELD.matrix_world
    sco, _str = gk.world_mesh(c.SHIELD)
    board = np.array([tuple(S.inverted() @ Vector(p)) for p in np.asarray(sco)])
    hull = convex_hull(board[:, [0, 2]])

    arms = bpy.data.objects["Male_Peasant_Arms"]
    names = {g.index: g.name for g in arms.vertex_groups}
    heavy = [names.get(max(v.groups, key=lambda e: e.weight).group, "") if len(v.groups) else ""
             for v in arms.data.vertices]
    arm_l = np.array([h.endswith("_l") and h.split("_")[0] not in DIGITS for h in heavy])
    arm_r = np.array([h.endswith("_r") for h in heavy])
    sleeve_l, sleeve_r = bpy.data.objects["Byzantine_Padded_Sleeve_L"], bpy.data.objects["Byzantine_Padded_Sleeve_R"]
    skip = {c.SHIELD.name, arms.name, sleeve_l.name, sleeve_r.name, c.JAVELIN.name, c.SWORD.name,
            *(s.name for s in c.SPARES)}
    body = [o for o in scene.objects if o.type == "MESH" and not o.hide_render and o.name not in skip
            and o.name != "Ground" and not o.name.startswith(("Vanguard_Death", "SM_", "Vanguard_Kite_Shield_Melee"))]
    cands = [(t, le, f, sh) for t in TILTS for le in LEANS for f in FANS for sh in SHIFTS]
    # what shows beyond the board at the idle, per candidate and spare
    H = rig.matrix_world @ rig.pose.bones["hand_l"].matrix
    shows = {}
    for cand in cands:
        t, le, f, sh = cand
        vis = []
        for sign in (1, -1):
            m = S.inverted() @ H @ fist @ turn(t, le, sign * f, sh)
            pts = np.array([tuple(m @ Vector((0.0, 0.0, float(z)))) for z in ALONG])
            out = outside(pts[:, [0, 2]], hull)
            step = float(ALONG[1] - ALONG[0])
            vis.append((round(float(out[ALONG > 0].sum() * step), 3), round(float(out[ALONG < 0].sum() * step), 3)))
        shows[cand] = vis
    worst = {cand: {} for cand in cands}
    where_worst = {}
    per_pose = {}
    for state, action, frame in POSES:
        c.ac.play(rig, bpy.data.actions[action])
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        H = rig.matrix_world @ rig.pose.bones["hand_l"].matrix
        trees = {"shield": tree([c.SHIELD]), "body": tree(body), "right arm": tree([arms], arm_r),
                 "left forearm": tree([arms], arm_l), "sleeves": tree([sleeve_l, sleeve_r])}
        for cand in cands:
            t, le, f, sh = cand
            for sign in (1, -1):
                m = H @ fist @ turn(t, le, sign * f, sh)
                for name, (bvh, owners) in trees.items():
                    best, where = 9.0, None
                    for z in ALONG:
                        if name in ("left forearm", "sleeves") and abs(z) < FIST:
                            continue
                        hit = bvh.find_nearest(m @ Vector((0.0, 0.0, float(z))), 0.3)
                        if hit[0] is not None and hit[3] - radius(float(z)) < best:
                            best, where = hit[3] - radius(float(z)), (round(float(z), 2), owner(owners, hit[2]))
                    w = worst[cand]
                    if best < w.get(name, 9.0):
                        w[name] = best
                        where_worst.setdefault(cand, {})[name] = (f"{state} {frame}", "B" if sign > 0 else "C", where)
                    if cand == (0.0, 0.0, FANS[0], SHIFTS[len(SHIFTS) // 2]):
                        per_pose.setdefault(f"{state} {frame}", {})[f"{'B' if sign > 0 else 'C'} {name}"] = round(best * 1000, 1)

    def score(cand):
        w = worst[cand]
        vis = min(min(a, b) for a, b in shows[cand])
        return (vis >= SHOW, min(w.values()), -abs(cand[0]) - abs(cand[1]))

    best = max(cands, key=score)
    t, le, f, sh = best
    ranked = sorted(cands, key=score, reverse=True)[:8]
    report = {
        "fist": {"bone_role": "left_hand", "bone": "hand_l",
                 "description": "The left fist's channel at the idle's first pose (fit_grip.py): its centre and axis "
                                "(Z, toward the index finger), Y along the shield's normal.",
                 "translation_m": [round(v, 6) for v in fist.translation],
                 "rotation_wxyz": [round(v, 7) for v in fist.to_quaternion().normalized()]},
        "turn": {"tilt_deg": t, "lean_deg": le, "fan_deg": f, "shift_m": sh},
        "spares": {k: {"translation_m": [round(v, 6) for v in m.translation],
                       "rotation_wxyz": [round(v, 7) for v in m.to_quaternion().normalized()]}
                   for k, m in (("B", turn(t, le, f, sh)), ("C", turn(t, le, -f, sh)))},
        "shows_beyond_board_m": {"B": {"above": shows[best][0][0], "below": shows[best][0][1]},
                                 "C": {"above": shows[best][1][0], "below": shows[best][1][1]}},
        "clearance": "mm from each spare's axis to the nearest surface less the shaft's radius (15.5 mm on the grip "
                     "binding, 12.7 mm elsewhere); negative is a crossing. The fist holds them; the left forearm and "
                     "sleeves are measured only beyond FIST of its centre.",
        "worst_mm": {k: round(v * 1000, 1) for k, v in worst[best].items()},
        "worst_where": {k: {"pose": p, "spare": sp, "along_m": wh[0] if wh else None, "object": wh[1] if wh else None}
                        for k, (p, sp, wh) in where_worst[best].items()},
        "ranked": [{"turn": list(cd), "worst_mm": {k: round(v * 1000, 1) for k, v in worst[cd].items()},
                    "where": where_worst[cd], "shows_m": shows[cd]} for cd in ranked],
        "per_pose_mm_untilted": per_pose,
        "poses": len(POSES)}
    if OUT.exists():
        n = 1
        while OUT.with_name(f"{OUT.name}.bak.v{n}").exists():
            n += 1
        OUT.rename(OUT.with_name(f"{OUT.name}.bak.v{n}"))
    OUT.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## best", json.dumps(report["turn"]), json.dumps(report["worst_mm"]), json.dumps(report["shows_beyond_board_m"]))
    for r in report["ranked"]:
        print("## ranked", json.dumps(r))


main()
