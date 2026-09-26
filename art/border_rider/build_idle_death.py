"""The Border Rider's mounted idle and his two deaths on the Horse Archer carrier
(art/hoplite/CARRIER_HORSE_ARCHER.md). Both layers use the same slots in these states.

- idle (state 1): slots 1200-1455, 32 phases (24 used) in 8 facings, delay 5 (6 updates per entry);
  table 1 x29, 2-21, 20, 19, 19, 20-24, 24, 24, 23-12, then back to 1 (71 entries, 10.65 s). The native
  art is a 32-phase loop with phase 12 close to phase 1, so: 1-12 the horse's own idle there and back
  (a small sway of the head), 12-24 a gesture played forward and back (the horse lowers its head, the
  rider looks to his left and lets his shoulders drop), 25-32 the gesture's return, 32 into 1. The
  rider holds the bow with the shot's grip (br_common.BOW_GRIP), the reins in the same fist, the right
  fist on his thigh; the slung spear swings on its pendulum over the loop.
- deaths: 560-751 (states 112-116, the fall) and 752-943 (state 111, the same fall with an arrow in the
  rider), 24 phases in 8 facings, delay 2 (3 updates); 1-23 once, then 24 held 60 entries (1.7 s of
  fall, 4.5 s of corpse). The carrier's own art: the horse rears and falls onto its side with the
  rider; lance, bow and shield drop. Here: the horse rears (a pitch about its hind hooves) and comes
  down into the source's Death (Quaternius, CC0), falling onto its left side; the rider rides the rear,
  lets go of the bow as the horse goes over, slides off to the left and lands on his back beyond the
  horse's back, arms at his sides; the bow and the slung spear drop free to the ground. The arrow death
  has a thick review arrow in the rider's chest from phase 1, and the rider recoils from it.

Run on the uniform-scale base from the repository root, after build_mounted.py:
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/border_rider/build_idle_death.py [-- idle death death_arrow]
then:  py -3 art/horse/sheet.py <state> art/border_rider
"""

import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_mounted as bm  # noqa: E402

br, hc = bm.br, bm.hc
UP = Vector((0.0, 0.0, 1.0))
IDLE_TABLE = [1] * 29 + list(range(2, 22)) + [20, 19, 19] + list(range(20, 25)) + [24, 24] + list(range(23, 11, -1))
IDLE_DELAY = 6
DEATH_TABLE = list(range(1, 24)) + [24] * 60
DEATH_DELAY = 3
GRAVITY = 9.81

# the death: the rear (deg of pitch about the hind hooves) per phase, the source Death's frame per phase
REAR = {1: 0, 2: 7, 3: 14, 4: 19, 5: 22, 6: 20, 7: 13, 8: 6, 9: 2}
DEATH_FRAMES = {1: 0.0, 7: 2.0, 19: 20.0, 24: 30.0}   # eased linearly between these phases
LET_GO, SLIDE, LAND = 8, 8, 15      # the bow leaves the hand; the rider leaves the saddle; he is down
SPEAR_OFF = 9                       # the slung spear slips off


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


def keyed(keys, p):
    ks = sorted(keys)
    if p <= ks[0]:
        return keys[ks[0]]
    for a, b in zip(ks, ks[1:]):
        if a <= p <= b:
            return keys[a] + (keys[b] - keys[a]) * (p - a) / (b - a)
    return keys[ks[-1]]


def blend_basis(a, b, w):
    out = {}
    for n in a:
        ta, qa, _ = a[n].decompose()
        tb, qb, _ = b[n].decompose()
        if qa.dot(qb) < 0.0:
            qb = -qb
        out[n] = Matrix.Translation(ta.lerp(tb, w)) @ qa.slerp(qb, w).to_matrix().to_4x4()
    return out


def build_death_arrow():
    """The death's review arrow, thick and readable at sprite size (like the Hoplite's and the Sentinel's):
    0.90 m, shaft 34 mm across, a 70 mm iron head, three big pale fletchings. The nock at the origin,
    +Z to the head."""
    bm_ = bmesh.new()
    br.add_tube(bm_, [(0, 0, 0.0), (0, 0, 0.82)], 0.017, segments=6, mat_index=0)
    br.add_tube(bm_, [(0, 0, 0.82), (0, 0, 0.86), (0, 0, 0.90)], 0.034, segments=4, mat_index=1)
    for k in range(3):
        rot = Matrix.Rotation(2 * math.pi * k / 3, 3, "Z")
        br.add_box(bm_, rot @ Vector((0.034, 0.0, 0.10)), (0.040, 0.006, 0.15), rot=rot, mat_index=2)
    return br.mesh_object("BR_Death_Arrow", bm_, [br.material("br_wood", "wood"), br.material("br_iron", "iron"),
                                                  br.material("br_feather", "feather")])


