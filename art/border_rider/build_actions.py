"""Item 4: the Border Rider's actions on the Horse Archer carrier (art/hoplite/CARRIER_HORSE_ARCHER.md).

- shot: the rider draws and looses over the standing horse. The rider layer's 32 phases (slots 272-527):
  draw 1-20 (take an arrow from the quiver 1-6, nock 7-9, raise and pull 10-20), aim 21, release 22-32;
  the arrow leaves at phase 22 (the game flies its own arrow from there). Table: 1-20, 21 x2, 22 x4, 23-31,
  32 x4, 2 updates per entry (78 updates, 1.95 s). The horse plays its 32-phase standing loop, 4 updates
  per phase on the global clock (944-1199).
- shot_riding: the same 32 rider phases over the ride gait (the gallop here; horse slots 272-399 + x).
- melee: spear in the right hand, the bow in its case at the left hip, reins in the left fist: two
  overhand thrusts, striking at phases 8 and 17 (the carrier's hit sounds), 18 phases at 4 updates
  (72 updates, 1.8 s), the horse standing (slots 128-271).

Poses are keyed, weapon-led (the bow's frame, the string's nocking point, the spear's line) and eased
between keys (smoothstep). Each key's elbow swivel, the right fist's turn about the string or shaft and
the bow's cant were searched for the straightest wrists; they are eased between keys too, so elbows and
props do not jitter. The draw hand closes on the string like on a thin shaft (grip-wrap's B3 power grip).
The slung spear (shots) and the sling hanging from the spear in the hand (melee) run their physics over
each game timeline, twice over, keeping the second pass.

Run on the uniform-scale base from the repository root, after build_mounted.py (it reads
data/mounted.json's calibration):
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/border_rider/build_actions.py [-- shot shot_riding melee]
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

SHOT_TABLE = list(range(1, 21)) + [21, 21] + [22] * 4 + list(range(23, 32)) + [32] * 4
SHOT_DELAY = 2
MELEE_TABLE = list(range(1, 19))
MELEE_DELAY = 4
ANCHOR_REST = Vector((-0.10, -0.04, 1.495))     # the draw's anchor on the standing rest pose: on the jaw toward
                                                # the right ear, 3 cm off it ("draw to the ear", playbook 6.3)
BOW_REACH = 0.48            # shoulder to bow grip at full draw: the bow arm straight (this rig's arm)
NOCK_AHEAD = 0.40           # the bow in front of the chest while nocking
BRACE = 0.13
SPEAR_GRIP = 1.00           # the fist holds the spear this far from its butt
CANTS = (15.0, 30.0, 45.0)
NOCK_CANTS = (45.0, 60.0, 75.0)   # the bow lies over while the arrow is nocked
LEANS = (0.0, 10.0, 20.0)   # the bow's top leaning back toward the archer: the push grip crosses the palm
KEEP = (0.12, 0.06)         # search cost per degree of elbow swivel and of fist turn away from the last key
KEEP_MELEE = (0.2, 0.3)     # the thrusts: the fist keeps its turn on the shaft
ROLLS = list(range(0, 360, 30))
SWIVELS = bm.SWIVELS
UP = Vector((0.0, 0.0, 1.0))

# shot keys: chest twist (+ left; the draw turns the chest right so the left shoulder leads), lean, the
# head's yaw and pitch in the horse's frame (deg), and the hands' modes
SHOT_KEYS = {
    1: dict(twist=0, lean=6, look=(0, 4), left=("ride",), right=("thigh",)),
    4: dict(twist=-15, lean=10, look=(-30, 28), left=("ride",), right=("quiver",)),
    6: dict(twist=-12, lean=8, look=(-15, 18), left=("ride",), right=("arrow_up",)),
    9: dict(twist=-25, lean=8, look=(0, 20), left=("draw", 0.0), right=("string", 0.0)),
    12: dict(twist=-40, lean=7, look=(0, 6), left=("draw", 0.35), right=("string", 0.2)),
    16: dict(twist=-52, lean=8, look=(0, 2), left=("draw", 0.8), right=("string", 0.65)),
    20: dict(twist=-55, lean=9, look=(0, 0), left=("draw", 1.0), right=("string", 1.0)),
    21: dict(twist=-55, lean=9, look=(0, 0), left=("draw", 1.0), right=("string", 1.0)),
    22: dict(twist=-55, lean=9, look=(0, 0), left=("draw", 1.0), right=("release",)),
    24: dict(twist=-52, lean=8, look=(0, 1), left=("draw", 0.9), right=("release",)),
    28: dict(twist=-25, lean=7, look=(0, 3), left=("draw", 0.0), right=("quiver",)),   # ready for the next arrow
    32: dict(twist=0, lean=6, look=(0, 4), left=("ride",), right=("thigh",)),
}
ARROW_IN_HAND, ARROW_ON_STRING = range(5, 9), range(9, 22)

# melee keys: the spear's grip point in the saddle frame (x left, y back, z up), its pitch below level and
# yaw to the right (deg); two overhand thrusts, strikes at 8 and 17
MELEE_KEYS = {
    1: dict(twist=0, lean=8, look=(0, 10), spear=((-0.30, -0.05, 0.74), 18, 8)),
    4: dict(twist=-22, lean=6, look=(0, 10), spear=((-0.28, 0.20, 0.80), 22, 6)),
    6: dict(twist=2, lean=11, look=(-4, 13), spear=((-0.27, -0.12, 0.68), 28, 8)),
    8: dict(twist=24, lean=16, look=(-8, 16), spear=((-0.26, -0.44, 0.56), 34, 10)),
    10: dict(twist=6, lean=11, look=(-4, 12), spear=((-0.30, -0.12, 0.70), 24, 8)),
    13: dict(twist=-22, lean=7, look=(0, 10), spear=((-0.29, 0.19, 0.82), 20, 5)),
    15: dict(twist=3, lean=12, look=(-5, 14), spear=((-0.26, -0.14, 0.66), 29, 9)),
    17: dict(twist=27, lean=17, look=(-10, 18), spear=((-0.22, -0.47, 0.50), 38, 13)),
    18: dict(twist=12, lean=12, look=(-5, 13), spear=((-0.28, -0.20, 0.66), 26, 9)),
}
REINS_HAND = Vector((0.10, -0.30, 0.24))     # the left fist on the reins over the pommel (saddle frame)


def smooth(t):
    return t * t * (3.0 - 2.0 * t)


def bracket(keys, p, period=None):
    """Keys around phase p and the eased weight between them; with a period the keys wrap."""
    ks = sorted(keys)
    if p in keys:
        return p, p, 0.0
    lo = [k for k in ks if k < p]
    hi = [k for k in ks if k > p]
    k0 = lo[-1] if lo else ks[-1] - period
    k1 = hi[0] if hi else ks[0] + period
    return k0, k1, smooth((p - k0) / (k1 - k0))


def key_of(keys, k, period=None):
    return keys[k] if k in keys else keys[(k - 1) % period + 1]


def blend(a, b, w):
    ta, qa, _ = a.decompose()
    tb, qb, _ = b.decompose()
    return Matrix.Translation(ta.lerp(tb, w)) @ qa.slerp(qb, w).to_matrix().to_4x4()


def lerp_angle(a, b, w):
    d = (b - a + 180.0) % 360.0 - 180.0
    return a + d * w


def adiff(a, b):
    return abs((a - b + 180.0) % 360.0 - 180.0)


def frame_z(point, z, roll_deg, ref):
    """A frame at `point` with +Z along `z`, turned `roll_deg` about it from the reference axis `ref`."""
    z = Vector(z).normalized()
    x = Vector(ref) - z * Vector(ref).dot(z)
    if x.length < 1e-6:
        x = z.orthogonal()
    x.normalize()
    x = Quaternion(z, math.radians(roll_deg)) @ x
    return Matrix.Translation(Vector(point)) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()


class Actions:
    def __init__(self):
        self.sc, self.rider, self.hr, self.torso_rest, self.back_z, self.s0, calib = bm.setup()
        saved = json.loads((br.DATA / "mounted.json").read_text(encoding="utf-8"))
        bm.load_calibration(self.rider, saved["calibration"])
        self.calib = saved["calibration"]
        self.kit = bm.build_kit(self.sc, self.rider, self.hr, self.back_z, string=False)
        sc = self.sc
        self.quiver_rest = self.kit["quiver"].matrix_world.copy()
        self.case_rest = self.kit["case"].matrix_world.copy()
        self.pelvis_rest = br.Pose(sc.rig).fk({}).m["pelvis"].copy()
        self.head_rest = br.Pose(sc.rig).fk({}).m["Head"].copy()
        self.string = br.mesh_object("BR_String", bmesh.new(), br.material("br_string", "string"), parent=sc.tt)
        self.arrow = br.build_arrow()
        self.arrow.parent = sc.tt
        self.ends = [Vector(v) for v in self.kit["bow"]["string_ends"]]
        self.sock_l, self.sock_r = sc.grip["l"]["socket"], sc.grip["r"]["socket"]
        self.digits_r = {n: q.to_matrix().to_4x4() for n, q in sc.grip["r"]["digits"].items()}

    # ------------------------------------------------------------------ frames from the posed body
    def quiver(self, pose):
        return pose.m["pelvis"] @ self.pelvis_rest.inverted() @ self.quiver_rest

    def case(self, pose):
        return pose.m["pelvis"] @ self.pelvis_rest.inverted() @ self.case_rest

    def anchor(self, pose):
        return pose.m["Head"] @ self.head_rest.inverted() @ ANCHOR_REST

    @staticmethod
    def bow_axes(d, cant, lean):
        """The bow's frame axes: its back along the shot `d`, its top canted `cant` deg to the right and
        leaning `lean` deg back toward the archer (the arrow still rests on the grip)."""
        up = (UP - d * UP.dot(d)).normalized()
        z_b = Quaternion(d, math.radians(cant)) @ up
        side = d.cross(z_b).normalized()
        z_b = Quaternion(side, math.radians(lean)) @ z_b
        y_b = (d - z_b * d.dot(z_b)).normalized()
        return Matrix((y_b.cross(z_b), y_b, z_b)).transposed()

    def full_bow(self, pose, S, cant, lean=0.0):
        """Full draw: the arrow along the horse's forward line from the anchor; the grip where the straight
        bow arm reaches; the bow canted and leaning back as given."""
        d = (S.to_3x3() @ Vector((0.0, -1.0, 0.0)))
        d.z = 0.0
        d.normalize()
        a = self.anchor(pose)
        sh = pose.head("upperarm_l")
        # |a + d s - sh| = BOW_REACH
        v = a - sh
        b = v.dot(d)
        s = -b + math.sqrt(max(b * b - (v.length_squared - BOW_REACH ** 2), 0.0))
        grip = a + d * s
        return Matrix.Translation(grip) @ self.bow_axes(d, cant, lean).to_4x4(), (grip - a).length

    def nock_bow(self, pose, S, cant, lean=0.0):
        d = (S.to_3x3() @ Vector((0.0, -1.0, 0.0)))
        d.z = 0.0
        d.normalize()
        grip = pose.head("spine_03") + d * NOCK_AHEAD + UP * 0.07
        return Matrix.Translation(grip) @ self.bow_axes(d, cant, lean).to_4x4()

    def left_frame(self, pose, S, spec, prm, absorb):
        """The bow's frame for a key's left-hand mode."""
        mode = spec[0]
        if mode == "ride":
            return self.rider.riding_bow(S, absorb)
        full, _ = self.full_bow(pose, S, prm["cant"], prm["lean"])
        return blend(self.nock_bow(pose, S, prm["nock_cant"], prm["lean"]), full, spec[1])

    def right_frame(self, pose, S, spec, prm, bow, draw_len):
        """hand_r's frame for a key's right-hand mode, given the current bow frame."""
        mode = spec[0]
        if mode == "thigh":
            return self.rider.thigh_hand(pose)
        roll = prm["roll_r"]
        if mode in ("quiver", "arrow_up"):
            # the fist closes on the arrow's fletched end above the mouth, either way up
            q = self.quiver(pose)
            axis = q.to_3x3().col[2].normalized()
            point = q.translation + axis * (0.15 if mode == "quiver" else 0.52)
            z = -axis if prm.get("flip", 0.0) > 0.5 else axis
            return frame_z(point, z, roll, S.to_3x3().col[0]) @ self.sock_r.inverted()
        z_b = bow.to_3x3().col[2].normalized()
        if mode == "string":
            nock = bow @ Vector((0.0, -(BRACE + spec[1] * (draw_len - BRACE)), 0.0))
            return frame_z(nock, z_b, roll, bow.to_3x3().col[1]) @ self.sock_r.inverted()
        # release: the fist flies back past the jaw
        d = bow.to_3x3().col[1].normalized()
        right = d.cross(UP).normalized()
        nock = bow @ Vector((0.0, -draw_len, 0.0))
        point = nock - d * 0.10 + right * 0.04 + UP * 0.02
        return frame_z(point, z_b, roll, d) @ self.sock_r.inverted()

    # ------------------------------------------------------------------ one pose
    def shot_pose(self, p, S, absorb, prm_keys):
        k0, k1, w = bracket(SHOT_KEYS, p)
        s0, s1 = SHOT_KEYS[k0], SHOT_KEYS[k1]
        q0, q1 = prm_keys[k0], prm_keys[k1]
        pose, rep = self.rider.body(S, lean=s0["lean"] + (s1["lean"] - s0["lean"]) * w,
                                    twist=s0["twist"] + (s1["twist"] - s0["twist"]) * w,
                                    look=(s0["look"][0] + (s1["look"][0] - s0["look"][0]) * w,
                                          s0["look"][1] + (s1["look"][1] - s0["look"][1]) * w), absorb=absorb)
        prm = {k: lerp_angle(q0[k], q1[k], w) for k in q0}
        bow = blend(self.left_frame(pose, S, s0["left"], q0, absorb), self.left_frame(pose, S, s1["left"], q1, absorb), w)
        _full, draw_len = self.full_bow(pose, S, prm["cant"], prm["lean"])
        rs = S.to_3x3()
        rep["arm_l"] = self.rider._arm(pose, "l", bow @ self.rider.bow_in_hand(prm["roll_b"]).inverted(), rs, prm["swivel_l"])
        hand = blend(self.right_frame(pose, S, s0["right"], q0, bow, draw_len),
                     self.right_frame(pose, S, s1["right"], q1, bow, draw_len), w)
        rep["arm_r"] = self.rider._arm(pose, "r", hand, rs, prm["swivel_r"])
        return pose, rep, draw_len, prm["roll_b"]

    def melee_pose(self, p, S, prm_keys):
        k0, k1, w = bracket(MELEE_KEYS, p, period=18)
        s0, s1 = key_of(MELEE_KEYS, k0, 18), key_of(MELEE_KEYS, k1, 18)
        q0, q1 = prm_keys[(k0 - 1) % 18 + 1], prm_keys[(k1 - 1) % 18 + 1]
        pose, rep = self.rider.body(S, lean=s0["lean"] + (s1["lean"] - s0["lean"]) * w,
                                    twist=s0["twist"] + (s1["twist"] - s0["twist"]) * w,
                                    look=(s0["look"][0] + (s1["look"][0] - s0["look"][0]) * w,
                                          s0["look"][1] + (s1["look"][1] - s0["look"][1]) * w),
                                    digits={**self.rider.digits, **self.digits_r})
        prm = {k: lerp_angle(q0[k], q1[k], w) for k in q0}
        rs = S.to_3x3()
        spear = blend(self.spear_frame(S, s0["spear"], q0["roll_r"]), self.spear_frame(S, s1["spear"], q1["roll_r"]), w)
        hand = spear @ Matrix.Translation((0.0, 0.0, SPEAR_GRIP)) @ self.sock_r.inverted()
        rep["arm_r"] = self.rider._arm(pose, "r", hand, rs, prm["swivel_r"])
        rep["arm_l"] = self.rider._arm(pose, "l", self.reins_hand(S), rs, prm["swivel_l"])
        return pose, rep

    def spear_frame(self, S, line, roll):
        (gx, gy, gz), pitch, yaw = line
        rs = S.to_3x3()
        pitch, yaw = math.radians(pitch), math.radians(yaw)
        d = rs @ Vector((-math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), -math.sin(pitch)))
        grip = S @ Vector((gx, gy, gz))
        return frame_z(grip, d, roll, UP) @ Matrix.Translation((0.0, 0.0, -SPEAR_GRIP))

    def reins_hand(self, S):
        """The left fist on the reins over the pommel: the riding hold's fist moved there, turned by the
        rein turn found in search_reins (yaw about the vertical, then pitch about the saddle's side)."""
        bow = self.rider.riding_bow(S)
        hand = bow @ self.rider.bow_in_hand(self.rider.roll).inverted()
        rs = S.to_3x3()
        yaw, pitch = getattr(self, "rein_turn", (0.0, 0.0))
        turn = Quaternion(rs.col[0], math.radians(pitch)) @ Quaternion(rs.col[2], math.radians(yaw))
        rot = turn.to_matrix() @ hand.to_3x3()
        return Matrix.Translation(S @ REINS_HAND - rot @ self.sock_l.translation) @ rot.to_4x4()

    def search_reins(self, S):
        """The rein fist's turn with the straightest wrist over the melee keys (one turn for all)."""
        rs = S.to_3x3()
        best = None
        for yaw in (-60, -40, -20, 0, 20, 40, 60):
            for pitch in (-40, -20, 0, 20, 40):
                self.rein_turn = (yaw, pitch)
                worst = 0.0
                for k, spec in MELEE_KEYS.items():
                    pose, _rep = self.rider.body(S, lean=spec["lean"], twist=spec["twist"], look=spec["look"])
                    worst = max(worst, min(self.rider._arm(pose.clone(), "l", self.reins_hand(S), rs, sw)["wrist_deg"]
                                           for sw in SWIVELS[::2]))
                if best is None or worst < best[0]:
                    best = (worst, yaw, pitch)
        self.rein_turn = (best[1], best[2])
        return {"yaw_deg": best[1], "pitch_deg": best[2], "worst_wrist_deg": round(best[0], 2)}

    # ------------------------------------------------------------------ per-key searches
    def search_shot(self, S):
        """The full draw's cant and the nock's cant (fixed for the whole shot), then every key in time
        order: the bow's lean back, both elbows' swivels and the draw fist's turn, for the straightest wrists,
        the bow out of the horse, the targets in reach, and little change from the previous key."""
        horse_tree = bm.tree_of([self.sc.horse_mesh])
        bow_pts = [v.co.copy() for v in self.kit["bow"].data.vertices]
        rs = S.to_3x3()
        bodies = {k: self.rider.body(S, lean=s["lean"], twist=s["twist"], look=s["look"])[0] for k, s in SHOT_KEYS.items()}

        def left(k, cant, nock_cant, lean, roll_b, prev):
            bow = self.left_frame(bodies[k], S, SHOT_KEYS[k]["left"], {"cant": cant, "nock_cant": nock_cant, "lean": lean}, 0.0)
            hits = bm.inside_count(horse_tree, [bow @ v for v in bow_pts])
            inv = self.rider.bow_in_hand(roll_b).inverted()
            out = None
            for sw in SWIVELS:
                r = self.rider._arm(bodies[k].clone(), "l", bow @ inv, rs, sw)
                cost = r["wrist_deg"] + 60.0 * (r["short_mm"] > 1.0) + 100.0 * hits + (KEEP[0] * adiff(sw, prev) if prev is not None else 0.0)
                if out is None or cost < out[0]:
                    out = (cost, sw, r["wrist_deg"], hits, r["short_mm"] > 1.0)
            return out

        # the full draw fixes the cant and the bow's roll in the fist while shooting; the nock its own cant
        # (a roll far from the riding hold turns the bow over in the fist as it comes up: 0.04 per degree)
        full = [(left(20, c, 60.0, ln, rb, None)[0], c, rb) for c in CANTS for ln in LEANS for rb in ROLLS]
        for rb in ROLLS:
            print("## full draw, bow roll", rb, "best cost", round(min(f[0] for f in full if f[2] == rb), 1))
        _c, cant, roll_b = min((f[0] + 0.04 * adiff(f[2], self.rider.roll), f[1], f[2]) for f in full)
        nock_cant = min(((left(9, cant, c, ln, roll_b, None)[0], c) for c in NOCK_CANTS for ln in LEANS))[1]
        prm, prev_l, prev_r, prev_roll = {}, None, None, None
        for k in sorted(SHOT_KEYS):
            spec, pose = SHOT_KEYS[k], bodies[k]
            best = {"cant": cant, "nock_cant": nock_cant, "lean": 0.0, "swivel_l": self.rider.swivel_l, "roll_r": 0.0,
                    "swivel_r": self.rider.swivel_r, "flip": 0.0, "roll_b": float(self.rider.roll)}
            if spec["left"][0] == "draw":
                best["roll_b"] = float(roll_b)
                c = min((left(k, cant, nock_cant, ln, roll_b, prev_l) + (ln,) for ln in LEANS))
                best["lean"], best["swivel_l"] = c[5], c[1]
                best["_left"] = {"wrist_deg": round(c[2], 2), "bow_points_in_horse": c[3], "out_of_reach": c[4]}
            prev_l = best["swivel_l"]
            bow = self.left_frame(pose, S, spec["left"], best, 0.0)
            _f, draw_len = self.full_bow(pose, S, cant, best["lean"])
            if spec["right"][0] != "thigh":
                out = None
                for flip in ((0.0, 1.0) if spec["right"][0] in ("quiver", "arrow_up") else (0.0,)):
                    for roll in ROLLS:
                        hand = self.right_frame(pose, S, spec["right"], {"roll_r": roll, "flip": flip}, bow, draw_len)
                        for sw in SWIVELS:
                            r = self.rider._arm(pose.clone(), "r", hand, rs, sw)
                            cost = r["wrist_deg"] + 60.0 * (r["short_mm"] > 1.0)
                            if prev_r is not None:
                                cost += KEEP[0] * adiff(sw, prev_r) + KEEP[1] * adiff(roll, prev_roll)
                            if out is None or cost < out[0]:
                                out = (cost, roll, sw, flip, r["wrist_deg"], r["short_mm"] > 1.0)
                best["roll_r"], best["swivel_r"], best["flip"] = out[1], out[2], out[3]
                best["_right"] = {"wrist_deg": round(out[4], 2), "out_of_reach": out[5]}
            prev_r, prev_roll = best["swivel_r"], best["roll_r"]
            prm[k] = best
        return prm

    def search_melee(self, S):
        """Per key in time order: the fist's turn about the shaft and the elbow swivel for the straightest
        spear wrist, keeping close to the previous key; the rein hand's swivel."""
        prm, prev_r, prev_roll = {}, None, None
        rs = S.to_3x3()
        for k in sorted(MELEE_KEYS):
            spec = MELEE_KEYS[k]
            pose, _rep = self.rider.body(S, lean=spec["lean"], twist=spec["twist"], look=spec["look"])
            out = None
            for roll in ROLLS:
                hand = self.spear_frame(S, spec["spear"], roll) @ Matrix.Translation((0.0, 0.0, SPEAR_GRIP)) @ self.sock_r.inverted()
                for sw in SWIVELS:
                    r = self.rider._arm(pose.clone(), "r", hand, rs, sw)
                    cost = r["wrist_deg"] + 60.0 * (r["short_mm"] > 1.0)
                    if prev_r is not None:
                        cost += KEEP_MELEE[0] * adiff(sw, prev_r) + KEEP_MELEE[1] * adiff(roll, prev_roll)
                    if out is None or cost < out[0]:
                        out = (cost, roll, sw, r["wrist_deg"], r["short_mm"] > 1.0)
            left = min(((r["short_mm"] > 1.0, r["wrist_deg"], sw) for sw in SWIVELS
                        for r in [self.rider._arm(pose.clone(), "l", self.reins_hand(S), rs, sw)]))
            prm[k] = {"roll_r": out[1], "swivel_r": out[2], "swivel_l": left[2],
                      "_right": {"wrist_deg": round(out[3], 2), "out_of_reach": out[4]},
                      "_left": {"wrist_deg": round(left[1], 2)}}
            prev_r, prev_roll = out[2], out[1]
        return prm


def clean(prm):
    return {k: v for k, v in prm.items() if not k.startswith("_")}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["shot", "shot_riding", "melee"]
    act = Actions()
    sc, kit = act.sc, act.kit
    bow, spear, strap, reins, arrow, string = kit["bow"], kit["spear"], kit["strap"], kit["reins"], act.arrow, act.string
    report = {"calibration_from": "data/mounted.json", "states": {}}
    # the reference saddle for the searches: the standing horse
    hp_ref = sc.horse_pose("Horse_Idle_Phases", 1)
    s_ref = br.saddle_frame(hp_ref, act.s0, act.torso_rest)
    shot_prm = act.search_shot(s_ref) if any(s.startswith("shot") for s in argv) else None
    rein = act.search_reins(s_ref) if "melee" in argv else None
    melee_prm = act.search_melee(s_ref) if "melee" in argv else None
    gallop_saddles = [br.saddle_frame(sc.horse_pose("Horse_Gallop", k), act.s0, act.torso_rest) for k in range(32)]
    gallop_absorb = br.absorb_pitch(gallop_saddles)

    for state in argv:
        if state == "melee":
            table, delay = MELEE_TABLE, MELEE_DELAY
        else:
            table, delay = SHOT_TABLE, SHOT_DELAY
        total = len(table) * delay
        frames = []
        for u in range(2 * total):                   # two passes: the physics settle on the first
            p = table[(u // delay) % len(table)]
            if state == "shot":
                action, hf, absorb = "Horse_Idle_Phases", (u // 4) % 32 + 1, 0.0
            elif state == "shot_riding":
                action, hf, absorb = "Horse_Gallop", u % 32, gallop_absorb[u % 32]
            else:
                action, hf, absorb = "Horse_Idle_Phases", 1, 0.0
            hp = sc.horse_pose(action, hf)
            S = br.saddle_frame(hp, act.s0, act.torso_rest)
            if state == "melee":
                pose, rep = act.melee_pose(p, S, clean_all(melee_prm))
                draw_len, roll_b = None, act.rider.roll
            else:
                pose, rep, draw_len, roll_b = act.shot_pose(p, S, absorb, clean_all(shot_prm))
            frames.append({"u": u, "p": p, "action": action, "hf": hf, "hp": hp, "S": S, "pose": pose, "rep": rep,
                           "draw_len": draw_len, "roll_b": roll_b})
        # props per update
        for f in frames:
            pose, hp = f["pose"], f["hp"]
            hand_l, hand_r = pose.m["hand_l"], pose.m["hand_r"]
            if state == "melee":
                f["bow"] = act.case(pose) @ Matrix.Translation((0.0, 0.0, -0.28))
                f["nock"] = f["bow"] @ Vector((0.0, -BRACE, 0.0))
                f["arrow"] = None
                f["spear"] = hand_r @ act.sock_r @ Matrix.Translation((0.0, 0.0, -SPEAR_GRIP))
                grip = (hand_l @ act.sock_l).translation
            else:
                f["bow"] = hand_l @ act.rider.bow_in_hand(f["roll_b"])
                p = f["p"]
                d = f["bow"].to_3x3().col[1].normalized()
                sock = hand_r @ act.sock_r
                if p in ARROW_ON_STRING:
                    f["nock"] = sock.translation
                    f["arrow"] = br_frame(sock.translation, d)
                else:
                    f["nock"] = f["bow"] @ Vector((0.0, -BRACE, 0.0))
                    if p in ARROW_IN_HAND:              # drawn out of the quiver, head first down it,
                        down = -act.quiver(pose).to_3x3().col[2].normalized()     # then swung out to the
                        out = (f["S"].to_3x3() @ Vector((-1.0, -0.4, 0.25))).normalized()   # right, clear of
                        w = smooth(min(max((p - 6) / 3.0, 0.0), 1.0))                       # the horse
                        aim = down.slerp(out, 2 * w) if w < 0.5 else out.slerp(d, 2 * w - 1)
                        f["arrow"] = br_frame(sock.translation, aim)
                    else:
                        f["arrow"] = None
                grip = f["bow"].translation
            f["reins"] = br.rein_path(hp["Head"] @ kit["bit"][1], hp["Head"] @ kit["bit"][-1], grip, f["bow"])
        if state == "melee":
            loops = br.hanging_strap([f["spear"] for f in frames])
            for f, pts in zip(frames, loops):
                f["strap"] = (pts, [Vector((0.0, 0.0, 1.0))] * len(pts))
            sway, slide_max = [0.0], None
        else:
            lines = [br.spear_rest_line(f["pose"], kit["anchors"]) for f in frames]
            spears, sway = br.simulate_spear_seq([a for a, _b in lines], [b for _a, b in lines],
                                                 [f["pose"].m["spine_03"].to_3x3().col[0].copy() for f in frames])
            trees = []
            for f in frames:                         # the turned chest: push the spear off the back
                bm.apply_rider(sc, f["pose"])
                trees.append(bm.tree_of(sc.body))
            spears, pushes = br.push_clear(spears, trees, [0.5 * (f["pose"].head("spine_01") + f["pose"].tail("spine_03"))
                                                           for f in frames])
            for f, m in zip(frames, spears):
                f["spear"] = m
                f["strap"] = br.strap_path(f["pose"], kit["anchors"], m)
            sway = sway[total:]
            slide_max = round(max(pushes[total:]), 3)
        frames = frames[total:]                      # the second pass

        def show(i, frames=frames, state=state):
            f = frames[i]
            hc.play(sc.horse, bpy.data.actions[f["action"]])
            hc.frame_set(f["hf"])
            bm.apply_rider(sc, f["pose"])
            bow.matrix_world = f["bow"]
            top, bottom = f["bow"] @ act.ends[0], f["bow"] @ act.ends[1]
            br.replace_mesh(string, br.string_mesh(top, f["nock"], bottom))
            arrow.hide_render = f["arrow"] is None
            if f["arrow"] is not None:
                arrow.matrix_basis = f["arrow"]
            spear.matrix_basis = f["spear"]
            if state == "melee":
                bmh = bmesh.new()
                br.add_tube(bmh, f["strap"][0], 0.012, segments=4)
                br.replace_mesh(strap, bmh)
            else:
                bm.set_strap(strap, f["strap"])
            bm.set_reins(reins, f["reins"])
            bpy.context.view_layer.update()

        # checks
        first = {}
        for i, f in enumerate(frames):
            first.setdefault(f["p"], i)
        phases = sorted(first)
        reps = [frames[first[p]]["rep"] for p in phases]
        cross = {"bow_in_horse": [], "arrow_horse": [], "spear_horse": [], "spear_rider": []}
        for p in phases:
            show(first[p])
            ht = bm.tree_of([sc.horse_mesh])
            rt = bm.tree_of(sc.body)
            cross["bow_in_horse"].append(bm.inside_count(ht, [bow.matrix_world @ v.co for v in bow.data.vertices]))
            cross["arrow_horse"].append(0 if arrow.hide_render else bm.crossings([arrow], ht))
            cross["spear_horse"].append(bm.crossings([spear], ht))
            if state == "melee":                     # the shaft inside the fist is the grip, not a crossing
                grip = (frames[first[p]]["pose"].m["hand_r"] @ act.sock_r).translation
                cross["spear_rider"].append(crossings_away([spear], sc.body, grip, 0.12))
            else:
                cross["spear_rider"].append(bm.crossings([spear], rt))
        checks = {"arms_short_mm_max": {x: round(max(r[f"arm_{x}"]["short_mm"] for r in reps), 1) for x in "lr"},
                  "wrist_deg_max": {x: round(max(r[f"arm_{x}"]["wrist_deg"] for r in reps), 1) for x in "lr"},
                  "wrist_deg_per_phase": {x: [round(r[f"arm_{x}"]["wrist_deg"], 1) for r in reps] for x in "lr"},
                  "elbow_bend_deg": {x: [round(min(r[f"arm_{x}"]["elbow_deg"] for r in reps), 1),
                                         round(max(r[f"arm_{x}"]["elbow_deg"] for r in reps), 1)] for x in "lr"},
                  "feet_off_treads_mm_max": round(max(r[f"leg_{x}"]["ball_off_mm"] for r in reps for x in "lr"), 2),
                  "crossings_max": {k: max(v) for k, v in cross.items()},
                  "spear_sway_deg": [round(min(sway), 2), round(max(sway), 2)],
                  "spear_pushed_off_back_m_max": slide_max,
                  "per_phase": {"arms_short_mm": {x: [round(r[f"arm_{x}"]["short_mm"]) for r in reps] for x in "lr"},
                                "crossings": cross}}
        if state == "melee":
            tips = [frames[first[p]]["spear"] @ Vector((0.0, 0.0, br.SPEAR_LEN)) for p in phases]
            reach = [-t.y for t in tips]              # the unit faces -Y: how far forward the tip is
            checks["tip_forward_m_per_phase"] = [round(v, 3) for v in reach]
            checks["strike_phases"] = [phases[i] for i in range(18)
                                       if reach[i] >= reach[i - 1] and reach[i] >= reach[(i + 1) % 18]]
            checks["rein_fist"] = rein
        else:
            checks["draw_length_m"] = round(max(frames[first[p]]["draw_len"] for p in phases), 3)
        report["states"][state] = {"checks": checks,
                                   "keys": {str(k): v for k, v in (melee_prm if state == "melee" else shot_prm).items()}}
        print("## checks", state, {k: v for k, v in checks.items() if k != "wrist_deg_per_phase"})
        # renders
        count = len(phases)
        labels = [str(p) for p in phases]
        blocks = []
        for start in range(0, count, 16 if state != "melee" else 18):
            sel = phases[start:start + (16 if state != "melee" else 18)]
            b = hc.render_views(state, len(sel), lambda i, sel=sel: show(first[sel[i]]), lambda: kit["objects"] + [arrow, string] + sc.body,
                                [str(p) for p in sel], tag=f"p{sel[0]:02d}", turntable=sc.tt)
            b["heading"] = f"phases {sel[0]}-{sel[-1]}"
            blocks.append(b)
        if state == "shot":
            blocks.append(closeups(act, state, show, first, frames))
        movie = hc.render_mp4(state, len(frames), show, lambda: kit["objects"] + [arrow, string] + sc.body,
                              [(i, 1) for i in range(len(frames))] * 2, state, turntable=sc.tt)
        hc.write_sheet_manifest(state, blocks, TITLES[state], notes(state, checks), movie,
                                per_row=16 if state != "melee" else 18)
    hc.write_json(br.DATA / "actions.json", report)
    print("## done")


def crossings_away(objs, body, point, radius):
    """Triangle crossings of `objs` with the `body` meshes, leaving out the body's triangles within
    `radius` of `point` (the fist closed on a held shaft)."""
    from mathutils.bvhtree import BVHTree
    cos, tris, off = [], [], 0
    for o in body:
        co, tr = hc.ac.world_mesh(o)
        far = np.linalg.norm(co[tr].mean(axis=1) - np.array(point), axis=1) > radius
        cos.append(co)
        tris.append(tr[far] + off)
        off += len(co)
    tree = BVHTree.FromPolygons(np.vstack(cos).tolist(), np.vstack(tris).tolist(), all_triangles=True)
    return bm.crossings(objs, tree)


def br_frame(nock, direction):
    return frame_z(nock, direction, 0.0, UP)


def clean_all(prm):
    return {k: clean(v) for k, v in prm.items()}


CLOSE_PHASES = (9, 16, 20, 22)
CLOSE_VIEWS = {"above": (Vector((0.35, 0.45, -0.82)), "from above, behind"),
               "side": (Vector((0.9, -0.1, -0.35)), "from the right side")}


def closeups(act, state, show, first, frames):
    """The draw hand on the string (a new grip): 300 px tiles, 0.36 m across, clipped near the fist."""
    rows = []
    hc.setup_render(True)
    for name, (d, text) in CLOSE_VIEWS.items():
        cam = hc.gk.ensure_camera(f"BR_Draw_{name}")
        paths = []
        for i, p in enumerate(CLOSE_PHASES):
            show(first[p])
            target = (frames[first[p]]["pose"].m["hand_r"] @ act.sock_r).translation
            hc.gk.aim_camera(cam, target, d, 0.36)
            cam.data.clip_start, cam.data.clip_end = 30.0 - 0.3, 30.0 + 0.3
            path = hc.WORK / state / f"draw_{name}_{i:02d}.png"
            hc.gk.render_png(cam, path, (300, 300))
            paths.append(str(path))
        rows.append({"label": ["right fist on the string", text, "0.36 m across"], "paths": paths,
                     "labels": [f"phase {p}" for p in CLOSE_PHASES]})
    return {"heading": "new grip: the draw hand closed on the string (nock 9, pull 16, full draw 20, release 22)",
            "custom_rows": rows, "labels": [f"phase {p}" for p in CLOSE_PHASES]}


TITLES = {"shot": "Border Rider shot, standing: rider phases 1-32 over the standing horse",
          "shot_riding": "Border Rider shot while riding: rider phases 1-32 over the gallop",
          "melee": "Border Rider spear melee: 18 phases, strikes at 8 and 17"}


def notes(state, c):
    out = []
    if state.startswith("shot"):
        out += ["Carrier: Horse Archer shot, rider slots 272-527 (32 phases, 8 facings): draw 1-20 (arrow from the quiver 1-6, "
                "nock 7-9, raise and pull 10-20), aim 21, release 22-32; the arrow leaves at 22. Table 1-20, 21 x2, 22 x4, "
                "23-31, 32 x4 at 2 updates per entry (1.95 s).",
                f"Horse: {'its 32-phase standing loop, 4 updates per phase on the global clock (944-1199)' if state == 'shot' else 'the gallop, the ride gait (horse slots 272-399 + x show it with the rider legs only)'}. "
                "Shots go along the horse's forward line; the chest turns right so the left shoulder leads, the head faces the target.",
                f"Full draw {c['draw_length_m']} m to the right jaw; bow canted (searched, clear of the horse); the draw hand closes on "
                "the string like on a thin shaft (grip-wrap's B3 power grip).",
                f"Wrists from straight, worst phase: bow hand {c['wrist_deg_max']['l']} deg, draw hand {c['wrist_deg_max']['r']} deg "
                f"(limit 8). Arms short of their targets: {c['arms_short_mm_max']['l']} / {c['arms_short_mm_max']['r']} mm. Feet on the "
                f"treads {c['feet_off_treads_mm_max']} mm.",
                f"Crossings: bow points in the horse {c['crossings_max']['bow_in_horse']}, arrow/horse {c['crossings_max']['arrow_horse']}, "
                f"slung spear/horse {c['crossings_max']['spear_horse']}, spear/rider {c['crossings_max']['spear_rider']}. Slung spear "
                f"sway {c['spear_sway_deg'][0]}-{c['spear_sway_deg'][1]} deg.",
                "Sprite layers (later): the rider layer is the upper body only and must fit any horse phase; this review shows "
                "the whole rider seated on the horse as it moves."]
    else:
        out += ["Carrier: Horse Archer melee (also the attack on buildings), slots 128-271 in both layers, 18 phases at 4 updates "
                "(1.8 s): two overhand thrusts, hit sounds at phases 8 and 17.",
                f"Spear in the right fist (grip-wrap's B3 power grip, 1.0 m from the butt), its sling hanging in a loop with a damped "
                f"spring; bow in its case at the left hip; reins in the left fist over the pommel; the horse stands. The tip "
                f"reaches furthest forward at phases {c['strike_phases']}.",
                f"Wrists from straight, worst phase: spear hand {c['wrist_deg_max']['r']} deg, rein hand {c['wrist_deg_max']['l']} deg "
                f"(limit 8). Arms short: {c['arms_short_mm_max']['r']} / {c['arms_short_mm_max']['l']} mm. Crossings: spear/horse "
                f"{c['crossings_max']['spear_horse']}, spear/rider {c['crossings_max']['spear_rider']}."]
    out.append("Movie timing: the game's table, one frame per update at 40 per second, twice.")
    return out


if __name__ == "__main__":
    main()
