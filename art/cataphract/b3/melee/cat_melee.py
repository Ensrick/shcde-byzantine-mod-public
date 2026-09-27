"""The Cataphract's melee on the Knight carrier (art/hoplite/CARRIER_KNIGHT.md, state 106; the same frames serve
the attack on a building, state 107), both families. Night shift 2026-09-26, cataphract-helper, item 1.

- Family A (even unit index): slots 576-719, 18 phases in 8 facings, delay 3 (4 updates per entry), table 1-18
  (72 updates, 1.8 s); hit sounds at phases 8 and 17. Two overhand mace blows from the saddle, chopped down
  on the horse's right in a near-vertical plane turned out to the right: the mace is cocked back over the right
  shoulder (1-4), the rider rises in the stirrups and turns his chest into the blow, which lands front right,
  clear of the horse's head (5-8); he sinks back, lifts the mace and cocks it again (9-13) for a second blow
  turned further out (14-17); 18 lifts the mace back to 1.
- Family B (odd unit index): slots 1296-1439, table 1-8, 8, 9-17, 17, 18 (80 updates, 2.0 s); hit sounds at
  phases 8 and 16. Two couched lance thrusts, as the native lance knight's: the lance under the right arm,
  the fist at the hip, the point to the right of the horse's head. He draws back (1-4), rises and drives the
  lance forward with the whole body (5-8, held at 8), withdraws (9-12), draws back (13) and thrusts again,
  lower (14-17: the point arrives at 16, the hit sound, and is fully out at 17, held).
The horse stands, swaying its head (the source `Idle`, frames 0-26 and back over the cycle, so 18 leads into 1).

Method: key poses (the seat's rise and shift, the chest's lean, turn and side bend, the right shoulder's lift
and reach, the gaze, the weapon's grip point and line) eased between keys; per phase the body is solved as the
ride's (art/border_rider/build_mounted.py Rider.body, copied here with the rise and bend added: feet on the
stirrup treads by two-bone IK). Both arms are then solved over the whole cycle at once (dynamic programming,
closed 18 into 1): per phase the fist's turn on what it holds and the elbow's swivel, for the straightest
wrists with the least change between phases, no elbow moving further than its wrist, (the lance's butt, the
mace) no weapon through the rider, and the weapon arm off the helmet (its flared aventail and face mask). The rein
fist stays over the pommel, riding half the chest's motion.

Scene and kit: art/cataphract/b3/cat_common.py (cavalry's), imported read only: Sol's Cataphract outfit under
sheffrator's face-mask helmet with its team plume, the horse in its caparison (the shell and the hinged skirt), the
author's ornate mace (art/cataphract/gear), the 3.3 m lance with its pennon, the reins; the stored calibration
(data/ride.json) gives the rein fist's hold. The skirt and the plume hang still in each phase (Stage.show).
Outputs stay in this folder.

Run on Sol's Cataphract outfit from the repository root (one headless Blender at below-normal priority):
  blender --background -t 2 --factory-startup --python-exit-code 1 art/outfits/outfit_cataphract.blend \\
      --python art/cataphract/b3/melee/cat_melee.py
then:  py -3 art/horse/sheet.py cat_melee art/cataphract/b3/melee
Environment: CAT_NORENDER=1 checks only; CAT_LAB=<folder> renders the sheet into that folder instead.
"""

import json
import math
import os
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.kdtree import KDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import cat_common as cc  # noqa: E402

br, bm, hc = cc.br, cc.bm, cc.hc
LAB = os.environ.get("CAT_LAB")
NORENDER = os.environ.get("CAT_NORENDER") == "1"
DEBUG = os.environ.get("CAT_DEBUG") == "1"
OUT = Path(LAB) if LAB else HERE
hc.WORK, hc.REVIEW = OUT / "_work", OUT / "review"       # renders stay in this folder (or the lab's)
DATA = HERE / "data"
STATE = "cat_melee"
X, Y, Z = Vector((1.0, 0.0, 0.0)), Vector((0.0, 1.0, 0.0)), Vector((0.0, 0.0, 1.0))

PHASES = 18
DELAY = 4                                   # updates per table entry (delay 3)
TABLES = {"A": list(range(1, 19)), "B": list(range(1, 9)) + [8] + list(range(9, 18)) + [17, 18]}
HITS = {"A": (8, 17), "B": (8, 16)}
SLOTS = {"A": "576-719", "B": "1296-1439"}
SWAY_FRAMES = 26.0                          # the horse's Idle, out and back over the cycle
HIP_SHARE, TILT_PER_M = 0.25, 60.0          # the pelvis turns with a quarter of the chest's turn; tips forward as he rises

