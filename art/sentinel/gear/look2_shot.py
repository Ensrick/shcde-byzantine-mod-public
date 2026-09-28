"""Look 2 (SENTINEL_LOOK=2, for the author's review; the in-game atlas keeps look 1 until the author's OK): the shot's
full draw anchored at his jaw, the draw hand touching it and not inside it, the arm clear of his head, his helmet and
its leather skirt.

The lead (2026-09-27): "fix the full-draw pose under look 2 ... at full draw the string hand anchors at the jaw or
cheek, touching and not inside, with the forearm clear of the head and the leather skirt. The thumb and fingers stay
outside the face. Keep Sol's timing, and the draw and release phases, so the arrow spawn lines up."

In the shot as built (b3/build_shot.py) the fist closes on ANCHOR_REST, 4.5 cm off his right cheek at the height of
his nose, and the elbow rises to it: the forearm runs across the back of his head, and the hand and thumb go into his
face (up to 398 triangle pairs with the arm and 836 with its sleeve, in both looks). Here, at render time, with
build_shot's phases and tables unchanged (the loose, and so the arrow's leaving, keep their timing):
- build_shot's anchor is ANCHOR, a point under the right of his jaw in the head frame (faolan_helmet.HF), found by
  draw_anchor.py and kept in data/draw_anchor.json: the draw hand touches his jaw there. The arrow's line and the
  bow come down with it, so the arrow stays level and the bow arm reaches it at shoulder height; the bow keeps Sol's
  cant at full draw (FULL_CANTS);
- the loose's and follow-through's hand go out past the skirt (RELEASE);
- both arms are solved over the sequence as before (build_shot.solve_arms), the draw arm also paying for its skin
  coming near his head, helmet and skirt (arm_cost): the draw arm's skin (the arms mesh, its sleeve and the body's
  shoulder, skinned here from the solve's bones as Blender skins them; every point of the hand, the rest sampled)
  keeps CLEAR["arm"] off his face and CLEAR["gear"] off the helmet and skirt; its hand touches his face
  (CLEAR["hand"]) and does not go into it. His face, helmet and skirt for each phase are taken with his arms where
  the solve without this cost puts them (the skirt's foot moves with his shoulders), so a first solve without it is
  run for them.

  build_shot.py applies this when SENTINEL_LOOK=2 (patch(Sentinel)).
"""

import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import faolan_helmet as fh  # noqa: E402

ANCHOR_FILE = HERE / "data" / "draw_anchor.json"
CLEAR = {"arm": 0.006, "gear": 0.005, "hand": 0.001}   # m: the arm's skin off his face, the hand's (touching it,
#                                                        not in it), both off the helmet and skirt
WEIGHT = 20.0                                # cost per mm short of that, or into his face (the solve's are degrees)
FACE = ("CC0_Head_Only", "CC0_Eyes", "CC0_Eyebrows")
# an arm's skin: the arms mesh's arm, its padded sleeve (Blender skins it preserving volume; its 3 mm quilt thickness
# is added to its clearance) and the body mesh's shoulder; SKIN_POINTS of them, spread over it ({side}: r or l)
SKIN = (("Male_Peasant_Arms", "linear", 0.0), ("Byzantine_Padded_Sleeve_{S}", "dual", 0.0015),
        ("Male_Peasant_Body", "linear", 0.0))
SKIN_POINTS = 220
_STATE = {"anchor": None, "skin": {}}


def anchor_hf():
    """ANCHOR: where the draw fist's grip socket closes at full draw, in the head frame (m)."""
    if _STATE["anchor"] is None:
        _STATE["anchor"] = Vector(json.loads(ANCHOR_FILE.read_text(encoding="utf-8"))["anchor_hf_m"])
    return _STATE["anchor"]


def set_anchor(p):
    """ANCHOR for this process only (draw_anchor.py's search)."""
    _STATE["anchor"] = Vector(p)


def anchor(self, pose):
    """build_shot's anchor for look 2: ANCHOR in armature space for a pose (it moves with his head)."""
    return pose.m["Head"] @ fh.HF @ anchor_hf()


def _mesh(obj, Winv):
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    me.calc_loop_triangles()
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    M = np.array(Winv @ ev.matrix_world)
    co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    tr = np.empty(len(me.loop_triangles) * 3, dtype=np.int64)
    me.loop_triangles.foreach_get("vertices", tr)
    ev.to_mesh_clear()
    return co, tr.reshape(-1, 3)


def obstacles(sen, pose):
    """His face, the helmet and the skirt with the rig in `pose`, as BVH trees in armature space."""
    sen.apply(pose)
    return obstacles_now(sen.rig)


