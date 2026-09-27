"""Item 3: the Cataphract's celebrate on the Knight carrier (CARRIER_KNIGHT.md, state 3), both families.

- Authored slots 480-575 (family A, the mace) and 1200-1295 (family B, the lance): phases 13-24 in 8
  facings, straight on from idle phase 12 (idle and celebrate are one 24-phase sequence). The game requests
  one slot late (481-576 / 1201-1296); the layout stays as authored, like the native art.
- Delay 4, 5 updates per entry; table 13-22, 21-16, 23, 24, twice (36 entries, 4.5 s). So 12 into 13,
  16 into 23, 24 into 13 and 24 into idle 1 must all be ordinary steps; family B's idle also plays 13
  into 1.
The motion: 13-15 the rider raises the weapon from the walk's hold, leaning back and turning to it, head
up; 16-22 he shakes it overhead (family A: the mace waved out and in; family B: the lance pumped up and
down, the pennant flying), and the table plays the shake forward and back; 23-24 he brings it down, 24
close to the hold again. The horse lifts its head with the raise and tosses it through the shake (the
source Attack_Headbutt's high-headed frames, blended in from the idle's standing pose).

Run after cat_ride.py (its calibration) on Sol's Cataphract outfit from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 art/outfits/outfit_cataphract.blend \
      --python art/cataphract/b3/cat_celebrate.py
then:  py -3 art/horse/sheet.py cat_celebrate art/cataphract/b3
"""

import math
import sys
from pathlib import Path

from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cat_common as cc  # noqa: E402
import cat_idle as ci  # noqa: E402

br, bm, hc = cc.br, cc.bm, cc.hc
PHASES = list(range(13, 25))
DELAY, IDLE_DELAY = 5, ci.DELAY
TABLE = (list(range(13, 23)) + list(range(21, 15, -1)) + [23, 24]) * 2          # 36 entries, 4.5 s
# share of the way from the hold to the raise: the steps 12-13-14-15-16 and 16-23-24-(idle) 1 even out
RAISE = {13: 0.20, 14: 0.47, 15: 0.77, 23: 0.67, 24: 0.33}
ARC = Vector((-0.06, -0.08, 0.0))           # the fist's path bulges out and forward on the way up (at mid-raise)
ELBOW_ARC = Vector((-0.05, 0.0, 0.04))      # and the elbow's out and up
# on the way up and down: the mace swings up with the forearm (the hand's set on it blended between the
# ends); the lance keeps upright (its frame blended, the hand following it)
RAISE_MODE = {"A": "forearm", "B": "weapon"}
SHAKE_SWIVEL = (-15.0, -7.5, 0.0, 7.5, 15.0)  # the shake's keys keep the elbow near the centre key's
# the hand's turn on the forearm stays within this of the hold's (the centre key) or of the centre key's (the
# shake's keys): no corkscrew wrists; within that, the straightest wrist, a little preferring less turn
TWIST_MAX, TWIST_SHAKE_MAX, TWIST_COST = 40.0, 25.0, 0.10
SHAKE = {16: "C", 17: "P", 18: "C", 19: "Q", 20: "C", 21: "P", 22: "C"}
# the raised keys, per family: the fist (saddle frame: x left, y back, z up), the shaft's directions tried,
# the body (chest lean, chest turn, head's yaw and pitch; deg; + turns left, + pitch looks down), the horse's
# Attack_Headbutt frame offset from its highest head, the pennant's swing. Family A holds the mace up above
# and ahead of the right shoulder and waves it out and in; family B lifts the lance and pumps it.
DIRS_A = [(dx, dy) for dy in (-0.3, 0.0, 0.3, 0.6) for dx in (-0.4, -0.15, 0.1, 0.35)]
DIRS_B = [(dx, dy) for dx in (0.02, 0.06) for dy in (-0.05, 0.05)]
KEYS = {
    "A": {"C": (Vector((-0.28, -0.20, 0.92)), DIRS_A, (-4.0, -10.0, (-15.0, -16.0)), 0, 0.0),
          "P": (Vector((-0.42, -0.16, 0.88)), [(dx - 0.35, dy) for dx, dy in DIRS_A], (-3.0, -16.0, (-22.0, -14.0)), 1, 0.0),
          "Q": (Vector((-0.16, -0.22, 0.90)), [(dx + 0.35, dy) for dx, dy in DIRS_A], (-5.0, -4.0, (-8.0, -18.0)), -1, 0.0)},
    "B": {"C": (Vector((-0.40, -0.28, 0.58)), DIRS_B, (-1.0, -6.0, (-10.0, -12.0)), 0, 0.0),
          "P": (Vector((-0.40, -0.26, 0.70)), DIRS_B, (-2.0, -8.0, (-12.0, -16.0)), 1, 28.0),
          "Q": (Vector((-0.40, -0.30, 0.50)), DIRS_B, (0.0, -4.0, (-8.0, -10.0)), -1, -24.0)}}
