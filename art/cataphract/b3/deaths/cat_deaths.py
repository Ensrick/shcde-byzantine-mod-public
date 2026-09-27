"""The Cataphract's two deaths on the Knight carrier (art/hoplite/CARRIER_KNIGHT.md), shared by both families.
Night shift 2026-09-26, cataphract-helper, item 2.

- Death A (state 111): slots 1440-1631; death B (states 112-116): slots 1632-1823. 24 phases in 8 facings,
  delay 2 (3 updates per entry); 1-23 once, then 24 held 60 entries (1.7 s of fall, 4.5 s of corpse). The
  frames are shared by both families, so the rider carries the mace (the unit's weapon; the native deaths show
  the sword knight in both families). Block B has the arrow (the lead: CARRIER_KNIGHT.md's reading of the
  blocks is the known error); a blood pool spreads from about phase 19, as the carrier's art shows.
- A: the horse is struck and rears (up to 22 deg about its hind hooves, phases 1-9), then goes down onto its
  right side (the source `Death`, Quaternius CC0, mirrored left to right). The rider leans into the rear to
  stay on, flings the mace clear as the horse goes over (8), is thrown off to the right (9-10), knees drawn
  up and arms pulled in, tips over and lands on his back beyond the horse's back (16); the mace lands ahead of
  the horse and settles.
- B: an arrow strikes the rider's chest (1): he recoils and the mace falls from his hand (1-3); he lets go of
  the reins and slumps over the pommel, sagging to his right (4-7), then slides off the horse's right side,
  limp, arms hanging close (8-14), onto the ground by its shoulder, on his back. The horse, hit as well, shies
  a little and collapses onto its left side, away from him (the source `Death` as it is, 8-19).
The horse is lifted wherever the source dips below the ground; the reins fall slack from the bit once let go.

Method: the seated phases are the ride's body (art/cataphract/b3/melee/cat_melee.py, Melee.body, with its rise
and bend) on the saddle of the moving horse, the rein fist and the mace carried as in cavalry's ride (the stored
data/ride.json hold) and the arms solved over those phases for straight wrists. Off the horse the body is eased
between key poses (the seat as it leaves, a tuck or a limp hang, the landing, the lying pose) while the pelvis
follows its path (an exit from the seat, a sideways tip, the fall); the arms stay folded in or hanging, never
out. Off the horse the body may not pass through it: each phase takes the least push out to his right that
clears the horse, smoothed over time (the first phase off keeps the seat's leg contact); once down he stays
where he lands. The mace and the arrow are rigid props: the mace in the fist until let go, then under
gravity, turning to lie flat on the ground (on its own lowest point). The caparison's skirt hangs still from the
horse in each phase, clear of its skin and above the ground (cat_common.Skirt.show; a panel the skin would push out
past SKIRT_NEED_MAX just hangs), and the helmet's plume hangs from the finial as the head carries it
(cat_common.Plume.show).

Run on Sol's Cataphract outfit from the repository root (one headless Blender at below-normal priority):
  blender --background -t 2 --factory-startup --python-exit-code 1 art/outfits/outfit_cataphract.blend \\
      --python art/cataphract/b3/deaths/cat_deaths.py
then:  py -3 art/horse/sheet.py cat_deaths art/cataphract/b3/deaths
Environment: CAT_NORENDER=1 checks only; CAT_LAB=<folder> renders the sheet into that folder instead.
"""

import math
import os
import sys
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "melee"))
import cat_common as cc  # noqa: E402
import cat_melee as cm  # noqa: E402

br, bm, hc = cc.br, cc.bm, cc.hc
LAB = os.environ.get("CAT_LAB")
NORENDER = os.environ.get("CAT_NORENDER") == "1"
DEBUG = os.environ.get("CAT_DEBUG") == "1"
OUT = Path(LAB) if LAB else HERE
hc.WORK, hc.REVIEW = OUT / "_work", OUT / "review"       # (set after cat_melee, which points them at melee/)
DATA = HERE / "data"
STATE = "cat_deaths"
X, Y, Z = Vector((1.0, 0.0, 0.0)), Vector((0.0, 1.0, 0.0)), Vector((0.0, 0.0, 1.0))
F_MIRROR = Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0))

PHASES = 24
DELAY = 3
TABLE = list(range(1, 24)) + [24] * 60
DT = DELAY / hc.UPDATES_PER_S               # 0.075 s per phase
GRAVITY = 9.81
BLOCKS = {"A": {"slots": "1440-1631", "states": "111"}, "B": {"slots": "1632-1823", "states": "112-116"}}

# the horse: rear (deg of pitch about the hind hooves) and the source Death's frame per phase (eased between);
# A falls onto its right side (the source mirrored), B onto its left (the source as it is)
HORSE = {
    "A": dict(mirror=True, rear={1: 0, 2: 6, 3: 13, 4: 19, 5: 22, 6: 20, 7: 13, 8: 6, 9: 2, 10: 0},
              death={1: 0.0, 7: 2.0, 19: 20.0, 24: 30.0}),
    "B": dict(mirror=False, rear={1: 0, 3: 3, 5: 6, 7: 4, 9: 0},
              death={1: 0.0, 8: 1.5, 19: 20.0, 24: 30.0}),
}

# the rider while seated: the ride's body keys (cat_melee.Melee.body) per phase, eased between
SEAT = {
    "A": {1: dict(lean=8, twist=0, side=0, look=(0, 4)), 2: dict(lean=0, twist=4, side=-3, look=(0, -4)),
          4: dict(lean=18, twist=-4, side=2, look=(0, 14)), 6: dict(lean=24, twist=-8, side=5, look=(-10, 18)),
          8: dict(lean=14, twist=-14, side=12, look=(-25, 12))},
    "B": {1: dict(lean=-10, twist=4, side=-2, look=(6, -14)), 2: dict(lean=-13, twist=5, side=-3, look=(8, -20)),
          3: dict(lean=-6, twist=4, side=-2, look=(4, -6)), 5: dict(lean=22, twist=-6, side=8, look=(-10, 30)),
          6: dict(lean=30, twist=-10, side=16, look=(-16, 38)), 7: dict(lean=34, twist=-14, side=26, look=(-24, 44))},
}
SEAT_DEFAULTS = dict(rise=0.0, fwd=0.0, sh=(0.0, 0.0))
# the fall: the last phase in the saddle; the phase he is down; the reins let go at the end of `let_go`, the mace
# at the end of `mace_go`; the mace's extra push (m/s, world); the body's path: a sideways tip on the way (at t, the pelvis turned
# `roll` deg about the horse's long axis, - to his right, and `pitch` deg head-forward), the pelvis's exit from the
# seat over the first two phases off the horse (world m from the seat), the push's upward share while in the air,
# where the pelvis lies (world x, y) and the heading of his head as he lies on his back
FALL = {
    "A": dict(leave=8, land=16, let_go=8, mace_go=8, throw=Vector((-1.2, -0.2, 0.5)), tip=(0.4, -45.0, 0.0),
              exit=((-0.14, 0.0, 0.14), (-0.38, 0.02, 0.22)), up=0.25, lie_at=(-1.65, -0.10), heading=(-0.45, 0.9)),
    "B": dict(leave=7, land=14, let_go=4, mace_go=2, throw=Vector((-0.25, -0.45, 0.0)), tip=(0.4, -45.0, 30.0),
              exit=((-0.08, -0.02, -0.02), (-0.24, -0.05, -0.10)), up=0.1, lie_at=(-0.88, -0.40), heading=(-0.55, -0.8)),
}
POOL_FROM = 19                              # the blood pools spread from here to 24
PUSH_STEP, PUSH_MAX = 0.02, 0.8             # off the horse the body is pushed out (-x) of the horse, smoothed in time