class Stage:
    """The scene (build_mounted's setup and kit), the rider from data/mounted.json."""

    def __init__(self):
        self.sc, self.rider, self.hr, self.torso_rest, self.back_z, self.s0, _calib = bm.setup()
        saved = json.loads((br.DATA / "mounted.json").read_text(encoding="utf-8"))
        bm.load_calibration(self.rider, saved["calibration"])
        self.kit = bm.build_kit(self.sc, self.rider, self.hr, self.back_z)
        sc = self.sc
        self.horse_tt_rest = sc.horse_tt.matrix_basis.copy()
        print("## horse turntable", [tuple(round(v, 3) for v in r) for r in sc.horse_tt.matrix_world],
              "horse", [tuple(round(v, 3) for v in r) for r in sc.horse.matrix_world])
        self.pose0 = br.Pose(sc.rig).fk({})
        self.rest_rot = {n: self.pose0.m[n].to_3x3() for n in self.pose0.order}
        self.arrow = build_death_arrow()
        self.arrow.parent = sc.tt
        self.bow = self.kit["bow"]
        self.bow_in = self.rider.bow_in_hand(self.rider.roll)
        pts = [v.co for v in self.bow.data.vertices]
        self.bow_low = min(p.x for p in pts), min(p.y for p in pts)
        self.spear = self.kit["spear"]

    def horse_pose(self, action, frame, rear=0.0, lift_to_ground=False):
        """The horse at `frame` of `action`, reared `rear` deg about its hind hooves (and lifted so no part
        is below the ground): the horse's pose bones (armature space) and the rear's matrix (world)."""
        sc = self.sc
        sc.horse_tt.matrix_basis = self.horse_tt_rest
        hp = sc.horse_pose(action, frame)
        r = Matrix.Identity(4)
        if rear:
            hooves = [hp[b] @ Vector((0.0, sc.horse.data.bones[b].length, 0.0)) for b in ("FFB.L", "FFB.R")]
            pivot = (hooves[0] + hooves[1]) / 2
            pivot.z = hc.GROUND_Z
            r = Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(-rear), 4, "X") @ Matrix.Translation(-pivot)
            sc.horse_tt.matrix_basis = r @ self.horse_tt_rest
            bpy.context.view_layer.update()
        if lift_to_ground:                           # the source Death dips below the ground: lift it out
            low = self.lowest([sc.horse_mesh])
            if low < hc.GROUND_Z:
                r = Matrix.Translation((0.0, 0.0, hc.GROUND_Z - low)) @ r
                sc.horse_tt.matrix_basis = r @ self.horse_tt_rest
                bpy.context.view_layer.update()
        return hp, r

    def seated(self, S, hp, absorb=0.0, lean=None, twist=0.0, look=(0.0, None), swivel_l=None):
        """The riding pose on saddle frame S (the ride's hold, reins and thigh fist)."""
        rider = self.rider
        pose, rep = rider.body(S, lean=lean, twist=twist, look=look, absorb=absorb)
        bow = rider.riding_bow(S, absorb)
        rs = S.to_3x3()
        rep["arm_l"] = rider._arm(pose, "l", bow @ self.bow_in.inverted(), rs, rider.swivel_l if swivel_l is None else swivel_l)
        rep["arm_r"] = rider._arm(pose, "r", rider.thigh_hand(pose), rs, rider.swivel_r)
        return pose, rep, bow

    def lying(self, pelvis_at, heading):
        """The rider on his back on the ground, head toward `heading` (a horizontal direction), arms at his
        sides with the elbows a little bent, knees soft, head turned a little: a Pose."""
        pose = br.Pose(self.sc.rig).fk(self.rider.digits)
        for side, s in (("l", 1.0), ("r", -1.0)):
            sh = pose.head(f"upperarm_{side}")
            pose.aim(f"upperarm_{side}", sh + Vector((s * 0.10, 0.03, -0.30)))
            el = pose.head(f"lowerarm_{side}")
            pose.aim(f"lowerarm_{side}", el + Vector((s * 0.03, -0.10, -0.22)))
            kn = pose.head(f"calf_{side}")
            pose.aim(f"calf_{side}", kn + Vector((0.0, 0.08, -0.40)))          # the knee a little bent
        pose.rotate("Head", Quaternion(UP, math.radians(25.0)))
        head0 = pose.head("pelvis")
        lie = Quaternion(Vector((1.0, 0.0, 0.0)), math.radians(-90.0))       # supine, head to +Y
        turn = Vector((0.0, 1.0, 0.0)).rotation_difference(Vector(heading).normalized())
        rot = (turn @ lie).to_matrix().to_4x4()
        pose.apply("pelvis", Matrix.Translation(pelvis_at) @ rot @ Matrix.Translation(-head0))
        return pose

    def apply(self, pose):
        bm.apply_rider(self.sc, pose)

    def lowest(self, objs):
        return min(float(hc.ac.world_mesh(o)[0][:, 2].min()) for o in objs)