BASE_BODY = (br.LEAN - ci.BREATH, 0.0, (0.0, br.HEAD_DOWN))    # idle phase 1


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_deg(a, b, t):
    return a + (((b - a + 180.0) % 360.0) - 180.0) * t


def hand_twist(st, pose):
    """The right hand's turn about its own axis from the grip file's straight wrist (deg)."""
    base = (pose.m["lowerarm_r"] @ pose.rel["hand_r"]).to_quaternion()
    q = st.sc.grip["r"]["straight"].inverted() @ base.inverted() @ pose.m["hand_r"].to_quaternion()
    return math.degrees(2.0 * math.atan2(q.y, q.w))


def body_at(a, b, t):
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), (lerp(a[2][0], b[2][0], t), lerp(a[2][1], b[2][1], t)))


def head_high_frame(st):
    """Attack_Headbutt's frame with the horse's head highest (from 14 on: before that it butts low)."""
    best = None
    for f in range(14, 29):
        hp = st.horse_pose("Attack_Headbutt", float(f))
        z = (hp["Head"] @ Vector((0.0, st.sc.horse.data.bones["Head"].length, 0.0))).z
        best = max(best or (z, f), (z, f))
    return best[1]


def solve_keys(st, fam, horse, hold_twist):
    """Each raised key's hold: the shaft's direction, the turn in the fist and the elbow swivel, for the
    straightest wrist with the hand's turn on the forearm kept near the walk's hold (`hold_twist`; the shake's
    keys near the centre key's, their elbows too), the weapon clear of the rider (fist left out), the horse
    and the caparison."""
    out = {}
    for k, (point, dirs, body, _hf, _sw) in KEYS[fam].items():      # "C" first: the others keep near it
        hp = st.set_horse(horse[k])
        S = br.saddle_frame(hp, st.s0, st.torso_rest)
        rs = S.to_3x3()
        pose0, _rep = st.rider.body(S, lean=body[0], twist=body[1], look=body[2], digits=st.digits)
        tw_ref, tw_max = (hold_twist, TWIST_MAX) if k == "C" else (out["C"]["twist"], TWIST_SHAKE_MAX)
        swivels = cc.SWIVELS if k == "C" else [out["C"]["swivel"] + d for d in SHAKE_SWIVEL]
        cands = []
        for d in [Vector((dx, dy, 1.0)).normalized() for dx, dy in dirs]:
            for r in cc.ROLLS:
                hand = st.weapon_hand(st.weapon(S, fam, r, point=point, direction=d), fam)
                for sw in swivels:
                    pose = pose0.clone()
                    rep = st.rider._arm(pose, "r", hand, rs, sw)
                    turn = abs(lerp_deg(0.0, hand_twist(st, pose) - tw_ref, 1.0))
                    if rep["short_mm"] > 1.0 or turn > tw_max:
                        continue
                    cands.append((rep["wrist_deg"] + TWIST_COST * turn, rep["wrist_deg"], tuple(d), r, sw,
                                  hand_twist(st, pose)))
        if not cands:
            raise RuntimeError(f"celebrate key {fam}{k}: no hold within reach and the turn limit")
        cands.sort()
        chosen = None
        for cost, wrist, d, r, sw, tw in cands[:12]:              # cheapest first: the first clear one wins
            g_rel = S.inverted() @ st.grip_frame(fam, st.weapon(S, fam, r, point=point, direction=Vector(d)))
            hits = weapon_hits(st, fam, S, S @ g_rel, sw, body)
            if chosen is None or hits < chosen[0]:
                chosen = (hits, wrist, d, r, sw, g_rel, tw)
            if hits == 0:
                break
        out[k] = {"g_rel": chosen[5], "swivel": chosen[4], "wrist_deg": round(chosen[1], 1), "crossings": chosen[0],
                  "direction": [round(v, 3) for v in chosen[2]], "roll": chosen[3], "twist": round(chosen[6], 1)}
    return out