def obstacles_now(rig):
    """His face, the helmet and the skirt as the rig is posed now, as BVH trees in armature space."""
    Winv = rig.matrix_world.inverted()
    out = {}
    for key, names in (("face", FACE), ("helmet", (fh.NAME,)), ("skirt", (fh.SKIRT_NAME,))):
        cos, trs, off = [], [], 0
        for n in names:
            o = bpy.data.objects.get(n)
            if o is None:
                continue
            co, tr = _mesh(o, Winv)
            cos.append(co)
            trs.append(tr + off)
            off += len(co)
        out[key] = BVHTree.FromPolygons(np.vstack(cos).tolist(), np.vstack(trs).tolist(), all_triangles=True) if cos else None
    return out


# --------------------------------------------------------------------------- an arm's skin, skinned here

def skin(rig, pose, side="r"):
    """An arm's skin points: their rest places (armature space), bone weights and skinning, and which are the hand's;
    made once per side."""
    if side not in _STATE["skin"]:
        Winv = rig.matrix_world.inverted()
        chain = set(pose.subtree(f"upperarm_{side}"))
        hand = set(pose.subtree(f"hand_{side}"))
        bones = [b.name for b in rig.data.bones if b.use_deform]
        col = {b: i for i, b in enumerate(bones)}
        rows, pts, mode, pad, is_hand = [], [], [], [], []
        for name, how, extra in SKIN:
            o = bpy.data.objects[name.format(S=side.upper())]
            names = {g.index: g.name for g in o.vertex_groups}
            M = np.array(Winv @ o.matrix_world)
            for v in o.data.vertices:
                w = {names[g.group]: g.weight for g in v.groups if g.weight > 1e-5 and names[g.group] in col}
                if not w:
                    continue
                top = max(w, key=w.get)
                if top not in chain:
                    continue
                tot = sum(w.values())
                row = np.zeros(len(bones))
                for b, x in w.items():
                    row[col[b]] = x / tot
                rows.append(row)
                pts.append(M[:3, :3] @ np.array(v.co) + M[:3, 3])
                mode.append(how == "dual")
                pad.append(extra)
                is_hand.append(top in hand)
        pts = np.array(pts)
        # every point of the hand (its thumb and fingers are what reach his face), and SKIN_POINTS of the rest
        # spread over it (farthest-point sampling)
        hand_i = [i for i, h in enumerate(is_hand) if h]
        rest_i = np.array([i for i, h in enumerate(is_hand) if not h])
        pick_r = [0]
        d = np.linalg.norm(pts[rest_i] - pts[rest_i[0]], axis=1)
        while len(pick_r) < min(SKIN_POINTS, len(rest_i)):
            j = int(np.argmax(d))
            pick_r.append(j)
            d = np.minimum(d, np.linalg.norm(pts[rest_i] - pts[rest_i[j]], axis=1))
        pick = hand_i + [int(rest_i[j]) for j in pick_r]
        W = np.array(rows)[pick]
        used = np.nonzero(W.sum(axis=0) > 0)[0]
        rest_inv = np.array([np.array(rig.data.bones[bones[i]].matrix_local.inverted()) for i in used])
        _STATE["skin"][side] = {"rest": pts[pick], "w": W[:, used], "bones": [bones[i] for i in used],
                                "rest_inv": rest_inv, "dual": np.array(mode)[pick], "pad": np.array(pad)[pick],
                                "hand": np.array(is_hand)[pick]}
    return _STATE["skin"][side]


def _dual(m):
    """A rigid 4x4 as a unit dual quaternion (real, dual), w first."""
    from mathutils import Matrix
    q = Matrix(m.tolist()).to_quaternion()
    t = m[:3, 3]
    r = np.array([q.w, q.x, q.y, q.z])
    tq = np.array([0.0, t[0], t[1], t[2]])
    return r, 0.5 * _qmul(tq, r)


def _qmul(a, b):
    w1, x1, y1, z1 = a
    w2, x2, y2, z2 = b
    return np.array([w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
                     w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2])


def posed_skin(sk, pc):
    """The skin points in pose `pc` (armature space): linear blend, or dual quaternions where Blender preserves
    volume."""
    T = np.array([np.array(pc.m[b]) for b in sk["bones"]]) @ sk["rest_inv"]            # bone deforms
    p = np.c_[sk["rest"], np.ones(len(sk["rest"]))]
    lin = np.einsum("vb,bij,vj->vi", sk["w"], T, p)[:, :3]
    if sk["dual"].any():
        dq = [_dual(t) for t in T]
        R = np.array([d[0] for d in dq])
        D = np.array([d[1] for d in dq])
        for i in np.nonzero(sk["dual"])[0]:
            w = sk["w"][i]
            ref = R[np.argmax(w)]
            s = np.where((R @ ref) < 0.0, -1.0, 1.0)
            r = (w * s) @ R
            d = (w * s) @ D
            n = np.linalg.norm(r)
            r, d = r / n, d / n
            v = np.array([0.0, *sk["rest"][i]])
            conj = r * np.array([1.0, -1.0, -1.0, -1.0])
            rot = _qmul(_qmul(r, v), conj)[1:]
            t = 2.0 * _qmul(d, conj)[1:]
            lin[i] = rot + t
    return lin