# arrow (block B): the Hoplite's earlier B2 size (0.70 m, 0.58 m showing) at 18 mm, in the right breast, the
# shaft leaving forward, out to his right and up (it came from the front right, from above)
ARROW = {"length": 0.70, "embed": 0.12, "radius": 0.009, "vane": (0.13, 0.03), "entry": (-0.085, 0.07),
         "out": (-0.65, -0.75, 0.55)}
BLOOD = {"horse": (0.42, 0.62), "rider": (0.26, 0.38), "colour": (0.30, 0.015, 0.015)}
# the caparison's skirt hangs still (cat_common.Skirt.hang: half carried, half plumb, out past the skin), but in a
# death a panel the skin would push out further than this (a leg raised in the rear, the neck laid over the chest
# when the horse is down) just hangs, half carried, half plumb: pushed clear it would flip up into the air
SKIRT_NEED_MAX = math.radians(60.0)
FAR = np.array([[1.0e6, 1.0e6, 1.0e6]])     # a skin nowhere near the panels: Skirt.hang without the push


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


def keyed(keys, p):
    """A value eased linearly between numeric keys (the Border Rider's death timing, build_idle_death.keyed)."""
    ks = sorted(keys)
    if p <= ks[0]:
        return keys[ks[0]]
    for a, b in zip(ks, ks[1:]):
        if a <= p <= b:
            return keys[a] + (keys[b] - keys[a]) * (p - a) / (b - a)
    return keys[ks[-1]]


def eased(keys, p):
    """Dict keys eased (smoothstep) between the key phases; numbers and tuples of numbers."""
    ks = sorted(keys)
    if p <= ks[0]:
        return dict(keys[ks[0]])
    if p >= ks[-1]:
        return dict(keys[ks[-1]])
    a = max(k for k in ks if k <= p)
    b = min(k for k in ks if k >= p)
    if a == b:
        return dict(keys[a])
    w = smooth((p - a) / (b - a))
    out = {}
    for n, va in keys[a].items():
        vb = keys[b][n]
        out[n] = tuple(x + (y - x) * w for x, y in zip(va, vb)) if isinstance(va, tuple) else va + (vb - va) * w
    return out


def blend_basis(a, b, w):
    out = {}
    for n in a:
        ta, qa, _ = a[n].decompose()
        tb, qb, _ = b[n].decompose()
        if qa.dot(qb) < 0.0:
            qb = -qb
        out[n] = Matrix.Translation(ta.lerp(tb, w)) @ qa.slerp(qb, w).to_matrix().to_4x4()
    return out


def rigid(m):
    t, q, _ = m.decompose()
    return Matrix.Translation(t) @ q.to_matrix().to_4x4()


def swap_side(n):
    if n.endswith(".L"):
        return n[:-2] + ".R"
    if n.endswith(".R"):
        return n[:-2] + ".L"
    return n


def frame_along(origin, z, ref=Z):
    z = Vector(z).normalized()
    x = Vector(ref) - z * Vector(ref).dot(z)
    x = x.normalized() if x.length > 1e-6 else z.orthogonal().normalized()
    return Matrix.Translation(Vector(origin)) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()


# ---------------------------------------------------------------------------------------------- props

def build_arrow():
    """The death's arrow (block B): the Hoplite's B2 shape (six-sided shaft, three pale vanes near the nock) at 18
    mm, 0.70 m; the head is inside the body. Arrow space: the nock at the origin, +Z to the head."""
    bm_ = bmesh.new()
    r, length = ARROW["radius"], ARROW["length"]
    br.add_tube(bm_, [(0.0, 0.0, 0.0), (0.0, 0.0, length)], r, segments=6, mat_index=0)
    vl, vh = ARROW["vane"]
    for k in range(3):
        a = 2.0 * math.pi * k / 3.0
        d = Vector((math.cos(a), math.sin(a), 0.0))
        z0, z1 = 0.02, 0.02 + vl
        quad = [bm_.verts.new(d * r + Vector((0.0, 0.0, z0))), bm_.verts.new(d * r + Vector((0.0, 0.0, z1))),
                bm_.verts.new(d * (r + vh) + Vector((0.0, 0.0, z1 - 0.02))),
                bm_.verts.new(d * (r + vh) + Vector((0.0, 0.0, z0 + 0.03)))]
        bm_.faces.new(quad).material_index = 1           # (Workbench draws both sides)
    return br.mesh_object("Cataphract_Death_Arrow", bm_, [cc.material("cat_arrow_shaft", (0.52, 0.38, 0.22)),
                                                          cc.material("cat_arrow_fletching", (0.86, 0.85, 0.80))])


def build_pool(name, radii, seed):
    """A blood pool on the ground (the Hoplite's B2 pool): an uneven disc, 1.5 mm above the ground, unit size at
    the origin; scaled as it spreads."""
    rng = np.random.default_rng(seed)
    n = 28
    lo, hi = radii
    r = lo + (hi - lo) * (0.5 + 0.5 * np.sin(np.linspace(0, 2 * np.pi, n, endpoint=False) * 3 + 0.7))
    r = r * (0.85 + 0.3 * rng.random(n))
    r = np.convolve(np.concatenate([r[-2:], r, r[:2]]), np.ones(5) / 5, mode="valid")
    bm_ = bmesh.new()
    ring = [bm_.verts.new((r[j] * math.cos(2 * math.pi * j / n), r[j] * math.sin(2 * math.pi * j / n), 0.0))
            for j in range(n)]
    bm_.faces.new(ring)
    return br.mesh_object(name, bm_, cc.material("cat_blood", BLOOD["colour"]))


# ---------------------------------------------------------------------------------------------- the stage