def settle_on_ground(stage, pose_fn, target=None):
    """Shift a lying pose so the rider's lowest point rests on the review ground."""
    target = hc.GROUND_Z if target is None else target
    pose = pose_fn(0.0)
    stage.apply(pose)
    low = stage.lowest(stage.sc.body)
    return pose_fn(target - low)


def drop(start, v0, t, ground, spin_to, spin_t):
    """A prop let go at matrix `start` with velocity v0: its matrix after t s, falling until its origin is
    `ground` high, turning toward `spin_to` (a 3x3) over `spin_t` s."""
    tl, ql, _ = start.decompose()
    fall = max(0.0, (v0.z + math.sqrt(max(v0.z ** 2 + 2 * GRAVITY * (tl.z - ground), 0.0))) / GRAVITY)
    tt = min(t, fall)
    p = tl + v0 * tt + Vector((0.0, 0.0, -0.5 * GRAVITY * tt * tt))
    if t >= fall:
        p.z = ground
    q = ql.slerp(spin_to.to_quaternion(), smooth(t / spin_t))
    return Matrix.Translation(p) @ q.to_matrix().to_4x4()


def idle_frames(stage):
    """The 32 idle phases: horse pose, saddle, the rider's pose, and the bow."""
    sc = stage.sc
    out = []
    for p in range(1, 33):
        if p <= 12:                                  # the horse's idle there and back: 1-6 out, 6-12 home
            action, frame = "Idle", 30.0 * (1.0 - abs(p - 6.5) / 5.5) if p > 1 else 0.0
            gest = 0.0
        elif p <= 24:                                # the gesture: the head lowered, 12 to 24
            action, frame = "Idle_Headlow", 48.0 * (p - 12) / 12.0
            gest = smooth((p - 12) / 12.0)
        else:                                        # its return, 24 to 32 (never requested)
            action, frame = "Idle_Headlow", 48.0 + 52.0 * (p - 24) / 8.0
            gest = 1.0 - smooth((p - 24) / 8.0)
        hp, _r = stage.horse_pose(action, frame)
        S = br.saddle_frame(hp, stage.s0, stage.torso_rest)
        breath = 1.2 * math.sin(math.pi * (p - 1) / 5.5) if p <= 12 else 0.0
        pose, rep, bow = stage.seated(S, hp, lean=br.LEAN + breath + 5.0 * gest, look=(28.0 * gest, br.HEAD_DOWN + 4.0 * gest))
        out.append({"p": p, "action": action, "frame": frame, "hp": hp, "S": S, "pose": pose, "rep": rep, "bow": bow,
                    "rear": Matrix.Identity(4)})
    return out