def weapon_hits(st, fam, S, grip_m, swivel, body):
    pose, _rep, w = st.hold(S, fam, grip_m, swivel, lean=body[0], twist=body[1], look=body[2])
    bm.apply_rider(st.sc, pose)
    obj = st.mace if fam == "A" else st.lance
    obj.matrix_basis = w
    cc.bpy.context.view_layer.update()
    grip = (pose.m["hand_r"] @ st.sock_r).translation
    return (cc.crossings([obj], bm.tree_away(st.body, grip, 0.12))
            + cc.crossings([obj], cc.tree_of([st.sc.horse_mesh, st.barding])))


def celebrate_frames(st):
    sc = st.sc
    fh = head_high_frame(st)
    base = st.horse_basis("Idle", 0.0)
    frames, keys_out = [], {}
    for fam in "AB":
        horse = {k: st.horse_basis("Attack_Headbutt", float(fh + v[3])) for k, v in KEYS[fam].items()}
        c = st.calib[fam]

        def end(basis, g_rel, sw, body, c=c, fam=fam):
            """One end of the raise: the wrist's and the elbow's places in the saddle frame, and the hand's
            rotation on the forearm (and its turn about its own axis)."""
            hp = st.set_horse(basis)
            S = br.saddle_frame(hp, st.s0, st.torso_rest)
            g = st.grip_frame(fam, st.weapon(S, fam, c["roll"])) if g_rel is None else S @ g_rel
            pose, _rep, _w = st.hold(S, fam, g, sw, lean=body[0], twist=body[1], look=body[2])
            on_arm = (pose.m["lowerarm_r"] @ pose.rel["hand_r"]).to_quaternion().inverted() @ pose.m["hand_r"].to_quaternion()
            return {"wrist": S.inverted() @ pose.head("hand_r"), "elbow": S.inverted() @ pose.head("lowerarm_r"),
                    "on_arm": on_arm, "twist": hand_twist(st, pose), "g_rel": S.inverted() @ g}

        # the raise's two ends: the walk's hold (the horse standing) and the centre key
        hold = end(base, None, c["swivel"], BASE_BODY)
        keys = solve_keys(st, fam, horse, hold["twist"])
        keys_out[fam] = {k: {kk: vv for kk, vv in v.items() if kk != "g_rel"} for k, v in keys.items()}
        keys_out[fam]["hold"] = {"swivel": c["swivel"], "twist": round(hold["twist"], 1)}
        top = end(horse["C"], keys["C"]["g_rel"], keys["C"]["swivel"], KEYS[fam]["C"][2])
        if hold["on_arm"].dot(top["on_arm"]) < 0.0:
            top["on_arm"] = -top["on_arm"]
        for p in PHASES:
            if p in SHAKE:
                k = SHAKE[p]
                basis, body, swing = horse[k], KEYS[fam][k][2], KEYS[fam][k][4]
                hp = st.set_horse(basis)
                S = br.saddle_frame(hp, st.s0, st.torso_rest)
                pose, rep, w = st.hold(S, fam, S @ keys[k]["g_rel"], keys[k]["swivel"], lean=body[0], twist=body[1],
                                       look=body[2])
            else:                   # on the way up or down: wrist and elbow along their paths, the hand's set on
                t = RAISE[p]        # the forearm blended between the two ends'
                basis, body, swing = cc.blend_basis(base, horse["C"], t), body_at(BASE_BODY, KEYS[fam]["C"][2], t), 0.0
                hp = st.set_horse(basis)
                S = br.saddle_frame(hp, st.s0, st.torso_rest)
                pose, rep = st.rider.body(S, lean=body[0], twist=body[1], look=body[2], digits=st.digits)
                rs = S.to_3x3()
                rep["arm_l"] = st.rider._arm(pose, "l", st.rein_hand(S, st.calib["reins"]["roll"]), rs,
                                             st.calib["reins"]["swivel"])
                bulge = math.sin(math.pi * t)
                if RAISE_MODE[fam] == "weapon":         # the lance keeps upright: its frame is blended, the hand follows it
                    g_rel = cc.blend(hold["g_rel"], top["g_rel"], t)
                    g_rel = Matrix.Translation(ARC * bulge) @ g_rel
                    hand_m = st.weapon_hand(st.from_grip(fam, S @ g_rel), fam)
                    wrist = hand_m.translation
                else:
                    wrist = S @ (hold["wrist"].lerp(top["wrist"], t) + ARC * bulge)
                elbow = S @ (hold["elbow"].lerp(top["elbow"], t) + ELBOW_ARC * bulge)
                sh = pose.head("upperarm_r")
                u = (wrist - sh).normalized()
                pole = (elbow - sh) - u * (elbow - sh).dot(u)
                short, _bend = br.hinge_limb(pose, "upperarm_r", "lowerarm_r", wrist, pole, st.sc.signs["upperarm_r"])
                if RAISE_MODE[fam] == "weapon":
                    q = hand_m.to_quaternion()
                else:                                   # the mace swings up with the forearm, the wrist cocking
                    q = (pose.m["lowerarm_r"] @ pose.rel["hand_r"]).to_quaternion() @ hold["on_arm"].slerp(top["on_arm"], t)
                pose.set("hand_r", Matrix.Translation(pose.head("hand_r")) @ q.to_matrix().to_4x4())
                rep["arm_r"] = {"short_mm": short * 1000, "wrist_deg": br.wrist_bend(pose, "r", st.sc.grip["r"]["straight"])}
                w = st.from_grip(fam, pose.m["hand_r"] @ st.sock_r)
            frames.append({"fam": fam, "p": p, "horse": (None, basis), "hp": hp, "S": S, "pose": pose, "rep": rep,
                           "props": st.props(pose, hp, S, fam, w, swing=swing)})
    return frames, keys_out, fh