class Deaths:
    def __init__(self):
        self.me = cm.Melee()
        self.st, self.sc, self.rider = self.me.st, self.me.sc, self.me.rider
        sc = self.sc
        self.tt_rest = sc.horse_tt.matrix_basis.copy()
        hb = sc.horse.data.bones
        self.hrest = {b.name: b.matrix_local.copy() for b in hb}
        self.hparent = {b.name: (b.parent.name if b.parent else None) for b in hb}
        self.horder, todo = [], [b.name for b in hb if b.parent is None]
        while todo:
            n = todo.pop(0)
            self.horder.append(n)
            todo += [c.name for c in hb[n].children]
        self.arrow = build_arrow()
        self.pools = {"horse": build_pool("Cataphract_Blood_Horse", BLOOD["horse"], 7),
                      "rider": build_pool("Cataphract_Blood_Rider", BLOOD["rider"], 11)}
        for o in [self.arrow] + list(self.pools.values()):
            o.parent = sc.tt
        self.pose0 = br.Pose(sc.rig).fk({})
        self.rest_rot = {n: self.pose0.m[n].to_3x3() for n in self.pose0.order}
        self.open_hands = {n: Matrix.Identity(4) for n in self.st.digits}
        co = np.empty(len(self.st.mace.data.vertices) * 3)
        self.st.mace.data.vertices.foreach_get("co", co)
        self.mace_pts = co.reshape(-1, 3)                  # every vertex of the mace, to find its lowest point

    # ------------------------------------------------------------------------------------------ horse
    def set_horse(self, hp):
        """Pose the horse from armature-space matrices (the action detached)."""
        horse = self.sc.horse
        horse.animation_data.action = None
        for n in self.horder:
            p = self.hparent[n]
            rel = self.hrest[p].inverted() @ self.hrest[n] if p else self.hrest[n]
            pm = hp[p] if p else Matrix.Identity(4)
            horse.pose.bones[n].matrix_basis = (pm @ rel).inverted() @ hp[n]
        bpy.context.view_layer.update()

    def lowest(self, objs):
        return min(float(hc.ac.world_mesh(o)[0][:, 2].min()) for o in objs)

    def horse_at(self, blk, p):
        """The horse at phase p: the source Death's frame (mirrored for A), reared about its hind hooves and lifted
        where it would dip below the ground. Returns its bone matrices and the turntable matrix (the rear)."""
        sc, spec = self.sc, HORSE[blk]
        sc.horse_tt.matrix_basis = self.tt_rest
        src = sc.horse_pose("Death", keyed(spec["death"], p))
        hp = {n: F_MIRROR @ src[swap_side(n)] @ F_MIRROR for n in src} if spec["mirror"] else src
        self.set_horse(hp)
        rear = keyed(spec["rear"], p)
        r = Matrix.Identity(4)
        if rear:
            hooves = [hp[b] @ Vector((0.0, sc.horse.data.bones[b].length, 0.0)) for b in ("FFB.L", "FFB.R")]
            pivot = (hooves[0] + hooves[1]) / 2
            pivot.z = hc.GROUND_Z
            r = Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(-rear), 4, "X") @ Matrix.Translation(-pivot)
        sc.horse_tt.matrix_basis = r @ self.tt_rest
        bpy.context.view_layer.update()
        low = self.lowest([sc.horse_mesh, self.st.barding])
        if low < hc.GROUND_Z:
            r = Matrix.Translation((0.0, 0.0, hc.GROUND_Z - low)) @ r
            sc.horse_tt.matrix_basis = r @ self.tt_rest
            bpy.context.view_layer.update()
        return hp, r

    def show_horse(self, f):
        """The horse at frame f, its caparison's skirt hanging still from it: out of its skin (up to SKIRT_NEED_MAX)
        and above the ground."""
        self.set_horse(f["hp"])
        self.sc.horse_tt.matrix_basis = f["rear"] @ self.tt_rest
        bpy.context.view_layer.update()
        sk = self.st.skirt
        hp = {pb.name: pb.matrix.copy() for pb in self.sc.horse.pose.bones}
        down = (self.sc.horse.matrix_world.to_3x3().inverted() @ Vector((0.0, 0.0, -1.0))).normalized()
        fr = sk.pose(hp, tuple(down))
        skin = sk.skin()
        need = sk.need(fr, skin)
        sk.show(hp, np.where(need > SKIRT_NEED_MAX, sk.hang(fr, FAR), sk.hang(fr, skin)), hc.GROUND_Z)
        bpy.context.view_layer.update()

    # ------------------------------------------------------------------------------------------ rider poses
    def canon(self, spec, digits):
        """A body pose from the rest (standing, facing -y): the spine curled (+ forward) and bent (+ to his right),
        the head pitched and turned, the limbs aimed along directions in the body's frame (+x his left, -y his
        front, +z up). Returns the local basis of every bone."""
        pose = br.Pose(self.sc.rig).fk(digits)
        for b, (c, s) in zip(("spine_01", "spine_02", "spine_03"), spec.get("spine", ((0, 0),) * 3)):
            pose.rotate(b, Quaternion(Y, -math.radians(s)) @ Quaternion(X, math.radians(c)))
        yaw, pitch = spec.get("head", (0.0, 0.0))
        for b in ("neck_01", "Head"):
            pose.rotate(b, Quaternion(Z, math.radians(yaw / 2)) @ Quaternion(X, math.radians(pitch / 2)))
        for side, s in (("l", 1.0), ("r", -1.0)):
            for upper, lower, key in ((f"upperarm_{side}", f"lowerarm_{side}", "arm"), (f"thigh_{side}", f"calf_{side}", "leg")):
                if key + "_" + side not in spec:
                    continue
                d1, d2 = spec[key + "_" + side]
                pose.aim(upper, pose.head(upper) + Vector((s * d1[0], d1[1], d1[2])))
                pose.aim(lower, pose.head(lower) + Vector((s * d2[0], d2[1], d2[2])))
        return pose.basis()

    def seat_pose(self, blk, p, S, plain):
        """The seated body at phase p on saddle frame S (arms still at rest)."""
        k = dict(SEAT_DEFAULTS, **eased(SEAT[blk], p))
        pose, rep = self.me.body(S, k)
        return pose, rep, k

    # ------------------------------------------------------------------------------------------ build a block
    def build(self, blk):
        sc, st, fall = self.sc, self.st, FALL[blk]
        frames = []
        for p in range(1, PHASES + 1):
            hp, r = self.horse_at(blk, p)
            S = r @ br.saddle_frame(hp, st.s0, st.torso_rest)
            frames.append({"blk": blk, "p": p, "hp": hp, "rear": r, "S": S})
        # 1. seated: the body; the arms solved over the phases the fists still hold the reins and the mace (straight
        #    wrists, the fist's turn and the elbow eased); after letting go (B) the arms hang
        seated = [f for f in frames if f["p"] <= fall["leave"]]
        for f in seated:
            f["pose"], f["rep"], f["k"] = self.seat_pose(blk, f["p"], f["S"], None)
            f["plain"], _r = self.me.body(f["S"], cm.PLAIN)
            f["seated"] = True
        for side, last in (("r", fall["mace_go"]), ("l", fall["let_go"])):
            holding = [f for f in seated if f["p"] <= last]
            self.seated_arms(blk, holding, side)
        for side, last in (("r", fall["mace_go"]), ("l", fall["let_go"])):
            self.hanging_arms(blk, seated, frames[last - 1], side)
        # 2. off the horse: key bases eased, the pelvis along its path, kept out of the horse
        self.free_phases(blk, frames)
        self.push_clear(blk, frames)
        # 3. props
        self.props(blk, frames)
        return frames

    def seated_arms(self, blk, frames, side):
        """One arm over the phases its fist holds (a path through each phase's states, as the melee's cycle but
        open): the fist's turn and the elbow's swivel for the straightest wrist with the least change."""
        rider, st = self.rider, self.st
        c = st.calib

        def right_states(f):
            out = []
            rs = f["S"].to_3x3()
            for roll in cm.ROLLS:
                w = st.weapon(f["S"], "A", roll, direction=Vector(c["A"]["direction"]))
                hand = st.weapon_hand(w, "A")
                for sw in cm.WEAPON_SWIVELS:
                    pc = f["pose"].clone()
                    r = rider._arm(pc, "r", hand, rs, sw)
                    cost = r["wrist_deg"] + 5.0 * max(r["wrist_deg"] - cm.WRIST_SOFT, 0.0) + 60.0 * (r["short_mm"] > 1.0)
                    sh = pc.head("upperarm_r")
                    out.append((roll, sw, hand, cost, pc.head("lowerarm_r") - sh, pc.head("hand_r") - sh, (0.0, 0.0)))
            return sorted(out, key=lambda s: s[3])[:cm.PRUNE]

        def left_states(f):
            out = []
            rs = f["S"].to_3x3()
            for roll in cm.REIN_ROLLS:
                hand = self.me.rein(f, roll)
                for sw in cm.SWIVELS:
                    pc = f["pose"].clone()
                    r = rider._arm(pc, "l", hand, rs, sw)
                    cost = r["wrist_deg"] + 5.0 * max(r["wrist_deg"] - cm.WRIST_SOFT, 0.0) + 60.0 * (r["short_mm"] > 1.0)
                    sh = pc.head("upperarm_l")
                    out.append((roll, sw, hand, cost, pc.head("lowerarm_l") - sh, pc.head("hand_l") - sh, (0.0, 0.0)))
            return out

        states = right_states if side == "r" else left_states
        nodes = [states(f) for f in frames]
        path = open_path(nodes)
        for f, node, j in zip(frames, nodes, path):
            roll, sw, hand, _c, _e, _h, _o = node[j]
            f["rep"][f"arm_{side}"] = rider._arm(f["pose"], side, hand, f["S"].to_3x3(), sw)
            f[f"held_{side}"] = f["pose"].basis()

    ARM_BONES = ("clavicle_l", "upperarm_l", "lowerarm_l", "hand_l", "clavicle_r", "upperarm_r", "lowerarm_r", "hand_r")

    def hanging_arms(self, blk, seated, last_held, side):
        """After a fist lets go (still seated, B): that arm eases from its last hold to hanging limp at his side,
        close to the body, the hand half open."""
        later = [f for f in seated if f["p"] > last_held["p"]]
        if not later:
            return
        half = blend_basis(self.st.digits, self.open_hands, 0.55)
        hang = self.canon(dict(arm_l=((0.1, -0.2, -0.97), (0.04, -0.3, -0.95)),
                               arm_r=((0.1, -0.2, -0.97), (0.04, -0.3, -0.95))), half)
        held = last_held[f"held_{side}"]
        names = [n for n in held if n in self.ARM_BONES or n.startswith(("index", "middle", "ring", "pinky", "thumb"))]
        names = [n for n in names if n.endswith("_" + side)]
        for f in later:
            w = smooth((f["p"] - last_held["p"]) / 2.0)
            basis = f["pose"].basis()
            basis.update(blend_basis({n: held[n] for n in names}, {n: hang[n] for n in names}, w))
            pelvis = f["pose"].m["pelvis"].copy()
            pose = br.Pose(self.sc.rig).fk(basis)
            pose.set("pelvis", pelvis)
            f["rep"][f"arm_{side}"] = {"short_mm": 0.0, "elbow_deg": 0.0, "wrist_deg": 0.0, "hanging": True}
            f["pose"] = pose

    def free_phases(self, blk, frames):
        """Off the horse: the body's local basis eased from the seat's (as it leaves) through the fall's key poses to
        the lying pose; the pelvis's world matrix eased from the seat's, through a sideways tip, to the lying one,
        along an arc."""
        sc, fall = self.sc, FALL[blk]
        leave, land = fall["leave"], fall["land"]
        f0 = frames[leave - 1]
        seat_basis = f0["pose"].basis()
        half = blend_basis(self.st.digits, self.open_hands, 0.55)       # the hands half open once they let go
        if blk == "A":
            air = self.canon(dict(spine=((10, 0), (10, 0), (8, 0)), head=(0, 22),
                                  arm_l=((0.12, -0.35, -0.8), (-0.35, -0.75, 0.45)),
                                  arm_r=((0.12, -0.35, -0.8), (-0.35, -0.75, 0.45)),
                                  leg_l=((0.15, -0.9, 0.12), (0.05, 0.3, -0.95)),
                                  leg_r=((0.15, -0.9, 0.12), (0.05, 0.3, -0.95))), half)
            hit = self.canon(dict(spine=((6, 0), (4, 0), (2, 0)), head=(-20, 18),
                                  arm_l=((0.22, -0.25, -0.85), (-0.15, -0.55, 0.2)),
                                  arm_r=((0.22, -0.25, -0.85), (-0.15, -0.55, 0.2)),
                                  leg_l=((0.1, -0.55, -0.75), (0.02, 0.3, -0.95)),
                                  leg_r=((0.08, -0.35, -0.9), (0.02, 0.2, -0.98))), half)
            lie = self.canon(dict(spine=((2, 0), (0, 0), (0, 0)), head=(-30, 6),
                                  arm_l=((0.25, 0.02, -0.97), (0.05, -0.25, -0.95)),
                                  arm_r=((0.28, 0.05, -0.96), (0.1, -0.35, -0.9)),
                                  leg_l=((0.14, -0.22, -0.96), (0.02, 0.2, -0.98)),
                                  leg_r=((0.06, -0.05, -1.0), (0.0, 0.05, -1.0))), half)
            keys = {leave: seat_basis, leave + 2: air, land: hit, land + 3: lie, PHASES: lie}
        else:
            hang = self.canon(dict(spine=((16, 6), (14, 6), (10, 4)), head=(-20, 40),
                                   arm_l=((0.08, -0.25, -0.96), (0.02, -0.35, -0.94)),
                                   arm_r=((0.06, -0.3, -0.95), (0.0, -0.4, -0.92)),
                                   leg_l=((0.1, -0.7, -0.7), (0.0, 0.15, -0.99)),
                                   leg_r=((0.12, -0.6, -0.8), (0.0, 0.2, -0.98))), half)
            hit = self.canon(dict(spine=((10, 8), (8, 6), (6, 4)), head=(-30, 20),
                                  arm_l=((0.15, -0.2, -0.96), (0.1, -0.35, -0.93)),
                                  arm_r=((0.1, -0.25, -0.96), (0.05, -0.4, -0.91)),
                                  leg_l=((0.1, -0.55, -0.82), (0.0, 0.3, -0.95)),
                                  leg_r=((0.08, -0.45, -0.89), (0.0, 0.25, -0.97))), half)
            lie = self.canon(dict(spine=((3, 3), (0, 2), (0, 0)), head=(28, 4),
                                  arm_l=((0.3, -0.05, -0.95), (0.25, -0.45, -0.86)),
                                  arm_r=((0.22, 0.02, -0.97), (0.05, -0.2, -0.98)),
                                  leg_l=((0.08, -0.06, -1.0), (0.0, 0.06, -1.0)),
                                  leg_r=((0.16, -0.14, -0.98), (0.04, 0.16, -0.99))), half)
            keys = {leave: seat_basis, leave + 2: hang, land: hit, land + 3: lie, PHASES: lie}
        # the lying pelvis: the lying pose laid on its back along the heading, on the ground
        heading = Vector((fall["heading"][0], fall["heading"][1], 0.0)).normalized()
        lie_pose = br.Pose(sc.rig).fk(lie)
        head0 = lie_pose.head("pelvis")
        rot = (Vector((0.0, 1.0, 0.0)).rotation_difference(heading) @ Quaternion(X, math.radians(-90.0))).to_matrix().to_4x4()
        target = Vector((fall["lie_at"][0], fall["lie_at"][1], hc.GROUND_Z + 0.2))

        def laid(dz):
            pz = br.Pose(sc.rig).fk(lie)
            pz.apply("pelvis", Matrix.Translation(target + Vector((0.0, 0.0, dz))) @ rot @ Matrix.Translation(-head0))
            return pz

        bm.apply_rider(sc, laid(0.0))
        p_end = laid(hc.GROUND_Z - self.lowest(self.st.body)).m["pelvis"].copy()
        p_start = f0["pose"].m["pelvis"].copy()
        ts, qs, _ = p_start.decompose()
        te, qe, _ = p_end.decompose()
        t_mid, roll, pitch = fall["tip"]
        qm = (Quaternion(Y, math.radians(roll)) @ Quaternion(X, math.radians(pitch)) @ qs).normalized()
        if qs.dot(qm) < 0.0:
            qm = -qm
        if qm.dot(qe) < 0.0:
            qe = -qe
        ks = sorted(keys)
        for f in frames:
            p = f["p"]
            if p <= leave:
                continue
            a = max(k for k in ks if k <= p)
            b = min(k for k in ks if k >= p)
            basis = keys[a] if a == b else blend_basis(keys[a], keys[b], smooth((p - a) / (b - a)))
            pose = br.Pose(sc.rig).fk(basis)
            t = min(1.0, (p - leave) / (land - leave))
            q = qs.slerp(qm, smooth(t / t_mid)) if t < t_mid else qm.slerp(qe, smooth((t - t_mid) / (1.0 - t_mid)))
            k = p - leave
            if k <= len(fall["exit"]):
                pos = ts + Vector(fall["exit"][k - 1])
            else:
                t0 = len(fall["exit"]) / (land - leave)
                u = (t - t0) / (1.0 - t0)
                a0 = ts + Vector(fall["exit"][-1])
                d = te - a0
                pos = a0 + Vector((d.x, d.y, 0.0)) * (1.0 - (1.0 - u) ** 2) + Vector((0.0, 0.0, d.z)) * u ** 1.6
            pose.set("pelvis", Matrix.Translation(pos) @ q.to_matrix().to_4x4())
            f["pose"], f["rep"], f["seated"] = pose, {}, False
            f["off"] = round(t, 2)

    def push_clear(self, blk, frames):
        """Off the horse the body may not pass through it: per phase the smallest push out to his right (-x; up too
        while in the air) that clears the horse and its caparison (the shell and the skirt as it hangs there); the
        pushes smoothed over time (the largest within two phases, then a Gaussian) so the body drifts out rather
        than jumps; down, he rests on the ground, and in the air he never dips below it."""
        sc, st, fall = self.sc, self.st, FALL[blk]
        free = [f for f in frames if not f.get("seated")]
        trunk = [o for o in st.body if o.name not in ("Male_Peasant_Legs", "Male_Peasant_Feet")]
        need = []
        for f in free:
            self.show_horse(f)
            ht = cc.tree_of([sc.horse_mesh] + st.barding_objects())
            up = fall["up"] if f["p"] < fall["land"] else 0.0
            parts = trunk if f["p"] == fall["leave"] + 1 else st.body
            s = 0.0
            while s < PUSH_MAX:
                bm.apply_rider(sc, shifted(f["pose"], Vector((-s, 0.0, up * s))))
                if cc.crossings(parts, ht) == 0:
                    break
                s += PUSH_STEP
            need.append(s)
        n = len(need)
        peak = [max(need[max(0, i - 2):i + 3]) for i in range(n)]
        w = np.exp(-0.5 * (np.arange(-4, 5) / 1.5) ** 2)
        w /= w.sum()
        sm = [max(float(sum(w[j] * peak[min(max(i + j - 4, 0), n - 1)] for j in range(9))), need[i]) for i in range(n)]
        down = [i for i, f in enumerate(free) if f["p"] >= fall["land"]]
        if down:                                   # down, he stays where he lands: the largest push from there on
            hold = max(sm[i] for i in down)
            for i in down:
                sm[i] = hold
        for f, s in zip(free, sm):
            up = fall["up"] if f["p"] < fall["land"] else 0.0
            f["pose"] = shifted(f["pose"], Vector((-s, 0.0, up * s)))
            bm.apply_rider(sc, f["pose"])
            low = self.lowest(st.body)
            if low < hc.GROUND_Z or f["p"] >= fall["land"]:        # down: resting on the ground
                f["pose"] = shifted(f["pose"], Vector((0.0, 0.0, hc.GROUND_Z - low)))
            f["push"] = round(s, 3)
        self.pushes = {f["p"]: f["push"] for f in free}
        if DEBUG:
            print("## push", blk, [(f["p"], round(a, 2), f["push"]) for f, a in zip(free, need)])

    # ------------------------------------------------------------------------------------------ props
    def props(self, blk, frames):
        sc, st = self.sc, self.st
        grip = cc.MACE_GRIP
        let, go = FALL[blk]["let_go"], FALL[blk]["mace_go"]
        for f in frames:
            f["mace"] = f["pose"].m["hand_r"] @ st.sock_r @ Matrix.Translation((0.0, 0.0, -grip)) if f["p"] <= go else None
        m0, m1 = frames[go - 2]["mace"], frames[go - 1]["mace"]
        v0 = (m1.translation - m0.translation) / DT + FALL[blk]["throw"]
        # the mace comes to rest lying on the ground: the haft level across the ground, the head's flanges on it
        flat_dir = Vector((-0.8, -0.6, 0.0)).normalized() if blk == "A" else Vector((-0.5, -0.85, 0.0)).normalized()
        rest_rot = frame_along((0, 0, 0), flat_dir + Z * 0.06, Z).to_3x3()
        spin_t = (PHASES - go) * DT * 0.45
        for f in frames:
            p = f["p"]
            if p <= go:
                continue
            f["mace"] = drop(m1, v0, (p - go) * DT, spin_to=rest_rot, spin_t=min(spin_t, 0.6), lift_fn=self.mace_floor)
        for f in frames:
            p = f["p"]
            bit_l, bit_r = f["rear"] @ f["hp"]["Head"] @ st.bit[1], f["rear"] @ f["hp"]["Head"] @ st.bit[-1]
            if p <= let:
                fist = f["pose"].m["hand_l"] @ st.sock_l
                f["reins"] = br.rein_path(bit_l, bit_r, fist.translation, fist)
            else:
                hang = (bit_l + bit_r) / 2 + Vector((0.0, 0.0, -0.35))
                hang.z = max(hang.z, hc.GROUND_Z + 0.02)
                f["reins"] = br.rein_path(bit_l, bit_r, hang, Matrix.Identity(4))
            f["arrow"] = None
            if blk == "B":
                c3 = f["pose"].m["spine_03"]
                rest3 = self.pose0.m["spine_03"]
                entry_rest = self.arrow_entry()
                out_rest = Vector(ARROW["out"]).normalized()
                entry = c3 @ (rest3.inverted() @ entry_rest)
                out = (c3.to_3x3() @ (rest3.to_3x3().inverted() @ out_rest)).normalized()
                f["arrow"] = frame_along(entry + out * (ARROW["length"] - ARROW["embed"]), -out)
        # blood: under the horse's chest and under the rider's chest, spreading from POOL_FROM to 24
        last = frames[-1]
        self.show_horse(last)
        chest = last["rear"] @ last["hp"]["Torso3"] @ Vector((0.0, 0.0, 0.0))
        rider_chest = last["pose"].head("spine_03")
        for f in frames:
            s = smooth((f["p"] - POOL_FROM + 1) / (PHASES - POOL_FROM + 1)) if f["p"] >= POOL_FROM else 0.0
            f["pools"] = {"horse": (Vector((chest.x, chest.y, hc.GROUND_Z + 0.0015)), 0.2 + 0.8 * s, s > 0.0),
                          "rider": (Vector((rider_chest.x, rider_chest.y, hc.GROUND_Z + 0.002)), 0.2 + 0.8 * s, s > 0.0)}

    def arrow_entry(self):
        """The arrow's entry on the rest pose: where a ray from the chest bone, moved (right, up), meets the lamellar
        going forward (the Hoplite B2 method), in the rider's armature space at rest."""
        if hasattr(self, "_entry"):
            return self._entry
        bm.apply_rider(self.sc, self.pose0)
        coat = [o for o in self.st.body if o.name in ("Sol_Lamellar_Coat", "Sol_Lamellar_Plates")]
        tree = bm.tree_of(coat or self.st.body)
        chest = self.pose0.head("spine_03")
        right, up = ARROW["entry"]
        start = chest + Vector((right, 0.0, up))
        hit = tree.ray_cast(start + Vector((0.0, -0.6, 0.0)), Vector((0.0, 1.0, 0.0)))
        self._entry = hit[0] if hit[0] is not None else start + Vector((0.0, -0.15, 0.0))
        return self._entry

    def mace_floor(self, m):
        """How far the mace at matrix m would have to rise for its lowest point to rest on the ground."""
        row = np.array(m)[2]
        return max(0.0, hc.GROUND_Z - float((self.mace_pts @ row[:3] + row[3]).min()))

    # ------------------------------------------------------------------------------------------ show
    def show(self, f):
        sc, st = self.sc, self.st
        self.show_horse(f)
        bm.apply_rider(sc, f["pose"])
        st.plume.show(f["pose"].m["Head"])
        st.mace.hide_render = False
        st.lance.hide_render = st.pennant.hide_render = True
        st.mace.matrix_basis = f["mace"]
        st.reins.hide_render = False
        bm.set_reins(st.reins, f["reins"])
        self.arrow.hide_render = f["arrow"] is None
        if f["arrow"] is not None:
            self.arrow.matrix_basis = f["arrow"]
        for k, o in self.pools.items():
            c, s, on = f["pools"][k]
            o.hide_render = not on
            o.matrix_basis = Matrix.Translation(c) @ Matrix.Diagonal((s, s, 1.0, 1.0))
        bpy.context.view_layer.update()

    def objects(self):
        return [self.sc.horse_mesh, self.st.barding, self.st.skirt.obj, self.st.tack, self.st.mace, self.st.reins,
                self.st.plume.obj, self.arrow] + list(self.pools.values()) + self.st.body