# ---------------------------------------------------------------------------------------------- keys
# Saddle frame (x left, y back, z up; the unit faces -y), metres and degrees.
#   rise, fwd: the seat lifted off the saddle (standing in the stirrups) and moved forward;
#   lean (+ forward), twist (+ the chest turns left), side (+ bends to his right);
#   look: the head's yaw (+ left) and pitch (+ down) in the horse's frame;
#   sh: the right shoulder's lift and reach (deg, the clavicle; the cock-back's lift halved for sheffrator's helmet,
#       whose flared aventail the raised shoulder would press into);
#   arm: the right fist's grip point from the right shoulder (saddle axes), so the fist rides the body;
#   A, swing: the mace's line in its swing plane: angle from forward-level (+ up, 90 up, 180 back), the plane's
#      lean out to his right and its turn to the right;
#   B, lance: the point's pitch below level and yaw to the right.
KEYS = {
    "A": {
        1: dict(rise=0.00, fwd=0.00, lean=8, twist=0, side=0, look=(-8, 10), sh=(0, 0),
                arm=(-0.19, -0.22, -0.13), swing=(96, 6, 8)),
        3: dict(rise=0.03, fwd=0.00, lean=4, twist=-18, side=-3, look=(-10, 9), sh=(6, -4),
                arm=(-0.20, -0.02, 0.22), swing=(150, 5, 14)),
        4: dict(rise=0.05, fwd=0.01, lean=1, twist=-28, side=-4, look=(-10, 9), sh=(9, -6),
                arm=(-0.27, 0.00, 0.21), swing=(185, 0, 18)),
        5: dict(rise=0.09, fwd=0.02, lean=6, twist=-16, side=-1, look=(-10, 11), sh=(10, 0),
                arm=(-0.24, -0.10, 0.33), swing=(165, 0, 18)),
        6: dict(rise=0.10, fwd=0.04, lean=13, twist=4, side=3, look=(-12, 14), sh=(14, 6),
                arm=(-0.19, -0.20, 0.30), swing=(110, 0, 18)),
        7: dict(rise=0.10, fwd=0.05, lean=20, twist=18, side=6, look=(-14, 18), sh=(6, 10),
                arm=(-0.27, -0.17, -0.10), swing=(14, -5, 18)),
        8: dict(rise=0.09, fwd=0.05, lean=24, twist=26, side=10, look=(-16, 22), sh=(0, 12),
                arm=(-0.28, -0.30, -0.06), swing=(-55, -5, 18)),
        9: dict(rise=0.07, fwd=0.04, lean=22, twist=23, side=9, look=(-16, 22), sh=(0, 10),
                arm=(-0.28, -0.27, -0.03), swing=(-42, -5, 18)),
        11: dict(rise=0.02, fwd=0.01, lean=12, twist=8, side=2, look=(-10, 13), sh=(2, 3),
                 arm=(-0.14, -0.26, -0.10), swing=(62, 8, 12)),
        13: dict(rise=0.05, fwd=0.01, lean=1, twist=-30, side=-5, look=(-14, 9), sh=(8, -6),
                 arm=(-0.30, 0.04, 0.20), swing=(195, 0, 26)),
        14: dict(rise=0.09, fwd=0.02, lean=6, twist=-16, side=-1, look=(-14, 11), sh=(9, 0),
                 arm=(-0.28, -0.08, 0.32), swing=(168, -4, 28)),
        15: dict(rise=0.10, fwd=0.04, lean=13, twist=4, side=4, look=(-16, 14), sh=(6, 6),
                 arm=(-0.24, -0.20, 0.28), swing=(108, -6, 30)),
        16: dict(rise=0.10, fwd=0.05, lean=20, twist=19, side=8, look=(-18, 18), sh=(4, 10),
                 arm=(-0.29, -0.12, -0.06), swing=(15, -8, 30)),
        17: dict(rise=0.09, fwd=0.05, lean=23, twist=27, side=12, look=(-20, 22), sh=(0, 12),
                 arm=(-0.32, -0.30, 0.00), swing=(-42, -10, 30)),
        18: dict(rise=0.04, fwd=0.02, lean=16, twist=15, side=5, look=(-14, 16), sh=(0, 6),
                 arm=(-0.22, -0.27, -0.10), swing=(28, 2, 16)),
    },
    "B": {
        1: dict(rise=0.00, fwd=0.00, lean=8, twist=0, side=0, look=(-4, 12), sh=(0, 0),
                arm=(-0.10, -0.06, -0.45), lance=(7, 5)),
        3: dict(rise=0.01, fwd=0.00, lean=3, twist=-16, side=-2, look=(-4, 12), sh=(2, -8),
                arm=(-0.10, 0.06, -0.44), lance=(4, 5)),
        4: dict(rise=0.03, fwd=0.00, lean=1, twist=-21, side=-3, look=(-4, 12), sh=(2, -10),
                arm=(-0.10, 0.10, -0.43), lance=(3, 5)),
        5: dict(rise=0.07, fwd=0.03, lean=10, twist=-5, side=0, look=(-4, 13), sh=(0, 0),
                arm=(-0.10, -0.04, -0.44), lance=(7, 5)),
        6: dict(rise=0.10, fwd=0.05, lean=18, twist=12, side=2, look=(-4, 14), sh=(0, 8),
                arm=(-0.11, -0.17, -0.40), lance=(9, 5)),
        7: dict(rise=0.11, fwd=0.06, lean=23, twist=22, side=3, look=(-4, 15), sh=(0, 12),
                arm=(-0.11, -0.25, -0.36), lance=(10, 4)),
        8: dict(rise=0.10, fwd=0.07, lean=25, twist=26, side=3, look=(-4, 15), sh=(0, 14),
                arm=(-0.11, -0.28, -0.34), lance=(11, 4)),
        9: dict(rise=0.08, fwd=0.05, lean=21, twist=20, side=2, look=(-4, 14), sh=(0, 10),
                arm=(-0.11, -0.22, -0.38), lance=(10, 4)),
        12: dict(rise=0.02, fwd=0.01, lean=8, twist=0, side=0, look=(-4, 13), sh=(0, 0),
                 arm=(-0.10, -0.06, -0.45), lance=(8, 5)),
        13: dict(rise=0.03, fwd=0.00, lean=1, twist=-20, side=-3, look=(-4, 14), sh=(2, -10),
                 arm=(-0.10, 0.09, -0.43), lance=(9, 6)),
        14: dict(rise=0.08, fwd=0.03, lean=11, twist=-4, side=0, look=(-4, 16), sh=(0, 1),
                 arm=(-0.10, -0.05, -0.44), lance=(12, 6)),
        15: dict(rise=0.10, fwd=0.05, lean=19, twist=13, side=2, look=(-4, 18), sh=(0, 8),
                 arm=(-0.11, -0.16, -0.42), lance=(12, 5)),
        16: dict(rise=0.11, fwd=0.06, lean=23, twist=23, side=3, look=(-4, 19), sh=(0, 12),
                 arm=(-0.11, -0.23, -0.39), lance=(13, 5)),
        17: dict(rise=0.10, fwd=0.07, lean=25, twist=27, side=3, look=(-4, 19), sh=(0, 14),
                 arm=(-0.11, -0.25, -0.38), lance=(14, 5)),
        18: dict(rise=0.05, fwd=0.03, lean=15, twist=12, side=1, look=(-4, 15), sh=(0, 6),
                 arm=(-0.10, -0.16, -0.41), lance=(12, 5)),
    },
}