def main():
    st = cc.Stage()
    st.load_calibration()
    sc = st.sc
    idle = ci.idle_frames(st)
    for f in idle:
        f["horse"] = ("Idle", f["frame"])
    cel, keys, fh = celebrate_frames(st)
    frames = idle + cel                                   # idle A 0-11, idle B 12-23, celebrate A 24-35, B 36-47

    def at(fam, p):
        base = {"A": 0, "B": 12}[fam] if p <= 12 else {"A": 24, "B": 36}[fam]
        return base + (p - 1 if p <= 12 else p - 13)

    def show(i):
        f = frames[i]
        st.show(f["horse"][0], f["horse"][1], f["pose"], f["props"])

    pairs = [(12, 13)] + [(p, p + 1) for p in range(13, 22)] + [(16, 23), (23, 24), (24, 13), (24, 1)]
    checks = {}
    for fam in "AB":
        per = {"weapon_horse": [], "weapon_rider": []}
        for p in PHASES:
            i = at(fam, p)
            show(i)
            f = frames[i]
            weapon = st.mace if fam == "A" else st.lance
            grip = (f["pose"].m["hand_r"] @ st.sock_r).translation
            per["weapon_horse"].append(cc.crossings([weapon], cc.tree_of([sc.horse_mesh, st.barding, st.skirt.obj])))
            per["weapon_rider"].append(cc.crossings([weapon], bm.tree_away(st.body, grip, 0.12)))
            for key, n in st.helmet_crossings(weapon).items():
                per.setdefault(key, []).append(n)
        cross = {k: max(v) for k, v in per.items()}
        print("## crossings per phase 13-24", fam, per)
        reps = [frames[at(fam, p)]["rep"] for p in PHASES]
        fam_pairs = pairs + ([(13, 1)] if fam == "B" else [])
        steps = {f"{a}_to_{b}": {"rider": cc.pose_gap(frames[at(fam, a)]["pose"], frames[at(fam, b)]["pose"]),
                                 "horse": cc.horse_gap(frames[at(fam, a)]["hp"], frames[at(fam, b)]["hp"])}
                 for a, b in fam_pairs}
        checks[fam] = {
            "wrist_deg_max": {x: round(max(r[f"arm_{x}"]["wrist_deg"] for r in reps), 1) for x in "lr"},
            "wrist_deg_per_phase_r": [round(r["arm_r"]["wrist_deg"], 1) for r in reps],
            "arms_short_mm_max": {x: round(max(r[f"arm_{x}"]["short_mm"] for r in reps), 1) for x in "lr"},
            "ball_off_stirrup_mm_max": round(max(r[f"leg_{x}"]["ball_off_mm"] for r in reps for x in "lr"), 1),
            "crossings_max": cross, "steps_deg": steps, "keys": keys[fam]}
    print("## head-high frame", fh)
    print("## checks", checks)
    if cc.NORENDER:
        for fam in "AB":
            print("## worst bones", fam, {f"{a}_to_{b}": (cc.pose_gap(frames[at(fam, a)]["pose"], frames[at(fam, b)]["pose"], True),
                                                    cc.horse_gap(frames[at(fam, a)]["hp"], frames[at(fam, b)]["hp"], True))
                                          for a, b in pairs})
        return
    state = "cat_celebrate"
    blocks = []
    for fam in "AB":
        b = hc.render_views(state, 12, lambda i, fam=fam: show(at(fam, 13 + i)), st.objects, [str(p) for p in PHASES],
                            tag=fam, turntable=sc.tt)
        b["heading"] = f"family {fam}, {cc.FAMILIES[fam]}: phases 13-24"
        blocks.append(b)
    seq = ([(at("A", p), IDLE_DELAY) for p in (9, 10, 11, 12)] + [(at("A", p), DELAY) for p in TABLE]
           + [(at("A", p), IDLE_DELAY) for p in (1, 2, 3, 4)]
           + [(at("B", p), IDLE_DELAY) for p in list(range(1, 14)) + list(range(1, 13))]
           + [(at("B", p), DELAY) for p in TABLE] + [(at("B", p), IDLE_DELAY) for p in (1, 2, 3, 4)])
    movie = hc.render_mp4(state, len(frames), show, st.objects, seq, state, turntable=sc.tt)
    a, b = checks["A"], checks["B"]

    def worst(c, key):
        return max(v[key] for v in c["steps_deg"].values())
    notes = [
        "Carrier: Knight celebrate (state 3), authored 480-575 (family A) / 1200-1295 (family B), phases 13-24 in 8 facings, "
        "straight on from idle phase 12; delay 4 (5 updates per entry); table 13-22, 21-16, 23, 24, twice (4.5 s). The game "
        "requests one slot late (481-576 / 1201-1296); the layout stays as authored.",
        "13-15: the rider raises the weapon from the walk's hold, leaning back, turning to it, head up; 16-22: he shakes it "
        "overhead (A: the mace waved out and in; B: the lance pumped up and down, the pennant flying), played forward and "
        "back; 23-24: he brings it down. The horse lifts its head with the raise and tosses it (source Attack_Headbutt, "
        f"frames {fh - 1}-{fh + 1}, blended in from the idle's standing pose).",
        f"Wrists from straight, worst phase: family A rein / mace hand {a['wrist_deg_max']['l']} / {a['wrist_deg_max']['r']} deg, "
        f"family B {b['wrist_deg_max']['l']} / {b['wrist_deg_max']['r']} deg. Arms short {max(a['arms_short_mm_max'].values())} / "
        f"{max(b['arms_short_mm_max'].values())} mm; feet on the treads within "
        f"{max(a['ball_off_stirrup_mm_max'], b['ball_off_stirrup_mm_max'])} mm.",
        f"Steps the table plays (12-13, 13-22, 16-23, 23-24, 24-13, 24 to idle 1; B also 13 to idle 1), largest bone turn: "
        f"rider {worst(a, 'rider')} / {worst(b, 'rider')} deg, horse {worst(a, 'horse')} / {worst(b, 'horse')} deg (A / B).",
        f"Crossings (triangle pairs, worst phase, A / B): weapon/horse and caparison {a['crossings_max']['weapon_horse']} / "
        f"{b['crossings_max']['weapon_horse']}, weapon/rider (fist left out) {a['crossings_max']['weapon_rider']} / "
        f"{b['crossings_max']['weapon_rider']}, weapon/helmet {a['crossings_max']['weapon_helmet']} / "
        f"{b['crossings_max']['weapon_helmet']}, hands/helmet {a['crossings_max']['hands_helmet']} / "
        f"{b['crossings_max']['hands_helmet']}, head through the helmet {a['crossings_max']['head_helmet']} / "
        f"{b['crossings_max']['head_helmet']}, plume/rider, helmet and weapon {a['crossings_max']['plume_rider_weapon']} / "
        f"{b['crossings_max']['plume_rider_weapon']}; the aventail presses the coat and the shoulders "
        f"({a['crossings_max']['helmet_torso']} / {b['crossings_max']['helmet_torso']}).",
        "Movie timing: family A: idle 9-12, the celebrate table once, idle 1-4; family B: its idle run 1-13 (13 is the "
        "celebrate's first frame) and 1-12, the celebrate table, idle 1-4. One frame per update at 40 per second."]
    hc.write_sheet_manifest(state, blocks, "Cataphract celebrate: families A (mace) and B (lance), phases 13-24", notes,
                            movie, per_row=12)
    hc.write_json(cc.DATA / "celebrate.json", {"checks": checks, "table": TABLE, "head_high_frame": fh})
    print("## done")


if __name__ == "__main__":
    main()