def shifted(pose, d):
    """A copy of the pose moved by d (world)."""
    out = pose.clone()
    out.apply("pelvis", Matrix.Translation(d))
    return out


def drop(start, v0, t, spin_to, spin_t, lift_fn):
    """A prop let go at matrix `start` with velocity v0: its matrix t s later, falling under gravity until it rests
    on the ground (lift_fn: how far a matrix would have to rise to rest on it), turning to `spin_to` over spin_t s."""
    tl, ql, _ = start.decompose()
    q = ql.slerp(spin_to.to_quaternion(), smooth(t / spin_t))
    steps = max(1, int(t / 0.005))
    p, v = tl.copy(), Vector(v0)
    for k in range(steps):
        dt = t / steps
        v.z -= GRAVITY * dt
        p = p + v * dt
        m = Matrix.Translation(p) @ q.to_matrix().to_4x4()
        rise = lift_fn(m) if k % 4 == 0 or k == steps - 1 else 0.0
        if rise > 0.0:                              # on the ground: it stops falling and slides to a halt
            p.z += rise
            v = Vector((v.x * 0.3, v.y * 0.3, 0.0))
    m = Matrix.Translation(p) @ q.to_matrix().to_4x4()
    rise = lift_fn(m)
    if rise > 0.0:
        m = Matrix.Translation((0.0, 0.0, rise)) @ m
    return m