# the arm solve over the cycle
ROLLS = [float(r) for r in range(0, 360, 15)]
SWIVELS = [float(s) for s in range(-120, 121, 15)]             # the rein arm
WEAPON_SWIVELS = [float(s) for s in range(-165, 181, 15)]     # the weapon arm: the whole circle (overhead, the elbow rises)
REIN_ROLLS = [-45.0, -30.0, -15.0, 0.0, 15.0, 30.0, 45.0]
# the weapon's line may leave the authored one by these offsets (A: swing angle, plane lean; B: pitch, yaw; deg)
LINE_OFFSETS = {"A": [(a, b) for a in (-16.0, -8.0, 0.0, 8.0, 16.0) for b in (-8.0, 0.0, 8.0)],
                "B": [(a, b) for a in (-6.0, -3.0, 0.0, 3.0, 6.0) for b in (-4.0, 0.0, 4.0)]}
LINE_COST, KEEP_LINE = 0.40, 0.15          # per deg off the authored line; per deg of change between phases
PRUNE = 800                                # the cheapest states kept per phase for the cycle's solve
WRIST_SOFT = 8.0                           # wrists past this cost 6x
KEEP_ROLL, KEEP_SWIVEL = 0.12, 0.04       # per deg of change between phases
ELBOW_KEEP, ELBOW_QUAD = 5.0, 0.5          # per cm, and per cm squared, that the elbow outruns the wrist between phases
CLEAR, CLEAR_COST = 0.025, 400.0           # the weapon keeps this far from the rider's arm, body, head and thigh (m)
# the weapon arm keeps off sheffrator's helmet (its flared aventail and face mask): points along the arm (0 the
# shoulder, 1 the elbow, 2 the wrist) with the coat sleeve's radius there (m) at least HELMET_CLEAR from its vertices
HELMET_ARM = ((0.25, 0.075), (0.5, 0.07), (0.75, 0.065), (1.0, 0.06), (1.25, 0.055), (1.5, 0.05), (1.75, 0.047),
              (2.0, 0.045))
HELMET_CLEAR, HELMET_COST = 0.01, 1500.0
START_CANDIDATES = 10
REIN_FOLLOW = 0.5                          # the rein fist rides this share of the chest's motion from the plain seat
PLAIN = dict(rise=0.0, fwd=0.0, lean=br.LEAN, twist=0.0, side=0.0, look=(0.0, br.HEAD_DOWN), sh=(0.0, 0.0))


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


def bracket(keys, p, period=PHASES):
    """The keys around phase p (wrapping) and the eased weight between them."""
    ks = sorted(keys)
    if p in keys:
        return p, p, 0.0
    lo, hi = [k for k in ks if k < p], [k for k in ks if k > p]
    k0 = lo[-1] if lo else ks[-1] - period
    k1 = hi[0] if hi else ks[0] + period
    return k0, k1, smooth((p - k0) / (k1 - k0))


def key_at(keys, p):
    """The key values at phase p: every number (and tuple of numbers) eased between the keys around it."""
    k0, k1, w = bracket(keys, p)
    a, b = keys[(k0 - 1) % PHASES + 1], keys[(k1 - 1) % PHASES + 1]
    out = {}
    for name, va in a.items():
        vb = b[name]
        out[name] = tuple(x + (y - x) * w for x, y in zip(va, vb)) if isinstance(va, tuple) else va + (vb - va) * w
    return out


def swing_line(theta, tilt, yaw):
    """The mace's direction in its swing plane (saddle frame) and the plane's normal (the roll reference)."""
    t, ti, y = (math.radians(v) for v in (theta, tilt, yaw))
    f = Vector((-math.sin(y), -math.cos(y), 0.0))
    right = f.cross(Z)
    u = Z * math.cos(ti) + right * math.sin(ti)
    return (f * math.cos(t) + u * math.sin(t)).normalized(), f.cross(u).normalized()


def lance_line(pitch, yaw):
    p, y = math.radians(pitch), math.radians(yaw)
    return Vector((-math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), -math.sin(p))), Z.copy()


def seg_dist(p1, q1, p2, q2):
    """Shortest distance between segments p1-q1 and p2-q2."""
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a, e, f = d1.dot(d1), d2.dot(d2), d2.dot(r)
    c, b = d1.dot(r), d1.dot(d2)
    denom = a * e - b * b
    s = min(max((b * f - c * e) / denom, 0.0), 1.0) if denom > 1e-12 else 0.0
    t = (b * s + f) / e if e > 1e-12 else 0.0
    if t < 0.0:
        t, s = 0.0, min(max(-c / a, 0.0), 1.0) if a > 1e-12 else 0.0
    elif t > 1.0:
        t, s = 1.0, min(max((b - c) / a, 0.0), 1.0) if a > 1e-12 else 0.0
    return ((p1 + d1 * s) - (p2 + d2 * t)).length


# ---------------------------------------------------------------------------------------------- the body