def skin_cost(sk, pts, ob, hand_may_touch=True):
    """WEIGHT per mm of the skin points `pts` short of CLEAR off his face (CLEAR["arm"]; the hand's, when
    `hand_may_touch`, CLEAR["hand"]: touching, not in it), the helmet and the skirt (CLEAR["gear"]); into his face
    counts from its surface."""
    cost = 0.0
    for p, is_hand, pad in zip(pts, sk["hand"], sk["pad"]):
        v = Vector(p)
        if ob["face"] is not None:
            reach = (CLEAR["hand"] if (is_hand and hand_may_touch) else CLEAR["arm"]) + pad
            hit = ob["face"].find_nearest(v, 0.06)
            if hit[0] is not None:
                if (v - hit[0]).dot(hit[1]) < 0.0:
                    cost += WEIGHT * (hit[3] + reach + 0.001) * 1000.0
                elif hit[3] < reach:
                    cost += WEIGHT * (reach - hit[3]) * 1000.0
        for key in ("helmet", "skirt"):
            if ob[key] is None:
                continue
            reach = CLEAR["gear"] + pad
            hit = ob[key].find_nearest(v, reach)
            if hit[0] is not None:
                cost += WEIGHT * (reach - hit[3]) * 1000.0
    return cost


def arm_cost(self, side, body_pose, pc, hand):
    """What the draw arm pays for its skin coming near his face, helmet and skirt (skin_cost). The bow arm pays
    nothing, nor any arm in the first solve."""
    if side != "r" or getattr(self, "_look2_plain", False):
        return 0.0
    ob = getattr(body_pose, "_look2_obstacles", None)
    if ob is None:
        return 0.0
    fist = (pc.m["hand_r"] @ self.sock_r).translation
    if ob["face"] is None or ob["face"].find_nearest(fist, 0.35)[0] is None:
        return 0.0
    sk = skin(self.rig, body_pose, "r")
    return skin_cost(sk, posed_skin(sk, pc), ob)


# the loose (release 6) and follow-through (release 7): the draw hand from ANCHOR back along the arrow, out to his
# right and up (m), out past the skirt rather than back along his neck into it as build_shot's (0.11 back, 0.03 out)
RELEASE = {"release": (0.06, 0.10, 0.0), "follow": (0.10, 0.14, -0.04)}
# the bow's cant at full draw, as the grip search finds it for Sol's anchor (build_shot.FULL_CANTS searches 0-30):
# with the bow brought down to the jaw's line the search would stand it upright (cant 0), and round an upright string
# the draw fist only clears his jaw with its wrist bent 50 deg (draw_anchor.py, refine)
FULL_CANTS = (20.0,)


def patch(cls):
    """build_shot.Sentinel for look 2: anchored at ANCHOR, the loose's hand out past the skirt (RELEASE), the draw
    arm paying arm_cost. solve_arms runs once without it, for his face, helmet and skirt per phase with his arms
    placed, then with it."""
    plain = cls.solve_arms
    plain_point = cls.right_point

    def right_point(self, pose, spec, pitch, bow, prm):
        point, z = plain_point(self, pose, spec, pitch, bow, prm)
        mode = spec["right"][0]
        if mode in RELEASE:
            d = bow.to_3x3().col[1].normalized()
            up = Vector((0.0, 0.0, 1.0))
            back, out, lift = RELEASE[mode]
            point = self.anchor(pose) - d * back + d.cross(up).normalized() * out + up * lift
        return point, z

    def solve_arms(self, phases, poses, prm):
        self._look2_plain = True
        try:
            first = [p.clone() for p in poses]
            plain(self, phases, first, prm)
        finally:
            self._look2_plain = False
        for pose, placed in zip(poses, first):
            pose._look2_obstacles = obstacles(self, placed)
        return plain(self, phases, poses, prm)

    cls.anchor = anchor
    cls.right_point = right_point
    cls.arm_cost = arm_cost
    cls.solve_arms = solve_arms
    sys.modules[cls.__module__].FULL_CANTS = FULL_CANTS
    return cls