def open_path(nodes):
    """The least-cost path through each phase's states (not closed), with the melee's transition costs."""
    n = len(nodes)
    costs = [np.array([s[3] for s in node]) for node in nodes]
    elbows = [np.array([tuple(s[4]) for s in node]) for node in nodes]
    hands = [np.array([tuple(s[5]) for s in node]) for node in nodes]
    rolls = [np.array([s[0] for s in node]) for node in nodes]
    sws = [np.array([s[1] for s in node]) for node in nodes]
    acc, back = costs[0].copy(), []
    for i in range(n - 1):
        j = i + 1
        past = (np.linalg.norm(elbows[j][None] - elbows[i][:, None], axis=2)
                - np.linalg.norm(hands[j][None] - hands[i][:, None], axis=2))
        dr = np.abs((rolls[j][None] - rolls[i][:, None] + 180.0) % 360.0 - 180.0)
        ds = np.abs((sws[j][None] - sws[i][:, None] + 180.0) % 360.0 - 180.0)
        cmv = 100.0 * np.maximum(past, 0.0)
        total = acc[:, None] + cm.KEEP_ROLL * dr + cm.KEEP_SWIVEL * ds + cm.ELBOW_KEEP * cmv + cm.ELBOW_QUAD * cmv * cmv
        back.append(np.argmin(total, axis=0))
        acc = total.min(axis=0) + costs[j]
    path = [int(np.argmin(acc))]
    for bk in reversed(back):
        path.append(int(bk[path[-1]]))
    return list(reversed(path))