class Melee:
    def __init__(self):
        self.st = st = cc.Stage()
        st.load_calibration()
        self.sc, self.rider = st.sc, st.rider
        self.digits = st.digits

    def horse(self, p):
        """The horse's Idle frame at phase p: out and back over the cycle (eased), 18 into 1 an ordinary step."""
        frame = SWAY_FRAMES * (0.5 - 0.5 * math.cos(2.0 * math.pi * (p - 1) / PHASES))
        hp = self.sc.horse_pose("Idle", frame)
        return frame, hp, br.saddle_frame(hp, self.st.s0, self.st.torso_rest)

    def body(self, S, k):
        """The ride's body (build_mounted.Rider.body) with the melee's extras: the seat lifted and moved forward
        (standing in the stirrups; the pelvis tips forward and turns a quarter of the chest's turn), the chest's
        side bend and the right shoulder's lift and reach. Arms still on the rest pose. Returns (Pose, report)."""
        rider, sc = self.rider, self.sc
        pose = br.Pose(sc.rig).fk(self.digits)
        rs = S.to_3x3()
        up, left = rs.col[2].normalized(), rs.col[0].normalized()
        hip = Quaternion(up, math.radians(HIP_SHARE * k["twist"])) @ Quaternion(left, math.radians(TILT_PER_M * k["rise"]))
        seat = rider.pelvis + Vector((0.0, -k["fwd"], k["rise"]))
        pose.set("pelvis", Matrix.Translation(S @ seat) @ (hip.to_matrix() @ rs @ rider.rest_rot["pelvis"]).to_4x4())
        q_s = rs.to_quaternion()
        turn = (Quaternion(Z, math.radians(k["twist"])) @ Quaternion(Y, -math.radians(k["side"]))
                @ Quaternion(X, math.radians(k["lean"])))
        want = (Quaternion().slerp(q_s, 1.0 - br.STEADY) @ turn).to_matrix() @ rider.rest_rot["spine_03"]
        delta = (want @ pose.m["spine_03"].to_3x3().inverted()).to_quaternion()
        for b, w in (("spine_01", 0.30), ("spine_02", 0.35), ("spine_03", 0.35)):
            pose.rotate(b, Quaternion().slerp(delta, w))
        chest = pose.m["spine_03"].to_3x3() @ rider.rest_rot["spine_03"].inverted()
        fwd_c, up_c = chest @ Vector((0.0, -1.0, 0.0)), chest @ Z
        lift, reach = k["sh"]
        pose.rotate("clavicle_r", Quaternion(-fwd_c, math.radians(lift)) @ Quaternion(up_c, math.radians(reach)))
        yaw, pitch = k["look"]
        want = (Quaternion(Z, math.radians(yaw)) @ Quaternion(X, math.radians(pitch))).to_matrix() @ rider.rest_rot["Head"]
        delta = (want @ pose.m["Head"].to_3x3().inverted()).to_quaternion()
        for b in ("neck_01", "Head"):
            pose.rotate(b, Quaternion().slerp(delta, 0.5))
        rep = {}
        for side, s in (("l", 1.0), ("r", -1.0)):
            toe, fp = math.radians(br.TOE_OUT), math.radians(br.FOOT_PITCH)
            f = rs @ Vector((s * math.sin(toe) * math.cos(fp), -math.cos(toe) * math.cos(fp), -math.sin(fp)))
            ball = S @ Vector((s * rider.stirrup.x, rider.stirrup.y, rider.stirrup.z))
            ankle = ball - f * pose.length[f"foot_{side}"]
            pole = rs @ Vector((s * br.KNEE_POLE.x, br.KNEE_POLE.y, br.KNEE_POLE.z))
            short, knee = br.hinge_limb(pose, f"thigh_{side}", f"calf_{side}", ankle, pole, sc.signs[f"thigh_{side}"])
            rest_y = rider.rest_rot[f"foot_{side}"].col[1].normalized()
            r_foot = rest_y.rotation_difference(f).to_matrix() @ rider.rest_rot[f"foot_{side}"]
            pose.set(f"foot_{side}", Matrix.Translation(pose.head(f"foot_{side}")) @ r_foot.to_4x4())
            rep[f"leg_{side}"] = {"short_mm": short * 1000, "knee_deg": knee,
                                  "ball_off_mm": (pose.head(f"ball_{side}") - ball).length * 1000}
        return pose, rep

    # ------------------------------------------------------------------------------------------ targets
    def line(self, fam, k, off=(0.0, 0.0)):
        if fam == "A":
            theta, tilt, yaw = k["swing"]
            return swing_line(theta + off[0], tilt + off[1], yaw)
        pitch, yaw = k["lance"]
        return lance_line(pitch + off[0], yaw + off[1])

    def fist_point(self, f):
        """The key's grip point in the saddle frame: A's is set in the saddle frame, B's from the right shoulder
        (the couched lance rides with the body)."""
        k = f["k"]
        if "fist" in k:
            return Vector(k["fist"])
        return f["S"].inverted() @ f["pose"].head("upperarm_r") + Vector(k["arm"])

    def weapon(self, f, roll, off=(0.0, 0.0)):
        """The weapon's matrix (butt at the origin, +Z along it): the grip at the key's fist point, along its line
        (moved by `off`), the fist turned `roll` deg about the shaft from the line's reference."""
        fam, S = f["fam"], f["S"]
        d, ref = self.line(fam, f["k"], off)
        rs = S.to_3x3()
        grip = cc.MACE_GRIP if fam == "A" else cc.LANCE_GRIP
        return cc.frame_z(S @ self.fist_point(f), rs @ d, roll, rs @ ref) @ Matrix.Translation((0.0, 0.0, -grip))

    def rein(self, f, roll):
        """The left fist on the reins over the pommel (the stored hold), carried REIN_FOLLOW of the way with the
        chest's motion from the plain seat (it rises and leans with him), turned `roll` deg more on the reins."""
        c, S = self.st.calib["reins"], f["S"]
        rs = S.to_3x3()
        m0 = cc.frame_z(S @ cc.REIN_FIST[0], rs @ Vector(c["axis"]), c["roll"] + roll, rs @ X)
        chest = f["pose"].m["spine_03"] @ f["plain"].m["spine_03"].inverted()
        return cc.blend(m0, chest @ m0, REIN_FOLLOW) @ self.st.sock_l.inverted()

    # ------------------------------------------------------------------------------------------ clearance
    def clearance_cost(self, pc, w, fam):
        """The weapon against the rider's right arm, trunk, head and right thigh (capsules): cost where it comes
        nearer than CLEAR. The shaft within 0.1 m of the fist is the grip, not a crossing."""
        grip = cc.MACE_GRIP if fam == "A" else cc.LANCE_GRIP
        g = w @ Vector((0.0, 0.0, grip))
        a = w.to_3x3().col[2].normalized()
        if fam == "A":
            parts = [(g + a * 0.10, g + a * 0.55, 0.018), (g + a * 0.60, g + a * 0.60, 0.075), (g - a * 0.12, g - a * 0.10, 0.02)]
        else:
            parts = [(g + a * 0.10, g + a * (cc.LANCE_LEN - grip), 0.02), (g - a * 0.10, g - a * grip, 0.02)]
        head = pc.head("Head")
        body = [(pc.head("upperarm_r"), pc.head("lowerarm_r"), 0.058), (pc.head("lowerarm_r"), pc.head("hand_r"), 0.045),
                (pc.head("spine_01"), pc.head("neck_01"), 0.16), (head, head + pc.axis("Head", 1) * 0.18, 0.13),
                (pc.head("thigh_r"), pc.head("calf_r"), 0.085), (pc.head("upperarm_l"), pc.head("lowerarm_l"), 0.058)]
        cost = 0.0
        for p0, p1, r0 in parts:
            for q0, q1, r1 in body:
                gap = seg_dist(p0, p1, q0, q1) - r0 - r1
                if gap < CLEAR:
                    cost += CLEAR_COST * (CLEAR - gap)
        return cost

    def helmet_local(self):
        """The helmet's vertices (every third) in the Head bone's frame, once: pose.m["Head"] @ them is armature space."""
        if getattr(self, "_helmet", None) is None:
            rig, helmet = self.sc.rig, self.st.helmet
            bpy.context.view_layer.update()
            m = np.array((rig.matrix_world @ rig.pose.bones["Head"].matrix).inverted() @ helmet.matrix_world)
            co = np.empty(len(helmet.data.vertices) * 3)
            helmet.data.vertices.foreach_get("co", co)
            co = co.reshape(-1, 3)[::3]
            self._helmet = co @ m[:3, :3].T + m[:3, 3]
        return self._helmet

    def helmet_tree(self, pose):
        """A KD tree of the helmet's vertices as `pose` carries the head (armature space)."""
        m = np.array(pose.m["Head"])
        pts = self.helmet_local() @ m[:3, :3].T + m[:3, 3]
        kd = KDTree(len(pts))
        for i, p in enumerate(pts):
            kd.insert(p, i)
        kd.balance()
        return kd

    def helmet_cost(self, pc, kd):
        """Cost where the weapon arm (pose pc) comes nearer the helmet than HELMET_CLEAR, its sleeve allowed for."""
        s, e, w = pc.head("upperarm_r"), pc.head("lowerarm_r"), pc.head("hand_r")
        cost = 0.0
        for t, r in HELMET_ARM:
            gap = kd.find(s.lerp(e, t) if t <= 1.0 else e.lerp(w, t - 1.0))[2] - r
            if gap < HELMET_CLEAR:
                cost += HELMET_COST * (HELMET_CLEAR - gap)
        return cost

    # ------------------------------------------------------------------------------------------ the cycle
    def frames(self, fam):
        keys = KEYS[fam]
        out = []
        for p in range(1, PHASES + 1):
            k = key_at(keys, p)
            frame, hp, S = self.horse(p)
            pose, rep = self.body(S, k)
            plain, _r = self.body(S, PLAIN)
            out.append({"fam": fam, "p": p, "k": k, "frame": frame, "hp": hp, "S": S, "pose": pose, "rep": rep,
                        "plain": plain})
        return out

    def solve_arms(self, frames):
        """Both arms over the cycle at once (see the module notes). Sets each frame's arms, report and weapon."""
        fam = frames[0]["fam"]
        rider = self.rider

        def right_states(f):
            out = []
            rs = f["S"].to_3x3()
            kd = self.helmet_tree(f["pose"])
            for off in LINE_OFFSETS[fam]:
                line_cost = LINE_COST * (abs(off[0]) + abs(off[1]))
                for roll in ROLLS:
                    w = self.weapon(f, roll, off)
                    hand = self.st.weapon_hand(w, fam)
                    for sw in WEAPON_SWIVELS:
                        pc = f["pose"].clone()
                        r = rider._arm(pc, "r", hand, rs, sw)
                        cost = (r["wrist_deg"] + 5.0 * max(r["wrist_deg"] - WRIST_SOFT, 0.0) + 60.0 * (r["short_mm"] > 1.0)
                                + line_cost + self.clearance_cost(pc, w, fam) + self.helmet_cost(pc, kd))
                        sh = pc.head("upperarm_r")
                        out.append((roll, sw, hand, cost, pc.head("lowerarm_r") - sh, pc.head("hand_r") - sh, off))
            return sorted(out, key=lambda s: s[3])[:PRUNE]

        def left_states(f):
            out = []
            rs = f["S"].to_3x3()
            for roll in REIN_ROLLS:
                hand = self.rein(f, roll)
                for sw in SWIVELS:
                    pc = f["pose"].clone()
                    r = rider._arm(pc, "l", hand, rs, sw)
                    cost = r["wrist_deg"] + 5.0 * max(r["wrist_deg"] - WRIST_SOFT, 0.0) + 60.0 * (r["short_mm"] > 1.0)
                    sh = pc.head("upperarm_l")
                    out.append((roll, sw, hand, cost, pc.head("lowerarm_l") - sh, pc.head("hand_l") - sh, (0.0, 0.0)))
            return out

        for side, states in (("r", right_states), ("l", left_states)):
            nodes = [states(f) for f in frames]
            path = cyclic_path(nodes)
            if DEBUG:
                print("## dp", fam, side, [(f["p"], round(min(s[3] for s in node), 1), round(node[j][3], 1), node[j][0], node[j][1],
                                             node[j][6]) for f, node, j in zip(frames, nodes, path)])
            for f, node, j in zip(frames, nodes, path):
                roll, sw, hand, _c, _e, _h, off = node[j]
                f["rep"][f"arm_{side}"] = rider._arm(f["pose"], side, hand, f["S"].to_3x3(), sw)
                f[f"roll_{side}"], f[f"swivel_{side}"] = roll, sw
                if side == "r":
                    f["line_offset"] = off
        for f in frames:
            grip = cc.MACE_GRIP if fam == "A" else cc.LANCE_GRIP
            f["weapon"] = f["pose"].m["hand_r"] @ self.st.sock_r @ Matrix.Translation((0.0, 0.0, -grip))
        return frames


