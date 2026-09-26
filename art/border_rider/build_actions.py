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
The shots keep one grip on the bow (it never turns over in the fist), chosen so the bow clears the horse
in every update of its standing loop and of the gallop; each game update then solves the bow arm near the
last update, and the draw arm over the whole timeline at once, for straight wrists without elbow pops.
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
from mathutils.bvhtree import BVHTree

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
# the shot keeps one grip on the bow throughout (no turning it over in the fist): the low hold's tilt and
# facing, the nock's and the full draw's cants are searched for that grip
HOLD_TILTS, HOLD_YAWS = (0.0, 25.0, 50.0, 75.0, 90.0), tuple(float(y) for y in range(-120, 121, 30))
HOLD_UP, HOLD_FWD = (0.0, 0.08, 0.16, 0.24), (0.06, 0.0, -0.06)   # the low hold may sit higher, further back or forward
GRIP_ROLLS = [float(r) for r in range(0, 360, 15)]
FULL_CANTS = (45.0, 55.0, 65.0, 75.0)
# the rider layer must fit any horse phase: the bow is judged against every update of the standing loop and
# of the gallop at these draw keys (with their blend of nock to full draw), and on the way from the low hold
# to the nock and back (the blend weights of phases 7-8 and 29-31)
PULL_KEYS = ((9, 0.0), (12, 0.35), (16, 0.8), (20, 1.0), (24, 0.9), (28, 0.0))
TRANSITIONS = ((9, (0.26, 0.74)), (28, (0.16, 0.5, 0.84)))
# the bow keeps this far from the horse's surface (m); contact = its triangles crossing the surface (x10)
# plus its points nearer than this. (A nearest-face normal test for points inside the horse flags points
# above the neck's crest that are well clear of it, so it is not used for the bow.)
CLEAR = 0.03
# every game update of the shot solves the bow arm near the keyed plan and the last update: elbow swivels
# (+-45 deg around both), and the bow lifted (up to 16 cm) or turned about its own axis outside the draw
# (+-20 deg) only if it would touch the horse; costs per cm of change from the last update, and per cm the
# elbow moves further than the wrist (ELBOW_KEEP: no elbow pops)
LOCAL_SW = [d * 7.5 for d in range(-6, 7)]
ELBOW_KEEP = 1.0
# the draw arm is solved over the whole timeline at once: every elbow swivel, the fist's turn on what it
# holds within +-90 deg of the keyed one; elbow moves past the wrist's cost ELBOW_KEEP_R per cm, and wrists
# past WRIST_SOFT deg cost 6x
SW_GRID = [d * 15.0 for d in range(-12, 12)]
ROLL_GRID = [d * 15.0 for d in range(-6, 7)]
ELBOW_KEEP_R, WRIST_SOFT = 2.0, 13.0
LIFTS = (0.0, 0.04, 0.08, 0.12, 0.16)
YAWS_B = (-20.0, -10.0, 0.0, 10.0, 20.0)
KEEP_LOCAL = {"roll": 0.12, "lift": 0.15, "yaw": 0.04}   # (lift and turn: less than their weak pull home, so
                                                          # they ease back)
ROLLS = list(range(0, 360, 30))
SWIVELS = bm.SWIVELS
UP = Vector((0.0, 0.0, 1.0))