# ---------------------------------------------------------------------------------------------- checks

JOINTS = ("pelvis", "spine_03", "Head", "lowerarm_r", "hand_r", "lowerarm_l", "hand_l", "calf_l", "calf_r")


def checks_for(dt, frames):
    sc, st = dt.sc, dt.st
    blk = frames[0]["blk"]
    legs = [o for o in st.body if o.name in ("Male_Peasant_Legs", "Male_Peasant_Feet")]
    rest = [o for o in st.body if o not in legs]
    cross = {"rider_body_horse": [], "rider_legs_horse": [], "mace_horse": [], "mace_rider": [], "arrow_horse": [],
             "arrow_rider_arms": [], "skirt_horse": []}
    lows = {"rider": [], "horse": [], "mace": [], "skirt": [], "plume": []}
    reach = []
    for f in frames:
        dt.show(f)
        ht = cc.tree_of([sc.horse_mesh] + st.barding_objects())          # the horse and its caparison: shell and skirt
        cross["skirt_horse"].append(cc.crossings([st.skirt.obj], cc.tree_of([sc.horse_mesh])))
        for key, n in st.helmet_crossings(st.mace).items():
            cross.setdefault(key, []).append(n)
        cross["rider_body_horse"].append(cc.crossings(rest, ht))
        cross["rider_legs_horse"].append(cc.crossings(legs, ht))
        cross["mace_horse"].append(cc.crossings([st.mace], ht))
        held = f["p"] <= FALL[blk]["mace_go"]
        grip = (f["pose"].m["hand_r"] @ st.sock_r).translation
        cross["mace_rider"].append(cc.crossings([st.mace], bm.tree_away(st.body, grip, 0.12) if held else cc.tree_of(st.body)))
        if f["arrow"] is not None:
            cross["arrow_horse"].append(cc.crossings([dt.arrow], ht))
            arms = [o for o in st.body if o.name in ("Male_Peasant_Arms", "Byzantine_Padded_Sleeve_L", "Byzantine_Padded_Sleeve_R")]
            cross["arrow_rider_arms"].append(cc.crossings([dt.arrow], cc.tree_of(arms)) if arms else 0)
        else:
            cross["arrow_horse"].append(0)
            cross["arrow_rider_arms"].append(0)
        lows["rider"].append(round(dt.lowest(st.body) - hc.GROUND_Z, 3))
        lows["horse"].append(round(dt.lowest([sc.horse_mesh, st.barding]) - hc.GROUND_Z, 3))
        lows["mace"].append(round(dt.lowest([st.mace]) - hc.GROUND_Z, 3))
        lows["skirt"].append(round(dt.lowest([st.skirt.obj]) - hc.GROUND_Z, 3))
        lows["plume"].append(round(dt.lowest([st.plume.obj]) - hc.GROUND_Z, 3))
        # the arms kept in: each hand's distance from the trunk's axis (pelvis to neck)
        a, b = f["pose"].head("pelvis"), f["pose"].head("neck_01")
        reach.append(max(dist_to_segment(f["pose"].head(f"hand_{x}"), a, b) for x in "lr"))
    seat = [f for f in frames if f.get("seated")]
    reps = [f["rep"] for f in seat]
    held = {x: [r[f"arm_{x}"] for r in reps if not r[f"arm_{x}"].get("hanging")] for x in "lr"}
    px = hc.GAME_PPM
    seq = [frames[p - 1] for p in range(1, PHASES + 1)]
    steps = [max((b["pose"].head(n) - a["pose"].head(n)).length for n in JOINTS) * px for a, b in zip(seq, seq[1:])]
    mace_steps = [(b["mace"].translation - a["mace"].translation).length * px for a, b in zip(seq, seq[1:])]
    return {
        "crossings_per_phase": cross,
        "crossings_max_after_leaving_the_saddle": {k: max(v[FALL[blk]["leave"] + 1:]) for k, v in cross.items()},
        "crossings_first_phase_off_the_saddle": {k: v[FALL[blk]["leave"]] for k, v in cross.items()},
        "crossings_max_seated": {k: max(v[:FALL[blk]["leave"]]) for k, v in cross.items()},
        "lowest_above_ground_m_per_phase": lows,
        "lowest_above_ground_m_min": {k: min(v) for k, v in lows.items()},
        "hands_from_trunk_axis_m": [round(v, 2) for v in reach],
        "hands_from_trunk_axis_m_max_off_the_horse": round(max(reach[FALL[blk]["leave"]:]), 2),
        "wrist_deg_max_seated": {x: round(max(a["wrist_deg"] for a in held[x]), 1) for x in "lr"},
        "arms_short_mm_max_seated": {x: round(max(a["short_mm"] for a in held[x]), 1) for x in "lr"},
        "feet_off_treads_mm_max_seated": round(max(r[f"leg_{x}"]["ball_off_mm"] for r in reps for x in "lr"), 1),
        "largest_step_px": {"body_joint": round(max(steps), 1), "mace": round(max(mace_steps), 1)},
        "step_px_per_phase": [round(v, 1) for v in steps],
        "phases": {"leaves_the_saddle_after": FALL[blk]["leave"], "down": FALL[blk]["land"],
                   "mace_let_go_after": FALL[blk]["mace_go"], "reins_let_go_after": FALL[blk]["let_go"],
                   "blood_from": POOL_FROM},
        "pushed_out_of_the_horse_m_max": max(dt.pushes.values()) if dt.pushes else 0.0,
    }