def cyclic_path(nodes):
    """The least-cost path through the states of every phase that closes on itself (the last phase leads into
    the first): per state its cost; between phases the fist's turn, the elbow's swivel and the weapon line's
    offset change, and the elbow moving further than the wrist (from the shoulder). Tries the START_CANDIDATES
    cheapest first-phase states."""
    n = len(nodes)
    costs = [np.array([s[3] for s in node]) for node in nodes]
    elbows = [np.array([tuple(s[4]) for s in node]) for node in nodes]
    hands = [np.array([tuple(s[5]) for s in node]) for node in nodes]
    rolls = [np.array([s[0] for s in node]) for node in nodes]
    sws = [np.array([s[1] for s in node]) for node in nodes]
    offs = [np.array([s[6] for s in node]) for node in nodes]

    def trans(i, j):
        past = (np.linalg.norm(elbows[j][None] - elbows[i][:, None], axis=2)
                - np.linalg.norm(hands[j][None] - hands[i][:, None], axis=2))
        dr = np.abs((rolls[j][None] - rolls[i][:, None] + 180.0) % 360.0 - 180.0)
        ds = np.abs((sws[j][None] - sws[i][:, None] + 180.0) % 360.0 - 180.0)
        do = np.abs(offs[j][None] - offs[i][:, None]).sum(axis=2)
        cm = 100.0 * np.maximum(past, 0.0)
        return KEEP_ROLL * dr + KEEP_SWIVEL * ds + KEEP_LINE * do + ELBOW_KEEP * cm + ELBOW_QUAD * cm * cm

    steps = [trans(i, i + 1) for i in range(n - 1)]
    close = trans(n - 1, 0)
    best = None
    for s0 in np.argsort(costs[0])[:START_CANDIDATES]:
        acc = np.full(len(nodes[0]), np.inf)
        acc[s0] = costs[0][s0]
        back = []
        for i in range(n - 1):
            total = acc[:, None] + steps[i]
            back.append(np.argmin(total, axis=0))
            acc = total.min(axis=0) + costs[i + 1]
        end = acc + close[:, s0]
        j = int(np.argmin(end))
        if best is None or end[j] < best[0]:
            path = [j]
            for bk in reversed(back):
                path.append(int(bk[path[-1]]))
            best = (float(end[j]), list(reversed(path)))
    return best[1]