def death_frames(stage, arrow):
    """The 24 death phases."""
    sc = stage.sc
    out = []
    for p in range(1, 25):
        hp, r = stage.horse_pose("Death", keyed(DEATH_FRAMES, p), REAR.get(p, 0.0), lift_to_ground=True)
        S = r @ br.saddle_frame(hp, stage.s0, stage.torso_rest)
        lean = br.LEAN
        if arrow:                                    # the recoil from the hit, then he slumps
            lean = {1: -10.0, 2: -6.0, 3: 2.0, 4: 10.0, 5: 14.0}.get(p, 14.0)
        pose, rep, bow = stage.seated(S, hp, lean=lean, look=(0.0, 18.0 if arrow and p > 2 else None))
        out.append({"p": p, "hp": hp, "S": S, "rear": r, "pose": pose, "rep": rep, "bow": bow,
                    "action": "Death", "frame": keyed(DEATH_FRAMES, p)})
    # where he lands: beyond the fallen horse's back, head toward its tail, on his back
    last = out[-1]["S"]
    out_dir = last.to_3x3().col[2].copy()
    out_dir.z = 0.0
    out_dir.normalize()
    land = last.translation + out_dir * 0.62
    land.z = 0.30

    def lie(dz, land=land):
        return stage.lying(land + Vector((0.0, 0.0, dz)), Vector((0.0, 1.0, 0.0)))
    ground_pose = settle_on_ground(stage, lie)
    lying_basis = ground_pose.basis()
    end = ground_pose.head("pelvis")
    for f in out:
        p = f["p"]
        if p > SLIDE:
            t = min(1.0, (p - SLIDE) / (LAND - SLIDE))
            start = f["pose"].head("pelvis")
            pose = br.Pose(sc.rig).fk(blend_basis(f["pose"].basis(), lying_basis, smooth(t)))
            # the pelvis's path: pushed off sideways first, a little up, then falling
            d = end - start
            want = (start + Vector((d.x, d.y, 0.0)) * (1.0 - (1.0 - t) ** 2) + Vector((0.0, 0.0, d.z)) * t * t
                    + UP * 0.12 * math.sin(math.pi * t))
            pose.apply("pelvis", Matrix.Translation(want - pose.head("pelvis")))
            f["pose"] = pose
            f["off_saddle"] = round(t, 2)
    return out, land


def props_for_deaths(stage, frames, arrow):
    """The bow let go at LET_GO and the slung spear at SPEAR_OFF, both dropping to the ground; the arrow
    in the chest (the arrow death); the reins from the bit to the fist, hanging free once let go."""
    sc, kit = stage.sc, stage.kit
    dt = DEATH_DELAY / hc.UPDATES_PER_S
    anchors = kit["anchors"]
    lines = [br.spear_rest_line(f["pose"], anchors) for f in frames]
    for f, (piv, d) in zip(frames, lines):
        x = f["pose"].m["spine_03"].to_3x3().col[0]
        x = (x - d * x.dot(d)).normalized()
        f["spear"] = Matrix.Translation(piv - d * br.SPEAR_TIES[1]) @ Matrix((x, d.cross(x), d)).transposed().to_4x4()
    pre = [f for f in frames if f["p"] < SPEAR_OFF]    # until it slips off, kept off the (slumping) back
    trees = []
    for f in pre:
        stage.apply(f["pose"])
        trees.append(bm.tree_of(sc.body))
    pushed, _push = br.push_clear([f["spear"] for f in pre], trees,
                                  [0.5 * (f["pose"].head("spine_01") + f["pose"].tail("spine_03")) for f in pre])
    for f, m in zip(pre, pushed):
        f["spear"] = m
    out_dir = frames[-1]["S"].to_3x3().col[2].copy()   # the way the horse fell: the rider and the spear go on
    out_dir.z = 0.0
    out_dir.normalize()
    for f in frames:
        f["bow_m"] = f["pose"].m["hand_l"] @ stage.bow_in
    # let go: each drops from where the last two phases in hand put it, turning to lie flat
    bow_let = frames[LET_GO - 3]["bow_m"], frames[LET_GO - 2]["bow_m"]
    spear_let = frames[SPEAR_OFF - 3]["spear"], frames[SPEAR_OFF - 2]["spear"]
    flat_bow = Matrix.Rotation(math.radians(25.0), 3, "Z") @ Matrix.Rotation(math.radians(90.0), 3, "Y")
    flat_spear = Matrix.Rotation(math.radians(-90.0), 3, "X") @ Matrix.Rotation(math.radians(20.0), 3, "Y")
    for f in frames:
        p = f["p"]
        hand = f["pose"].m["hand_l"]
        if p >= LET_GO:
            v0 = (bow_let[1].translation - bow_let[0].translation) / dt
            f["bow_m"] = drop(bow_let[1], v0, (p - LET_GO + 1) * dt, 0.02, flat_bow, 0.45)
        if p >= SPEAR_OFF:
            v0 = (spear_let[1].translation - spear_let[0].translation) / dt + out_dir * 1.6 + UP * 0.5
            f["spear"] = drop(spear_let[1], v0, (p - SPEAR_OFF + 1) * dt, 0.02, flat_spear, 0.5)
        f["strap_on"] = p < SPEAR_OFF
        if f["strap_on"]:
            f["strap"] = br.strap_path(f["pose"], anchors, f["spear"])
        bit_l, bit_r = f["rear"] @ f["hp"]["Head"] @ kit["bit"][1], f["rear"] @ f["hp"]["Head"] @ kit["bit"][-1]
        if p < LET_GO:
            grip = (hand @ sc.grip["l"]["socket"]).translation
            f["reins"] = br.rein_path(bit_l, bit_r, grip, f["bow_m"])
        else:                                          # let go: a loop hanging from the bit
            hang = (bit_l + bit_r) / 2 + Vector((0.0, 0.0, -0.35))
            hang.z = max(hang.z, hc.GROUND_Z + 0.02)
            f["reins"] = br.rein_path(bit_l, bit_r, hang, f["bow_m"])
        f["arrow"] = None
        if arrow:                                      # in the chest, a little right of centre, from the front
            c3 = f["pose"].m["spine_03"]
            entry = c3 @ (stage.pose0.m["spine_03"].inverted() @ Vector((-0.07, -0.13, 1.26)))
            d = c3.to_3x3() @ (stage.rest_rot["spine_03"].inverted() @ Vector((0.15, 0.95, -0.25)).normalized())
            f["arrow"] = bm_frame(entry - d.normalized() * 0.66, d)     # 0.66 m of it showing, the head inside
    return frames