# shot keys: chest twist (+ left; the draw turns the chest right so the left shoulder leads), lean, the
# head's yaw and pitch in the horse's frame (deg), and the hands' modes
SHOT_KEYS = {
    1: dict(twist=0, lean=6, look=(0, 4), left=("hold",), right=("thigh",)),
    4: dict(twist=-15, lean=10, look=(-30, 28), left=("hold",), right=("quiver",)),
    6: dict(twist=-12, lean=8, look=(-15, 18), left=("hold",), right=("arrow_up",)),
    9: dict(twist=-25, lean=8, look=(0, 20), left=("draw", 0.0), right=("string", 0.0)),
    12: dict(twist=-40, lean=7, look=(0, 6), left=("draw", 0.35), right=("string", 0.2)),
    16: dict(twist=-52, lean=8, look=(0, 2), left=("draw", 0.8), right=("string", 0.65)),
    20: dict(twist=-55, lean=9, look=(0, 0), left=("draw", 1.0), right=("string", 1.0)),
    21: dict(twist=-55, lean=9, look=(0, 0), left=("draw", 1.0), right=("string", 1.0)),
    22: dict(twist=-55, lean=9, look=(0, 0), left=("draw", 1.0), right=("release",)),
    24: dict(twist=-52, lean=8, look=(0, 1), left=("draw", 0.9), right=("release",)),
    28: dict(twist=-25, lean=7, look=(0, 3), left=("draw", 0.0), right=("quiver",)),   # ready for the next arrow
    32: dict(twist=0, lean=6, look=(0, 4), left=("hold",), right=("thigh",)),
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
        self.bow_pts = [v.co.copy() for v in self.kit["bow"].data.vertices]
        self.bow_tris = [(p.vertices[0], p.vertices[i], p.vertices[i + 1]) for p in self.kit["bow"].data.polygons
                         for i in range(1, len(p.vertices) - 1)]
        self.sock_l, self.sock_r = sc.grip["l"]["socket"], sc.grip["r"]["socket"]
        self.digits_r = {n: q.to_matrix().to_4x4() for n, q in sc.grip["r"]["digits"].items()}

    def bow_contact(self, bow, tree, clear=CLEAR):
        """How much the bow at matrix `bow` touches the surface in `tree`: its triangles crossing it (x10)
        plus its points nearer to it than `clear` m."""
        pts = [bow @ v for v in self.bow_pts]
        n = 10 * len(BVHTree.FromPolygons(pts, self.bow_tris, all_triangles=True).overlap(tree))
        if clear > 0.0:
            n += sum(1 for p in pts if tree.find_nearest(p, clear)[0] is not None)
        return n

    def bow_clearance(self, bow, tree):
        """The bow's nearest approach to the surface in `tree` (m; 0 when it crosses it)."""
        pts = [bow @ v for v in self.bow_pts]
        if BVHTree.FromPolygons(pts, self.bow_tris, all_triangles=True).overlap(tree):
            return 0.0
        return min(tree.find_nearest(p)[3] for p in pts)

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

    def hold_bow(self, S, absorb, tilt, yaw, up=0.0, fwd=0.0):
        """The shot's low hold: the bow near the riding hold's grip point beside the horse's left shoulder
        (raised `up` m, moved `fwd` m along the saddle's Y), tilted `tilt` deg (upper limb in toward the
        rider) and turned `yaw` deg about the saddle's up axis, so the shot's one grip also suits the hold."""
        rs = S.to_3x3()
        t = math.radians(tilt)
        turn = Quaternion(rs.col[2].normalized(), math.radians(yaw))
        z_b = turn @ (rs @ Vector((-math.sin(t), 0.0, math.cos(t))))
        y_b = turn @ (rs @ Vector((0.0, -1.0, 0.0)))
        y_b = (y_b - z_b * y_b.dot(z_b)).normalized()
        grip = S @ (br.LEFT_HAND + Vector((0.0, fwd, up)))
        bow = Matrix.Translation(grip) @ Matrix((y_b.cross(z_b), y_b, z_b)).transposed().to_4x4()
        if absorb:                                   # the bow hand rides the chest's bounce (80 %)
            pivot = S @ self.rider.pelvis
            bounce = Quaternion(rs.col[0].normalized(), 0.8 * absorb).to_matrix().to_4x4()
            bow = Matrix.Translation(pivot) @ bounce @ Matrix.Translation(-pivot) @ bow
        return bow

    def left_frame(self, pose, S, spec, prm, absorb):
        """The bow's frame for a key's left-hand mode."""
        mode = spec[0]
        if mode == "ride":
            return self.rider.riding_bow(S, absorb)
        if mode == "hold":
            return self.hold_bow(S, absorb, prm["hold_tilt"], prm["hold_yaw"], prm["hold_up"], prm["hold_fwd"])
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
    def phase_body(self, p, S, absorb=0.0):
        """The seat, legs, chest and head at shot phase p (the keys eased), arms still on the rest pose."""
        k0, k1, w = bracket(SHOT_KEYS, p)
        s0, s1 = SHOT_KEYS[k0], SHOT_KEYS[k1]
        return self.rider.body(S, lean=s0["lean"] + (s1["lean"] - s0["lean"]) * w,
                               twist=s0["twist"] + (s1["twist"] - s0["twist"]) * w,
                               look=(s0["look"][0] + (s1["look"][0] - s0["look"][0]) * w,
                                     s0["look"][1] + (s1["look"][1] - s0["look"][1]) * w), absorb=absorb)

    def right_transition(self, k0, k1, q0, q1, S, bodies):
        """The draw hand's worst wrist on the phases between keys k0 and k1, as the per-update solve meets
        it: the eased target, the elbow swivel eased between the keys' swivels (+-45 deg). The keys' own
        searches weigh the way between them, so the eased fist does not twist the wrist on the way."""
        s0, s1 = SHOT_KEYS[k0], SHOT_KEYS[k1]
        rs = S.to_3x3()
        worst = 0.0
        for p in range(k0 + 1, k1):
            w = bracket(SHOT_KEYS, p)[2]
            pose = bodies[p]
            bow = blend(self.left_frame(pose, S, s0["left"], q0, 0.0), self.left_frame(pose, S, s1["left"], q1, 0.0), w)
            _f, draw_len = self.full_bow(pose, S, lerp_angle(q0["cant"], q1["cant"], w), lerp_angle(q0["lean"], q1["lean"], w))
            hand = blend(self.right_frame(pose, S, s0["right"], q0, bow, draw_len),
                         self.right_frame(pose, S, s1["right"], q1, bow, draw_len), w)
            plan = lerp_angle(q0["swivel_r"], q1["swivel_r"], w)
            worst = max(worst, min(r["wrist_deg"] + 60.0 * (r["short_mm"] > 1.0) for d in LOCAL_SW[::2]
                                   for r in [self.rider._arm(pose.clone(), "r", hand, rs, plan + d)]))
        return worst

    def shot_pose_local(self, p, S, absorb, prm_keys, prev, horse_tree):
        """One game update of the shot: the keyed, eased targets, then both arms solved near the previous
        update's solution (LOCAL_*): the bow may lift or turn about its own axis (outside the draw), only
        when it would touch the horse, the draw fist may turn about what it holds; each change costs
        (KEEP_LOCAL), and a weak pull keeps the solution near the keys. Returns the pose, the report, the
        draw length, the bow's turn in the fist and this update's solution (the next update's `prev`)."""
        k0, k1, w = bracket(SHOT_KEYS, p)
        s0, s1 = SHOT_KEYS[k0], SHOT_KEYS[k1]
        q0, q1 = prm_keys[k0], prm_keys[k1]
        pose, rep = self.phase_body(p, S, absorb)
        prm = {k: lerp_angle(q0[k], q1[k], w) for k in q0}
        base = blend(self.left_frame(pose, S, s0["left"], q0, absorb), self.left_frame(pose, S, s1["left"], q1, absorb), w)
        _full, draw_len = self.full_bow(pose, S, prm["cant"], prm["lean"])
        rs = S.to_3x3()
        if prev is None:
            prev = {"swivel_l": prm["swivel_l"], "lift": 0.0, "yaw": 0.0, "swivel_r": prm["swivel_r"], "roll": 0.0}

        def arm(side, hand, sw):
            """The arm solved at swivel sw: its report, the elbow and the wrist from the shoulder, and the
            cost of the elbow moving further than the wrist since the last update (per cm)."""
            pc = pose.clone()
            r = self.rider._arm(pc, side, hand, rs, sw)
            sh = pc.head(f"upperarm_{side}")
            e, h = pc.head(f"lowerarm_{side}") - sh, pc.head(f"hand_{side}") - sh
            jerk = 0.0
            if f"elbow_{side}" in prev:
                jerk = ELBOW_KEEP * 100.0 * max((e - prev[f"elbow_{side}"]).length - (h - prev[f"hand_{side}"]).length, 0.0)
            return r, e, h, jerk

        def swivels(side):
            return sorted({round(c + d, 3) for c in (prm[f"swivel_{side}"], prev[f"swivel_{side}"]) for d in LOCAL_SW})

        inv = self.rider.bow_in_hand(prm["roll_b"]).inverted()
        free = self.bow_contact(base, horse_tree) == 0 and prev["lift"] == 0.0 and prev["yaw"] == 0.0
        best = None
        for lift in ((0.0,) if free else LIFTS):
            for yaw in ((0.0,) if free or p in ARROW_ON_STRING else YAWS_B):
                bow = Matrix.Translation(UP * lift) @ base @ Matrix.Rotation(math.radians(yaw), 4, "Z")
                hits = self.bow_contact(bow, horse_tree)
                for sw in swivels("l"):
                    r, e, h, jerk = arm("l", bow @ inv, sw)
                    cost = (r["wrist_deg"] + 60.0 * (r["short_mm"] > 1.0) + 25.0 * hits + jerk + 0.03 * adiff(sw, prm["swivel_l"])
                            + KEEP_LOCAL["lift"] * 100.0 * abs(lift - prev["lift"]) + 0.2 * 100.0 * lift
                            + KEEP_LOCAL["yaw"] * abs(yaw - prev["yaw"]) + 0.05 * abs(yaw))
                    if best is None or cost < best[0]:
                        best = (cost, lift, yaw, sw, bow, hits, e, h)
        _c, lift, yaw, sw_l, bow, hits, e_l, h_l = best
        rep["arm_l"] = self.rider._arm(pose, "l", bow @ inv, rs, sw_l)
        rep["bow_hits"] = hits
        # the draw arm's target; solve_right() solves it over the whole timeline
        target = blend(self.right_frame(pose, S, s0["right"], q0, bow, draw_len),
                       self.right_frame(pose, S, s1["right"], q1, bow, draw_len), w)
        right = {"sock": target @ self.sock_r, "plan": prm["swivel_r"],
                 "at_rest": s0["right"][0] == s1["right"][0] == "thigh"}     # phases 1 and 32: the riding pose's fist
        return pose, rep, draw_len, prm["roll_b"], {"swivel_l": sw_l, "lift": lift, "yaw": yaw, "elbow_l": e_l,
                                                    "hand_l": h_l, "right": right}

    def solve_right(self, frames):
        """The draw arm over the whole timeline at once (dynamic programming): at each update the fist's
        turn about what it holds (ROLL_GRID around the keyed turn) and the elbow swivel (SW_GRID around the
        eased keys); the path with the least total of wrist bends, drift from the keys, fist turns between
        updates and elbow moves beyond the wrist's (ELBOW_KEEP_R per cm). Phases 1 and 32 keep the ride's
        fist on the thigh. Sets each frame's right arm and its report."""
        nodes = []
        for f in frames:
            info, rs = f["sel"]["right"], f["S"].to_3x3()
            states = [(0.0, info["plan"])] if info["at_rest"] else [(roll, info["plan"] + d) for roll in ROLL_GRID for d in SW_GRID]
            node = []
            for roll, sw in states:
                hand = info["sock"] @ Matrix.Rotation(math.radians(roll), 4, "Z") @ self.sock_r.inverted()
                pc = f["pose"].clone()
                r = self.rider._arm(pc, "r", hand, rs, sw)
                sh = pc.head("upperarm_r")
                bend = r["wrist_deg"] + 5.0 * max(r["wrist_deg"] - WRIST_SOFT, 0.0)    # (steep past WRIST_SOFT)
                node.append((roll, sw, hand, bend + 60.0 * (r["short_mm"] > 1.0) + 0.03 * abs(sw - info["plan"])
                             + 0.05 * abs(roll), pc.head("lowerarm_r") - sh, pc.head("hand_r") - sh))
            nodes.append(node)
        acc, back = np.array([s[3] for s in nodes[0]]), []
        for a, b in zip(nodes, nodes[1:]):
            ea, ha = np.array([tuple(s[4]) for s in a]), np.array([tuple(s[5]) for s in a])
            eb, hb = np.array([tuple(s[4]) for s in b]), np.array([tuple(s[5]) for s in b])
            past = np.linalg.norm(eb[None] - ea[:, None], axis=2) - np.linalg.norm(hb[None] - ha[:, None], axis=2)
            ra, rb = np.array([s[0] for s in a]), np.array([s[0] for s in b])
            total = (acc[:, None] + ELBOW_KEEP_R * 100.0 * np.maximum(past, 0.0)
                     + KEEP_LOCAL["roll"] * np.abs((rb[None] - ra[:, None] + 180.0) % 360.0 - 180.0))
            back.append(np.argmin(total, axis=0))
            acc = total.min(axis=0) + np.array([s[3] for s in b])
        path = [int(np.argmin(acc))]
        for bk in reversed(back):
            path.append(int(bk[path[-1]]))
        for f, node, j in zip(frames, nodes, reversed(path)):
            roll, sw, hand, _c, e, h = node[j]
            f["rep"]["arm_r"] = self.rider._arm(f["pose"], "r", hand, f["S"].to_3x3(), sw)
            f["sel"].update(roll=roll, swivel_r=sw, elbow_r=e, hand_r=h)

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
    def horse_cases(self):
        """Every update of the standing loop and of the gallop: the saddle, the chest's bounce and the horse's
        surface (its neck rises and falls against the saddle). The shot's rider layer must clear them all."""
        cases = []
        for action, frames in (("Horse_Idle_Phases", range(1, 33)), ("Horse_Gallop", range(32))):
            saddles = [br.saddle_frame(self.sc.horse_pose(action, k), self.s0, self.torso_rest) for k in frames]
            bounce = br.absorb_pitch(saddles) if action == "Horse_Gallop" else [0.0] * len(saddles)
            for k, Sc, ab in zip(frames, saddles, bounce):
                self.sc.horse_pose(action, k)
                cases.append((Sc, ab, bm.tree_of([self.sc.horse_mesh])))
        self.sc.horse_pose("Horse_Idle_Phases", 1)
        return cases

    def search_shot(self, S):
        """One grip on the bow for the whole shot, so the bow never turns over in the fist, and a rider layer
        whose bow clears the horse in every update of its standing loop and of the gallop. For each turn of
        the bow in the fist: the nock's and the full draw's cants and one lean of the bow (the pull, its
        blends and the recovery clear of the horse: PULL_KEYS), then the low hold (clear of the horse and the
        rider's legs, and so is the way from it to the nock and back: TRANSITIONS); the grip whose worst bow
        wrist is lowest wins. Then every key in time order: the elbows' swivels and the draw fist's turn, for
        the straightest wrists and the least change from the previous key (the per-update solve starts from
        these)."""
        rs = S.to_3x3()
        bodies = {k: self.rider.body(S, lean=s["lean"], twist=s["twist"], look=s["look"])[0] for k, s in SHOT_KEYS.items()}
        bm.apply_rider(self.sc, bodies[1])
        leg_tree = bm.tree_of([o for o in self.sc.body if o.name in ("Male_Peasant_Legs", "Male_Peasant_Feet", "Male_Peasant_Body")])

        def arm(k, bow, roll_b, prev=None):
            inv = self.rider.bow_in_hand(roll_b).inverted()
            out = None
            for sw in SWIVELS:
                r = self.rider._arm(bodies[k].clone(), "l", bow @ inv, rs, sw)
                cost = r["wrist_deg"] + 60.0 * (r["short_mm"] > 1.0) + (KEEP[0] * adiff(sw, prev) if prev is not None else 0.0)
                if out is None or cost < out[0]:
                    out = (cost, sw, r["wrist_deg"], r["short_mm"] > 1.0)
            return out

        def hits(bow, tree, clear=CLEAR):
            return self.bow_contact(bow, tree, clear)

        cases = self.horse_cases()
        case_bodies = [{k: self.rider.body(Sc, lean=SHOT_KEYS[k]["lean"], twist=SHOT_KEYS[k]["twist"],
                                           look=SHOT_KEYS[k]["look"], absorb=ab)[0] for k, _e in PULL_KEYS}
                       for Sc, ab, _t in cases]

        # the low holds that touch neither the horse in any case nor the rider's legs (their contact does not
        # depend on the grip), else the ones that touch least
        def hold_hits(h, stop):
            n = hits(self.hold_bow(S, 0.0, *h), leg_tree, 0.0)
            for Sc, ab, tc in cases:
                if n and stop:
                    break
                n += hits(self.hold_bow(Sc, ab, *h), tc)
            return n

        all_holds = [(t, y, up, fw) for t in HOLD_TILTS for y in HOLD_YAWS for up in HOLD_UP for fw in HOLD_FWD]
        holds = [h for h in all_holds if hold_hits(h, True) == 0]
        if not holds:
            counts = {h: hold_hits(h, False) for h in all_holds}
            holds = [h for h in all_holds if counts[h] == min(counts.values())]
            print("## no hold clears every case; least bow points inside:", min(counts.values()))
        pull_cache, trans_cache = {}, {}

        def pull_hits(c, nc, ln):
            if (c, nc, ln) not in pull_cache:
                pull_cache[(c, nc, ln)] = sum(
                    hits(blend(self.nock_bow(b[k], Sc, nc, ln), self.full_bow(b[k], Sc, c, ln)[0], e), tc)
                    for (Sc, _ab, tc), b in zip(cases, case_bodies) for k, e in PULL_KEYS)
            return pull_cache[(c, nc, ln)]

        def trans_hits(h, nc, ln):
            if (h, nc, ln) not in trans_cache:
                trans_cache[(h, nc, ln)] = sum(
                    hits(blend(self.hold_bow(Sc, ab, *h), self.nock_bow(b[k], Sc, nc, ln), w), tc)
                    for (Sc, ab, tc), b in zip(cases, case_bodies) for k, ws in TRANSITIONS for w in ws)
            return trans_cache[(h, nc, ln)]

        draws = []
        for rb in GRIP_ROLLS:
            nocks = {(nc, ln): arm(9, self.nock_bow(bodies[9], S, nc, ln), rb)[0] for nc in NOCK_CANTS for ln in LEANS}
            fulls = {(c, ln): arm(20, self.full_bow(bodies[20], S, c, ln)[0], rb)[0] for c in FULL_CANTS for ln in LEANS}
            combos = sorted((max(nocks[(nc, ln)], fulls[(c, ln)]), nc, c, ln)
                            for nc in NOCK_CANTS for c in FULL_CANTS for ln in LEANS)
            # the straightest bow wrist whose draw clears the horse, else the least inside (40 per point)
            draw = next(((cost, nc, c, ln) for cost, nc, c, ln in combos if cost < 30.0 and pull_hits(c, nc, ln) == 0), None)
            if draw is None:
                draw = min((cost + 40.0 * pull_hits(c, nc, ln), nc, c, ln) for cost, nc, c, ln in combos[:4])
            draws.append((draw, rb))
        grips = []
        for draw, rb in sorted(draws)[:6]:              # the low hold for the six grips that draw best
            hold = (999.0, all_holds[0])
            for cost, h in sorted((max(arm(k, self.hold_bow(S, 0.0, *h), rb)[0] for k in (1, 4, 6)), h) for h in holds)[:12]:
                total = cost + 40.0 * trans_hits(h, draw[1], draw[3])
                if total < hold[0]:
                    hold = (total, h)
                if trans_hits(h, draw[1], draw[3]) == 0:
                    break
            grips.append((max(hold[0], draw[0]), rb, hold, draw))
            print("## bow grip", rb, "hold", round(hold[0], 1), hold[1], "draw", [round(v, 1) for v in draw])
        worst, roll_b, (_hc, h), (_dc, nock_cant, cant, lean) = min(grips, key=lambda g: g[0])
        self.grip_summary = {"roll_deg": roll_b, "worst_cost": round(worst, 1), "hold_tilt_deg": h[0],
                             "hold_yaw_deg": h[1], "hold_up_m": h[2], "hold_fwd_m": h[3], "clear_holds": len(holds),
                             "nock_cant_deg": nock_cant, "full_cant_deg": cant, "lean_deg": lean,
                             "horse_updates_checked": len(cases), "draw_bow_points_in_horse": pull_hits(cant, nock_cant, lean),
                             "hold_to_nock_bow_points_in_horse": trans_hits(h, nock_cant, lean)}
        print("## grip", self.grip_summary)
        prm, prev_l = {}, None
        keys = sorted(SHOT_KEYS)
        pbodies = {p: self.phase_body(p, S)[0] for p in range(1, 33)}
        for k in keys:                                # the bow arm, in time order
            spec, pose = SHOT_KEYS[k], bodies[k]
            best = {"cant": cant, "nock_cant": nock_cant, "lean": lean, "hold_tilt": h[0], "hold_yaw": h[1],
                    "hold_up": h[2], "hold_fwd": h[3], "swivel_l": 0.0, "roll_r": 0.0,
                    "swivel_r": self.rider.swivel_r, "flip": 0.0, "roll_b": float(roll_b)}
            c = arm(k, self.left_frame(pose, S, spec["left"], best, 0.0), roll_b, prev_l)
            best["swivel_l"] = c[1]
            best["_left"] = {"wrist_deg": round(c[2], 2), "out_of_reach": c[3]}
            prev_l = best["swivel_l"]
            prm[k] = best

        def right_choice(k, chosen):
            """The draw fist's turn and elbow swivel at key k: the straightest wrist there plus the worst on
            the way from the key before and to the key after (once chosen), and the least change from them."""
            spec, pose, i = SHOT_KEYS[k], bodies[k], keys.index(k)
            near = [kn for kn in (keys[i - 1], keys[i + 1] if i + 1 < len(keys) else None) if kn in chosen]
            bow = self.left_frame(pose, S, spec["left"], prm[k], 0.0)
            _f, draw_len = self.full_bow(pose, S, cant, lean)
            out = None
            for flip in ((0.0, 1.0) if spec["right"][0] in ("quiver", "arrow_up") else (0.0,)):
                for roll in ROLLS:
                    q = dict(prm[k], roll_r=roll, flip=flip)
                    hand = self.right_frame(pose, S, spec["right"], q, bow, draw_len)
                    for sw in SWIVELS:
                        r = self.rider._arm(pose.clone(), "r", hand, rs, sw)
                        cost = r["wrist_deg"] + 60.0 * (r["short_mm"] > 1.0) + sum(
                            KEEP[0] * adiff(sw, prm[kn]["swivel_r"]) + KEEP[1] * adiff(roll, prm[kn]["roll_r"]) for kn in near)
                        if out is not None and cost >= out[0]:
                            continue                  # (the way there only adds)
                        qs = dict(q, swivel_r=sw)
                        way = max([self.right_transition(kn, k, prm[kn], qs, S, pbodies) if kn < k else
                                   self.right_transition(k, kn, qs, prm[kn], S, pbodies) for kn in near] + [0.0])
                        if out is None or cost + way < out[0]:
                            out = (cost + way, roll, sw, flip, r["wrist_deg"], r["short_mm"] > 1.0, way)
            return out

        # the draw arm, in time order (the thigh keys at both ends are the riding pose's fist)
        chosen = {k for k in keys if SHOT_KEYS[k]["right"][0] == "thigh"}
        for sweep in (keys,):
            for k in sweep:
                if SHOT_KEYS[k]["right"][0] == "thigh":
                    continue
                out = right_choice(k, chosen)
                prm[k].update(roll_r=out[1], swivel_r=out[2], flip=out[3])
                prm[k]["_right"] = {"wrist_deg": round(out[4], 2), "out_of_reach": out[5], "on_the_way_deg": round(out[6], 1)}
                chosen.add(k)
        for k in keys:
            print("## key", k, "left", prm[k]["_left"], "right", prm[k].get("_right"), "roll_r", prm[k]["roll_r"],
                  "swivel_r", prm[k]["swivel_r"])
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
    render = "norender" not in argv                  # norender: the checks only (a quick try)
    argv = [a for a in argv if a not in ("norender", "debug")]
    act = Actions()
    sc, kit = act.sc, act.kit
    bow, spear, strap, reins, arrow, string = kit["bow"], kit["spear"], kit["strap"], kit["reins"], act.arrow, act.string
    report = {"calibration_from": "data/mounted.json", "states": {}}
    old = br.DATA / "actions.json"
    if old.exists():                                 # rebuilding some states keeps the others' records
        report = json.loads(old.read_text(encoding="utf-8"))
    # the reference saddle for the searches: the standing horse
    hp_ref = sc.horse_pose("Horse_Idle_Phases", 1)
    s_ref = br.saddle_frame(hp_ref, act.s0, act.torso_rest)
    shot_prm = act.search_shot(s_ref) if any(s.startswith("shot") for s in argv) else None
    rein = act.search_reins(s_ref) if "melee" in argv else None
    melee_prm = act.search_melee(s_ref) if "melee" in argv else None
    gallop_saddles = [br.saddle_frame(sc.horse_pose("Horse_Gallop", k), act.s0, act.torso_rest) for k in range(32)]
    gallop_absorb = br.absorb_pitch(gallop_saddles)

    horse_trees = {}                                 # the horse's surface per (action, frame), built once

    def horse_tree(action, hf):                      # (the horse must be posed there)
        if (action, hf) not in horse_trees:
            horse_trees[(action, hf)] = bm.tree_of([sc.horse_mesh])
        return horse_trees[(action, hf)]

    for state in argv:
        if state == "melee":
            table, delay = MELEE_TABLE, MELEE_DELAY
        else:
            table, delay = SHOT_TABLE, SHOT_DELAY
        total = len(table) * delay
        frames, prev_sel = [], None
        for u in range(2 * total):                   # two passes: the physics and the arms settle on the first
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
                draw_len, roll_b, sel = None, act.rider.roll, None
            else:
                pose, rep, draw_len, roll_b, sel = act.shot_pose_local(p, S, absorb, clean_all(shot_prm), prev_sel,
                                                                        horse_tree(action, hf))
                prev_sel = sel
                if u >= total and (rep["bow_hits"] or sel["lift"] or sel["yaw"]):
                    print("## update", u - total, "phase", p, "bow contact", rep["bow_hits"], "lift", sel["lift"],
                          "yaw", sel["yaw"], "wrist", round(rep["arm_l"]["wrist_deg"], 1))
            frames.append({"u": u, "p": p, "action": action, "hf": hf, "hp": hp, "S": S, "pose": pose, "rep": rep,
                           "draw_len": draw_len, "roll_b": roll_b, "sel": sel})
        if state != "melee":
            act.solve_right(frames)
            if "debug" in sys.argv:
                for a, f in zip(frames[total - 1:], frames[total:]):
                    past = (f["sel"]["elbow_r"] - a["sel"]["elbow_r"]).length - (f["sel"]["hand_r"] - a["sel"]["hand_r"]).length
                    print("## right", f["u"] - total, "phase", f["p"], "roll", f["sel"]["roll"], "swivel", f["sel"]["swivel_r"],
                          "wrist", round(f["rep"]["arm_r"]["wrist_deg"], 1), "elbow past wrist cm", round(100 * past, 1))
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
            sway, slide_max, ride_up_max = [0.0], None, None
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
            # its butt kept out of the horse: it rides up the sling (every horse frame's surface is built above)
            spears, slides = br.slide_clear(spears, [horse_trees[(f["action"], f["hf"])] for f in frames])
            for f, m in zip(frames, spears):
                f["spear"] = m
                f["strap"] = br.strap_path(f["pose"], kit["anchors"], m)
            sway = sway[total:]
            slide_max = round(max(pushes[total:]), 3)
            ride_up_max = round(max(slides[total:]), 3)
        frames = frames[total:]                      # the second pass

        def show(i, frames=frames, state=state):
            f = frames[i]
            hc.play(sc.horse, bpy.data.actions[f["action"]])
            hc.frame_set(f["hf"])
            bm.apply_rider(sc, f["pose"])
            bow.matrix_world = sc.tt.matrix_world @ f["bow"]      # (the frames are the turntable's: facing 1 turns it)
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
        cross = {"bow_horse": [], "arrow_horse": [], "spear_horse": [], "spear_rider": []}
        for p in phases:
            show(first[p])
            ht = bm.tree_of([sc.horse_mesh])
            rt = bm.tree_of(sc.body)
            cross["bow_horse"].append(bm.crossings([bow], ht))
            cross["arrow_horse"].append(0 if arrow.hide_render else bm.crossings([arrow], ht))
            cross["spear_horse"].append(bm.crossings([spear], ht))
            if state == "melee":                     # the shaft inside the fist is the grip, not a crossing
                grip = (frames[first[p]]["pose"].m["hand_r"] @ act.sock_r).translation
                cross["spear_rider"].append(crossings_away([spear], sc.body, grip, 0.12))
            else:
                cross["spear_rider"].append(bm.crossings([spear], rt))
                if cross["spear_rider"][-1]:
                    print("## spear/rider at phase", p, crossing_detail(spear, sc.body))
        checks = {"arms_short_mm_max": {x: round(max(r[f"arm_{x}"]["short_mm"] for r in reps), 1) for x in "lr"},
                  "wrist_deg_max": {x: round(max(r[f"arm_{x}"]["wrist_deg"] for r in reps), 1) for x in "lr"},
                  "wrist_deg_per_phase": {x: [round(r[f"arm_{x}"]["wrist_deg"], 1) for r in reps] for x in "lr"},
                  "elbow_bend_deg": {x: [round(min(r[f"arm_{x}"]["elbow_deg"] for r in reps), 1),
                                         round(max(r[f"arm_{x}"]["elbow_deg"] for r in reps), 1)] for x in "lr"},
                  "feet_off_treads_mm_max": round(max(r[f"leg_{x}"]["ball_off_mm"] for r in reps for x in "lr"), 2),
                  "crossings_max": {k: max(v) for k, v in cross.items()},
                  "spear_sway_deg": [round(min(sway), 2), round(max(sway), 2)],
                  "spear_pushed_off_back_m_max": slide_max,
                  "spear_up_the_sling_m_max": ride_up_max,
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
            checks["wrist_deg_max_every_update"] = {x: round(max(f["rep"][f"arm_{x}"]["wrist_deg"] for f in frames), 1)
                                                    for x in "lr"}
            outside = [f for f in frames if f["p"] not in range(10, 22)]
            checks["wrist_deg_max_outside_the_draw"] = {x: round(max(f["rep"][f"arm_{x}"]["wrist_deg"] for f in outside), 1)
                                                        for x in "lr"}
            gap = [act.bow_clearance(f["bow"], horse_trees[(f["action"], f["hf"])]) for f in frames]
            checks["bow_clearance_from_horse_cm_min"] = round(100.0 * min(gap), 1)
            checks["bow_clearance_from_horse_cm_per_phase"] = [round(100.0 * min(g for g, f in zip(gap, frames) if f["p"] == p), 1)
                                                               for p in phases]
            # the elbow's worst move beyond the wrist's in one update, both from the shoulder (a pop if large)
            checks["elbow_past_wrist_cm_max"] = {x: round(100.0 * max(
                (b["sel"][f"elbow_{x}"] - a["sel"][f"elbow_{x}"]).length - (b["sel"][f"hand_{x}"] - a["sel"][f"hand_{x}"]).length
                for a, b in zip(frames, frames[1:] + frames[:1])), 1) for x in "lr"}
            checks["bow_lift_m_max"] = round(max(f["sel"]["lift"] for f in frames), 3)
            checks["bow_turn_about_its_axis_deg_max"] = round(max(abs(f["sel"]["yaw"]) for f in frames), 1)
            checks["one_grip"] = act.grip_summary
        report["states"][state] = {"checks": checks,
                                   "keys": {str(k): v for k, v in (melee_prm if state == "melee" else shot_prm).items()}}
        print("## checks", state, {k: v for k, v in checks.items() if k != "wrist_deg_per_phase"})
        print("## wrists per phase", state, checks["wrist_deg_per_phase"])
        if not render:
            continue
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
    if render:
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


def crossing_detail(obj, body):
    """Where `obj` crosses the `body` meshes (for the log): per body object, the triangle pairs and the span
    along obj's own Z (m) of its crossing triangles."""
    from mathutils.bvhtree import BVHTree
    co, tr = hc.ac.world_mesh(obj)
    tree = BVHTree.FromPolygons(co.tolist(), tr.tolist(), all_triangles=True)
    inv = obj.matrix_world.inverted()
    out = {}
    for o in body:
        c2, t2 = hc.ac.world_mesh(o)
        pairs = tree.overlap(BVHTree.FromPolygons(c2.tolist(), t2.tolist(), all_triangles=True))
        if pairs:
            z = [(inv @ Vector(co[tr[i]].mean(axis=0).tolist())).z for i, _j in pairs]
            out[o.name] = (len(pairs), round(min(z), 2), round(max(z), 2))
    return out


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
                f"One grip on the bow throughout (turned {c['one_grip']['roll_deg']:.0f} deg in the fist; it never turns over in the fist): "
                f"the low hold (1-6, 29-32) tilted {c['one_grip']['hold_tilt_deg']:.0f} deg, turned {c['one_grip']['hold_yaw_deg']:.0f} deg, "
                f"{c['one_grip']['hold_up_m'] * 100:.0f} cm up and {c['one_grip']['hold_fwd_m'] * 100:.0f} cm back; laid over "
                f"{c['one_grip']['nock_cant_deg']:.0f} deg to nock, canted {c['one_grip']['full_cant_deg']:.0f} deg at full draw "
                f"({c['draw_length_m']} m to the jaw); the draw hand closes on the string like on a thin shaft (grip-wrap's B3 power grip).",
                f"The rider layer is chosen to clear the horse in all {c['one_grip']['horse_updates_checked']} updates of its standing loop "
                f"and the gallop: here the bow never crosses the horse and comes no nearer than {c['bow_clearance_from_horse_cm_min']} cm "
                + ("(no update had to lift or turn it)." if not (c['bow_lift_m_max'] or c['bow_turn_about_its_axis_deg_max']) else
                   f"(lifted up to {c['bow_lift_m_max'] * 100:.0f} cm or turned {c['bow_turn_about_its_axis_deg_max']:.0f} deg to clear it)."),
                f"Each update solves the bow arm near the last one, and the draw arm over the whole timeline at once, for straight "
                f"wrists and no elbow pops (in one update the elbow moves at most {c['elbow_past_wrist_cm_max']['r']} cm more than the "
                f"wrist). Wrists from straight outside the draw (not 10-21): bow hand {c['wrist_deg_max_outside_the_draw']['l']} deg, draw "
                f"hand {c['wrist_deg_max_outside_the_draw']['r']} deg; any update: {c['wrist_deg_max_every_update']['l']} / "
                f"{c['wrist_deg_max_every_update']['r']} deg. Arms short: {c['arms_short_mm_max']['l']} / {c['arms_short_mm_max']['r']} mm; "
                f"feet on the treads {c['feet_off_treads_mm_max']} mm.",
                f"Crossings: bow/horse {c['crossings_max']['bow_horse']}, arrow/horse {c['crossings_max']['arrow_horse']}, "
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