def dist_to_segment(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    return (p - (a + ab * t)).length


# ---------------------------------------------------------------------------------------------- main

TITLE = "Cataphract deaths A (state 111) and B (states 112-116, the arrow), 24 phases each, shared by both families"


def notes(c):
    a, b = c["A"], c["B"]
    return [
        "Carrier: Knight deaths, 24 phases in 8 facings, delay 2 (3 updates per entry): 1-23 once, then 24 held 60 entries "
        "(1.7 s of fall, 4.5 s of corpse). A: slots 1440-1631 (state 111); B: slots 1632-1823 (states 112-116), with the arrow. "
        "Both families die with these frames, so the rider carries the mace (the unit's weapon).",
        "A: the horse is struck and rears (to 22 deg about its hind hooves, 1-9), then goes down onto its right side (the source "
        "Death, Quaternius CC0, mirrored). The rider leans into the rear, flings the mace clear as the horse goes over (8), is "
        "thrown off to the right (9-10), knees drawn up and arms pulled in, and lands on his back beyond the horse's back (16).",
        "B: an arrow strikes his chest (1); he recoils and the mace falls from his hand (1-3), he lets go of the reins and slumps "
        "over the pommel, sagging right (4-7), and slides off the horse's right side, limp, arms hanging close (8-14), onto his "
        "back by its shoulder. The horse shies and collapses onto its left side, away from him (8-19). Arrow: 0.70 m (0.58 m "
        "showing), 18 mm (the Hoplite's B2 shape).",
        f"Blood pools under the horse's chest and the rider spread from phase {POOL_FROM}. The reins fall slack from the bit once "
        "let go.",
        f"Crossings off the horse (triangle pairs, worst phase): rider/horse {a['crossings_max_after_leaving_the_saddle']['rider_body_horse']} / "
        f"{b['crossings_max_after_leaving_the_saddle']['rider_body_horse']}, rider's legs/horse "
        f"{a['crossings_max_after_leaving_the_saddle']['rider_legs_horse']} / {b['crossings_max_after_leaving_the_saddle']['rider_legs_horse']}, "
        f"mace/horse {max(a['crossings_per_phase']['mace_horse'])} / {max(b['crossings_per_phase']['mace_horse'])}, mace/rider "
        f"{max(a['crossings_per_phase']['mace_rider'])} / {max(b['crossings_per_phase']['mace_rider'])}, arrow/horse "
        f"{max(b['crossings_per_phase']['arrow_horse'])}, arrow/arms {max(b['crossings_per_phase']['arrow_rider_arms'])}. "
        f"Lowest above the ground: rider {a['lowest_above_ground_m_min']['rider']} / {b['lowest_above_ground_m_min']['rider']} m, horse "
        f"{a['lowest_above_ground_m_min']['horse']} / {b['lowest_above_ground_m_min']['horse']} m, mace "
        f"{a['lowest_above_ground_m_min']['mace']} / {b['lowest_above_ground_m_min']['mace']} m.",
        f"First phase off the saddle: the legs still touch the barrel as in the seat ({a['crossings_first_phase_off_the_saddle']['rider_legs_horse']} / "
        f"{b['crossings_first_phase_off_the_saddle']['rider_legs_horse']} pairs, against about 600 seated). Arms kept in: off the horse the hands stay within "
        f"{a['hands_from_trunk_axis_m_max_off_the_horse']} / "
        f"{b['hands_from_trunk_axis_m_max_off_the_horse']} m of the trunk's axis. Seated wrists from straight: A "
        f"{a['wrist_deg_max_seated']['r']} (mace) / {a['wrist_deg_max_seated']['l']} (reins) deg, B {b['wrist_deg_max_seated']['r']} / "
        f"{b['wrist_deg_max_seated']['l']} deg. Largest move per phase at 57.37 px/m: body joint {a['largest_step_px']['body_joint']} / "
        f"{b['largest_step_px']['body_joint']} px.",
        f"Helmet and plume (triangle pairs, worst phase, A / B): mace/helmet {max(a['crossings_per_phase']['weapon_helmet'])} / "
        f"{max(b['crossings_per_phase']['weapon_helmet'])}, hands/helmet {max(a['crossings_per_phase']['hands_helmet'])} / "
        f"{max(b['crossings_per_phase']['hands_helmet'])}, head through the helmet {max(a['crossings_per_phase']['head_helmet'])} / "
        f"{max(b['crossings_per_phase']['head_helmet'])}, plume/rider, helmet and mace "
        f"{max(a['crossings_per_phase']['plume_rider_weapon'])} / {max(b['crossings_per_phase']['plume_rider_weapon'])}; the "
        f"aventail presses the coat and the shoulders ({max(a['crossings_per_phase']['helmet_torso'])} / "
        f"{max(b['crossings_per_phase']['helmet_torso'])}). The plume hangs from the finial as the head carries it (lowest "
        f"{a['lowest_above_ground_m_min']['plume']} / {b['lowest_above_ground_m_min']['plume']} m above the ground).",
        f"The caparison's skirt hangs still from the horse in each phase, out of its skin and above the ground (lowest "
        f"{a['lowest_above_ground_m_min']['skirt']} / {b['lowest_above_ground_m_min']['skirt']} m); a panel the skin would push out "
        f"past {round(math.degrees(SKIRT_NEED_MAX))} deg (a foreleg raised in the rear, the neck over the chest once the horse is "
        f"down) just hangs, into the horse where it lies on it: skirt/horse up to {max(a['crossings_per_phase']['skirt_horse'])} / "
        f"{max(b['crossings_per_phase']['skirt_horse'])} pairs, hidden in the body. Kit: sheffrator's face-mask helmet with its "
        "plume (here in the team colour of the game's palette 1), the author's ornate mace.",
        "Movie timing: death A's table once, then death B's; one frame per update at 40 per second."]


def main():
    t0 = time.time()
    dt = Deaths()
    sc = dt.sc
    blocks_ = [b for b in os.environ.get("CAT_BLOCKS", "AB")]
    frames, checks = [], {}
    for blk in blocks_:
        fr = dt.build(blk)
        print(f"## built {blk} in {time.time() - t0:.1f} s")
        checks[blk] = checks_for(dt, fr)
        c = checks[blk]
        print("## checks", blk, {k: v for k, v in c.items() if not k.endswith("per_phase")})
        print("## crossings", blk, c["crossings_per_phase"])
        print("## lows", blk, c["lowest_above_ground_m_per_phase"])
        print("## steps", blk, c["step_px_per_phase"])
        frames += fr
    if NORENDER:
        print("## done (no renders)", round(time.time() - t0, 1), "s")
        return
    blocks = []
    for n, blk in enumerate(blocks_):
        base = n * PHASES
        for half in (0, 1):
            sel = list(range(base + 12 * half, base + 12 * half + 12))
            b = hc.render_views(STATE, len(sel), lambda i, sel=sel: dt.show(frames[sel[i]]), dt.objects,
                                [str(frames[i]["p"]) for i in sel], tag=f"{blk}_{half}", turntable=sc.tt,
                                ppm={"3q": float(os.environ["CAT_PPM3Q"])} if LAB and "CAT_PPM3Q" in os.environ else None)
            b["heading"] = (f"death {blk}, slots {BLOCKS[blk]['slots']} (state {BLOCKS[blk]['states']}): phases "
                            f"{12 * half + 1}-{12 * half + 12}")
            blocks.append(b)
    seq = []
    for n, blk in enumerate(blocks_):
        seq += [(n * PHASES + p - 1, DELAY) for p in TABLE]
    movie = None if LAB else hc.render_mp4(STATE, len(frames), lambda i: dt.show(frames[i]), dt.objects, seq, STATE,
                                           turntable=sc.tt)
    hc.write_sheet_manifest(STATE, blocks, TITLE, notes(checks) if len(blocks_) == 2 else [], movie, per_row=12)
    if not LAB and len(blocks_) == 2:
        hc.write_json(DATA / "deaths.json", {"carrier": {b: dict(BLOCKS[b], table="1-23 once, 24 held 60 entries",
                                                                  updates_per_entry=DELAY) for b in BLOCKS},
                                              "arrow": ARROW, "blood": BLOOD, "checks": checks})
    print("## done", round(time.time() - t0, 1), "s")


if __name__ == "__main__":
    main()