def bm_frame(nock, direction):
    z = Vector(direction).normalized()
    x = UP - z * UP.dot(z)
    x = x.normalized() if x.length > 1e-6 else z.orthogonal().normalized()
    return Matrix.Translation(nock) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()


def idle_props(stage, frames):
    """The idle's slung spear on its pendulum over the loop (4.8 s), the strap and the reins."""
    kit = stage.kit
    anchors, bit = kit["anchors"], kit["bit"]
    lines = [br.spear_rest_line(f["pose"], anchors) for f in frames]
    spears, sway = br.simulate_spear([a for a, _b in lines], [b for _a, b in lines],
                                     [f["pose"].m["spine_03"].to_3x3().col[0].copy() for f in frames],
                                     cycle_s=len(frames) * IDLE_DELAY / hc.UPDATES_PER_S)
    for f, m in zip(frames, spears):
        f["spear"], f["strap_on"] = m, True
        f["strap"] = br.strap_path(f["pose"], anchors, m)
        f["bow_m"] = f["pose"].m["hand_l"] @ stage.bow_in
        grip = (f["pose"].m["hand_l"] @ stage.sc.grip["l"]["socket"]).translation
        f["reins"] = br.rein_path(f["hp"]["Head"] @ bit[1], f["hp"]["Head"] @ bit[-1], grip, f["bow_m"])
        f["arrow"] = None
    return frames, sway


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["idle", "death", "death_arrow"]
    stage = Stage()
    sc, kit = stage.sc, stage.kit
    spear, strap, reins = kit["spear"], kit["strap"], kit["reins"]
    report_path = br.DATA / "idle_death.json"
    report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.exists() else {"states": {}}
    everything = lambda: kit["objects"] + [stage.arrow] + sc.body  # noqa: E731
    for state in argv:
        if state == "idle":
            frames, sway = idle_props(stage, idle_frames(stage))
            table, delay = IDLE_TABLE, IDLE_DELAY
        else:
            frames, land = death_frames(stage, state == "death_arrow")
            frames = props_for_deaths(stage, frames, state == "death_arrow")
            sway = None
            table, delay = DEATH_TABLE, DEATH_DELAY

        def show(i, frames=frames):
            f = frames[i]
            stage.horse_pose(f["action"], f["frame"], 0.0)
            sc.horse_tt.matrix_basis = f["rear"] @ stage.horse_tt_rest
            bpy.context.view_layer.update()
            stage.apply(f["pose"])
            stage.bow.matrix_world = sc.tt.matrix_world @ f["bow_m"]
            spear.matrix_basis = f["spear"]
            strap.hide_render = not f["strap_on"]
            if f["strap_on"]:
                bm.set_strap(strap, f["strap"])
            bm.set_reins(reins, f["reins"])
            stage.arrow.hide_render = f["arrow"] is None
            if f["arrow"] is not None:
                stage.arrow.matrix_basis = f["arrow"]
            bpy.context.view_layer.update()

        # checks
        legs = [o for o in sc.body if o.name in ("Male_Peasant_Legs", "Male_Peasant_Feet")]
        rest = [o for o in sc.body if o not in legs]
        cross = {"legs_horse": [], "body_horse": [], "spear_horse": [], "bow_horse": [], "spear_rider": []}
        lows = {"rider": [], "horse": [], "bow": [], "spear": []}
        for i, f in enumerate(frames):
            show(i)
            ht = bm.tree_of([sc.horse_mesh])
            cross["legs_horse"].append(bm.crossings(legs, ht))
            cross["body_horse"].append(bm.crossings(rest, ht))
            cross["spear_horse"].append(bm.crossings([spear], ht))
            cross["bow_horse"].append(bm.crossings([stage.bow], ht))
            cross["spear_rider"].append(bm.crossings([spear], bm.tree_of(sc.body)))
            lows["rider"].append(round(stage.lowest(sc.body) - hc.GROUND_Z, 3))
            lows["horse"].append(round(stage.lowest([sc.horse_mesh]) - hc.GROUND_Z, 3))
            lows["bow"].append(round(stage.lowest([stage.bow]) - hc.GROUND_Z, 3))
            lows["spear"].append(round(stage.lowest([spear]) - hc.GROUND_Z, 3))
        reps = [f["rep"] for f in frames]
        checks = {"crossings_per_phase": cross, "crossings_max": {k: max(v) for k, v in cross.items()},
                  "lowest_above_ground_m_per_phase": lows,
                  "lowest_above_ground_m_min": {k: min(v) for k, v in lows.items()}}
        if state == "idle":
            checks.update({
                "wrist_deg_max": {x: round(max(r[f"arm_{x}"]["wrist_deg"] for r in reps), 1) for x in "lr"},
                "arms_short_mm_max": {x: round(max(r[f"arm_{x}"]["short_mm"] for r in reps), 1) for x in "lr"},
                "ball_off_stirrup_mm_max": round(max(r[f"leg_{x}"]["ball_off_mm"] for r in reps for x in "lr"), 1),
                "spear_sway_deg": [round(min(sway), 2), round(max(sway), 2)],
                "pose_gap_deg": {"12_to_1": pose_gap(frames[11]["pose"], frames[0]["pose"]),
                                 "32_to_1": pose_gap(frames[31]["pose"], frames[0]["pose"]),
                                 "neighbours_max": max(pose_gap(a["pose"], b["pose"]) for a, b in zip(frames, frames[1:]))}})
        else:
            checks.update({
                "wrist_deg_max_while_seated": {x: round(max(r[f"arm_{x}"]["wrist_deg"] for r, f in zip(reps, frames)
                                                            if f["p"] <= SLIDE), 1) for x in "lr"},
                "rider_lands_at_m": [round(v, 2) for v in land],
                "let_go": {"bow": LET_GO, "spear": SPEAR_OFF, "rider_leaves_saddle": SLIDE, "rider_down": LAND}})
        report["states"][state] = {"checks": checks}
        print("## checks", state, {k: v for k, v in checks.items() if not k.endswith("per_phase")})
        print("## per phase", state, cross, lows)
        # renders
        n = len(frames)
        per = 16 if state == "idle" else 12
        blocks = []
        for start in range(0, n, per):
            sel = list(range(start, min(n, start + per)))
            b = hc.render_views(state, len(sel), lambda i, sel=sel: show(sel[i]), everything,
                                [str(frames[i]["p"]) for i in sel], tag=f"p{sel[0] + 1:02d}", turntable=sc.tt)
            b["heading"] = f"phases {sel[0] + 1}-{sel[-1] + 1}" + (" (25-32 exist but are never requested)"
                                                                   if state == "idle" and sel[0] >= 16 else "")
            blocks.append(b)
        movie = hc.render_mp4(state, n, show, everything, [(p - 1, delay) for p in table], state, turntable=sc.tt)
        hc.write_sheet_manifest(state, blocks, TITLES[state], notes(state, checks), movie, per_row=per)
        sc.horse_tt.matrix_basis = stage.horse_tt_rest
    hc.write_json(report_path, report)
    print("## done")