# ---------------------------------------------------------------------------------------------- props

def pennant_frame(lance_m, S, drag):
    """The pennant below the lance's head: hanging down and a little back, pushed by the air as the lance moves
    (drag: the head's velocity from the phase before, m per phase), square to the shaft."""
    a = lance_m.to_3x3().col[2].normalized()
    p = lance_m @ Vector((0.0, 0.0, cc.LANCE_LEN - cc.PENNANT_AT))
    want = S.to_3x3() @ Vector((0.0, 0.3, -1.0)) - drag * 2.5
    out = want - a * want.dot(a)
    out = out.normalized() if out.length > 1e-6 else S.to_3x3() @ Vector((0.0, 0.0, -1.0))
    return Matrix.Translation(p) @ Matrix((out, a.cross(out), a)).transposed().to_4x4()


def head_point(f):
    """The mace head's centre or the lance's point, world."""
    w = f["weapon"]
    return w @ Vector((0.0, 0.0, cc.MACE_GRIP + 0.60 if f["fam"] == "A" else cc.LANCE_LEN))


def props(me, frames):
    st = me.st
    n = len(frames)
    for i, f in enumerate(frames):
        f["props"] = st.props(f["pose"], f["hp"], f["S"], f["fam"], f["weapon"])
        if f["fam"] == "B":
            prev = frames[(i - 1) % n]
            f["props"]["pennant"] = pennant_frame(f["weapon"], f["S"], head_point(f) - head_point(prev))
    return frames


# ---------------------------------------------------------------------------------------------- checks

JOINTS = ("pelvis", "spine_03", "Head", "lowerarm_r", "hand_r", "lowerarm_l", "hand_l", "calf_l", "calf_r")


def checks_for(me, frames):
    st, sc = me.st, me.sc
    fam = frames[0]["fam"]
    legs = [o for o in st.body if o.name in ("Male_Peasant_Legs", "Male_Peasant_Feet")]
    rest = [o for o in st.body if o not in legs]
    weapon = st.mace if fam == "A" else st.lance
    cross = {"weapon_horse": [], "weapon_rider": [], "pennant_horse_rider": [], "body_horse": [], "legs_horse": [],
             "legs_barding": []}
    for f in frames:
        st.show("Idle", f["frame"], f["pose"], f["props"])
        ht, btr = cc.tree_of([sc.horse_mesh]), cc.tree_of(st.barding_objects())       # the shell and the skirt
        grip = (f["pose"].m["hand_r"] @ st.sock_r).translation
        cross["weapon_horse"].append(cc.crossings([weapon], ht) + cc.crossings([weapon], btr))
        cross["weapon_rider"].append(cc.crossings([weapon], bm.tree_away(st.body, grip, 0.12)))
        cross["pennant_horse_rider"].append(cc.crossings([st.pennant], cc.tree_of([sc.horse_mesh] + st.barding_objects()
                                                                                   + st.body)) if fam == "B" else 0)
        cross["body_horse"].append(cc.crossings(rest, ht))
        cross["legs_horse"].append(cc.crossings(legs, ht))
        cross["legs_barding"].append(cc.crossings(legs, btr))
        for key, n in st.helmet_crossings(weapon).items():
            cross.setdefault(key, []).append(n)
    reps = [f["rep"] for f in frames]
    table = TABLES[fam]
    seq = [frames[p - 1] for p in table]
    px = hc.GAME_PPM

    def moved(a, b):
        j = max((b["pose"].head(n) - a["pose"].head(n)).length for n in JOINTS)
        return j * px, (head_point(b) - head_point(a)).length * px

    steps = [moved(a, b) for a, b in zip(seq, seq[1:] + seq[:1])]
    past = [max((b["pose"].head(f"lowerarm_{x}") - a["pose"].head(f"lowerarm_{x}")).length
                - (b["pose"].head(f"hand_{x}") - a["pose"].head(f"hand_{x}")).length for x in "lr")
            for a, b in zip(frames, frames[1:] + frames[:1])]
    if DEBUG:
        print("## elbow past wrist cm, phase p to p+1", fam, [round(100 * v, 1) for v in past])
        print("## weapon head (world)", fam, [tuple(round(v, 2) for v in head_point(f)) for f in frames])
        print("## fist to head centre (m)", fam, [round(((f["pose"].m["hand_r"] @ st.sock_r).translation
                                                          - f["pose"].head("Head")).length, 3) for f in frames])
    heads = [head_point(f) for f in frames]
    out = {
        "wrist_deg_per_phase": {x: [round(r[f"arm_{x}"]["wrist_deg"], 1) for r in reps] for x in "lr"},
        "wrist_deg_max": {x: round(max(r[f"arm_{x}"]["wrist_deg"] for r in reps), 1) for x in "lr"},
        "arms_short_mm_max": {x: round(max(r[f"arm_{x}"]["short_mm"] for r in reps), 1) for x in "lr"},
        "feet_off_treads_mm_max": round(max(r[f"leg_{x}"]["ball_off_mm"] for r in reps for x in "lr"), 1),
        "knee_bend_deg": [round(min(r[f"leg_{x}"]["knee_deg"] for r in reps for x in "lr"), 1),
                          round(max(r[f"leg_{x}"]["knee_deg"] for r in reps for x in "lr"), 1)],
        "crossings_per_phase": cross,
        "crossings_max": {k: max(v) for k, v in cross.items()},
        "largest_step_px": {"body_joint": round(max(s[0] for s in steps), 1), "weapon_head": round(max(s[1] for s in steps), 1)},
        "step_px_per_table_entry": [[round(a, 1), round(b, 1)] for a, b in steps],
        "elbow_past_wrist_cm_max": round(100.0 * max(past), 1),
        "weapon_head_world_per_phase": [[round(v, 3) for v in h] for h in heads],
        "fist_roll_swivel_per_phase": {x: [[f[f"roll_{x}"], f[f"swivel_{x}"]] for f in frames] for x in "rl"},
    }
    # each half of the cycle's blow lands where the head is lowest (A) or the point furthest forward (B)
    score = [-h.z for h in heads] if fam == "A" else [-h.y for h in heads]
    out["strike_phases"] = [max(half, key=lambda p: score[p - 1]) for half in (range(1, 10), range(10, 19))]
    out["weapon_head_min_x_m"] = round(max(h.x for h in heads), 3)     # (right is -x: the head's nearest to the centreline)
    return out


# ---------------------------------------------------------------------------------------------- main

TITLE = "Cataphract melee: family A two overhand mace blows, family B two couched lance thrusts; 18 phases each"