def pose_gap(a, b):
    """The largest angle (deg) between the same bone's armature-space rotation in two poses."""
    return round(max(math.degrees(a.m[n].to_quaternion().rotation_difference(b.m[n].to_quaternion()).angle)
                     for n in a.order if not n.startswith(("index", "middle", "ring", "pinky", "thumb"))), 1)


TITLES = {"idle": "Border Rider idle, mounted: 32 phases (24 used)",
          "death": "Border Rider death, the fall: 24 phases (states 112-116)",
          "death_arrow": "Border Rider death, the fall with an arrow: 24 phases (state 111)"}


def notes(state, c):
    if state == "idle":
        return [
            "Carrier: Horse Archer idle (state 1), slots 1200-1455 in both layers, 32 phases (24 used) in 8 facings, delay 5 "
            "(6 updates per entry); table 1 x29, 2-21, 20, 19, 19, 20-24, 24, 24, 23-12, then 1 again (10.65 s).",
            "1-12: the horse's own idle there and back (phase 12 is phase 1); 12-24: the gesture, played forward and back: the "
            "horse lowers its head, the rider looks to his left and lets his shoulders drop; 25-32 bring it home (32 into 1).",
            f"Rider: the ride's seat; the bow held with the shot's grip (BOW_GRIP), reins in the same fist; right fist on the "
            f"thigh. Wrists {c['wrist_deg_max']['l']} / {c['wrist_deg_max']['r']} deg; arms short {c['arms_short_mm_max']['l']} / "
            f"{c['arms_short_mm_max']['r']} mm; feet on the treads within {c['ball_off_stirrup_mm_max']} mm.",
            f"Slung spear on its pendulum over the loop: sway {c['spear_sway_deg'][0]}-{c['spear_sway_deg'][1]} deg. Crossings: "
            f"spear/horse {c['crossings_max']['spear_horse']}, bow/horse {c['crossings_max']['bow_horse']}, legs/horse "
            f"{c['crossings_max']['legs_horse']} (the inner thighs on the barrel, as in the ride).",
            f"Largest bone turn between phases {c['pose_gap_deg']['neighbours_max']} deg; 12 to 1: {c['pose_gap_deg']['12_to_1']} "
            f"deg; 32 to 1: {c['pose_gap_deg']['32_to_1']} deg.",
            "Movie timing: the game's table once, one frame per update at 40 per second."]
    arrow = state == "death_arrow"
    return [
        f"Carrier: Horse Archer death, slots {'752-943 (state 111)' if arrow else '560-751 (states 112-116)'} in both layers, "
        "24 phases in 8 facings, delay 2 (3 updates per entry); 1-23 once, then 24 held 60 entries (1.7 s of fall, 4.5 s "
        "of corpse).",
        "The horse rears (up to 22 deg about its hind hooves, phases 1-8) and comes down into the source's Death "
        "(Quaternius, CC0), falling onto its left side (phases 7-19), then settles.",
        (f"An arrow (the thick review arrow) in the rider's chest from phase 1; he recoils and slumps. " if arrow else "")
        + f"The rider rides the rear, lets go of the bow at phase {LET_GO}, leaves the saddle at {SLIDE} and is down on his "
        f"back at {LAND}, beyond the horse's back, arms at his sides; the slung spear slips off at {SPEAR_OFF}; bow and spear "
        "drop to the ground; the reins fall slack from the bit.",
        f"Crossings (triangle pairs, worst phase): rider's legs/horse {c['crossings_max']['legs_horse']}, rest of the rider/"
        f"horse {c['crossings_max']['body_horse']}, bow/horse {c['crossings_max']['bow_horse']}, spear/horse "
        f"{c['crossings_max']['spear_horse']}. Lowest points above the ground at worst: rider "
        f"{c['lowest_above_ground_m_min']['rider']} m, horse {c['lowest_above_ground_m_min']['horse']} m, bow "
        f"{c['lowest_above_ground_m_min']['bow']} m, spear {c['lowest_above_ground_m_min']['spear']} m.",
        "No blood pool (the native art has one at 24); it can be added at sprite time if wanted.",
        "Movie timing: the game's table once (6.3 s), one frame per update at 40 per second."]


if __name__ == "__main__":
    main()