def notes(c):
    a, b = c["A"], c["B"]
    return [
        "Carrier: Knight melee (state 106, also the attack on a building, 107), 18 phases in 8 facings, delay 3 (4 updates per "
        "entry). Family A (even unit index) slots 576-719, table 1-18 (1.8 s), hit sounds at 8 and 17; family B (odd) slots "
        "1296-1439, table 1-8, 8, 9-17, 17, 18 (2.0 s), hit sounds at 8 and 16.",
        "A: overhand blows chopped down on the horse's right in a near-vertical plane turned out to the right: the mace cocked back "
        "over the right shoulder (1-4); he rises in the stirrups, turns his chest into the blow and it lands front right, clear of "
        "the horse's head (5-8); he sinks back, lifts it and cocks it again (9-13) for a second blow turned further out (14-17); 18 "
        "lifts it back to 1.",
        "B: the lance couched under the right arm, the point right of the horse's head; drawn back (1-4), driven forward by the whole "
        "body as he rises (5-8, held), withdrawn (9-12), drawn back (13), thrust lower (14-17: the point arrives at 16, full out "
        "at 17, held). The horse stands, swaying its head (source Idle out and back over the cycle).",
        "Kit: sheffrator's face-mask helmet with its plume (here in the team colour of the game's palette 1); family A the author's "
        "ornate mace, family B the lance and its pennon. The caparison's skirt and the plume hang still in each phase.",
        f"Wrists from straight (B3 power grip), worst phase: A mace hand {a['wrist_deg_max']['r']} / rein hand "
        f"{a['wrist_deg_max']['l']} deg; B lance hand {b['wrist_deg_max']['r']} / rein hand {b['wrist_deg_max']['l']} deg. Arms short "
        f"{max(a['arms_short_mm_max'].values())} / {max(b['arms_short_mm_max'].values())} mm; feet on the treads within "
        f"{max(a['feet_off_treads_mm_max'], b['feet_off_treads_mm_max'])} mm; knees {min(a['knee_bend_deg'][0], b['knee_bend_deg'][0])}-"
        f"{max(a['knee_bend_deg'][1], b['knee_bend_deg'][1])} deg (the rise).",
        f"Crossings (triangle pairs, worst phase, A / B): weapon/horse and caparison (shell and skirt) "
        f"{a['crossings_max']['weapon_horse']} / {b['crossings_max']['weapon_horse']}; weapon/rider (the fist left out) "
        f"{a['crossings_max']['weapon_rider']} / {b['crossings_max']['weapon_rider']}; pennant "
        f"{b['crossings_max']['pennant_horse_rider']}; weapon/helmet {a['crossings_max']['weapon_helmet']} / "
        f"{b['crossings_max']['weapon_helmet']}, hands/helmet {a['crossings_max']['hands_helmet']} / "
        f"{b['crossings_max']['hands_helmet']}, head through the helmet {a['crossings_max']['head_helmet']} / "
        f"{b['crossings_max']['head_helmet']}, plume/rider, helmet and weapon {a['crossings_max']['plume_rider_weapon']} / "
        f"{b['crossings_max']['plume_rider_weapon']}; the aventail presses the coat and the shoulders "
        f"({a['crossings_max']['helmet_torso']} / {b['crossings_max']['helmet_torso']}). The blows land (A: the mace head "
        f"lowest; B: the point furthest out) at phases {a['strike_phases']} / {b['strike_phases']}.",
        f"Largest move per table step at 57.37 px/m: body joint {a['largest_step_px']['body_joint']} / {b['largest_step_px']['body_joint']} "
        f"px, weapon head {a['largest_step_px']['weapon_head']} / {b['largest_step_px']['weapon_head']} px; elbows never outrun "
        f"their wrists by more than {max(a['elbow_past_wrist_cm_max'], b['elbow_past_wrist_cm_max'])} cm between phases.",
        "Movie timing: family A's table twice, then family B's twice; one frame per update at 40 per second."]


def main():
    t0 = time.time()
    me = Melee()
    st, sc = me.st, me.sc
    fams = [f for f in os.environ.get("CAT_FAMILIES", "AB")]
    frames, checks = [], {}
    for fam in fams:
        fr = me.solve_arms(me.frames(fam))
        props(me, fr)
        print(f"## solved {fam} in {time.time() - t0:.1f} s")
        checks[fam] = checks_for(me, fr)
        c = checks[fam]
        print("## checks", fam, {k: v for k, v in c.items() if not k.endswith("per_phase") and k != "step_px_per_table_entry"})
        print("## wrists", fam, c["wrist_deg_per_phase"])
        print("## crossings", fam, {k: v for k, v in c["crossings_per_phase"].items()})
        print("## steps", fam, c["step_px_per_table_entry"])
        frames += fr
    if NORENDER:
        print("## done (no renders)", round(time.time() - t0, 1), "s")
        return

    def show(i):
        f = frames[i]
        st.show("Idle", f["frame"], f["pose"], f["props"])

    blocks = []
    for n, fam in enumerate(fams):
        base = n * PHASES
        labels = [f"{p}" + (" hit" if p in HITS[fam] else "") for p in range(1, PHASES + 1)]
        b = hc.render_views(STATE, PHASES, lambda i, base=base: show(base + i), st.objects, labels, tag=f"fam_{fam}",
                            turntable=sc.tt, ppm={"3q": float(os.environ["CAT_PPM3Q"])} if LAB and "CAT_PPM3Q" in os.environ else None)
        b["heading"] = (f"family {fam}, {cc.FAMILIES[fam]}, slots {SLOTS[fam]}: phases 1-18 (hit sounds at "
                        f"{HITS[fam][0]} and {HITS[fam][1]})")
        blocks.append(b)
    seq = []
    for n, fam in enumerate(fams):
        seq += [(n * PHASES + p - 1, DELAY) for p in TABLES[fam]] * 2
    movie = None if LAB else hc.render_mp4(STATE, len(frames), show, st.objects, seq, STATE, turntable=sc.tt)
    if len(fams) == 2:
        hc.write_sheet_manifest(STATE, blocks, TITLE, notes(checks), movie, per_row=PHASES)
    else:
        hc.write_sheet_manifest(STATE, blocks, TITLE, [], movie, per_row=PHASES)
    if not LAB and len(fams) == 2:
        report = {"carrier": {f: {"slots": SLOTS[f], "table": TABLES[f], "updates_per_entry": DELAY, "hit_phases": HITS[f]}
                              for f in "AB"},
                  "keys": {f: {str(p): {k: list(v) if isinstance(v, tuple) else v for k, v in spec.items()}
                               for p, spec in KEYS[f].items()} for f in "AB"},
                  "checks": checks}
        hc.write_json(DATA / "melee.json", report)
    print("## done", round(time.time() - t0, 1), "s")


if __name__ == "__main__":
    main()
