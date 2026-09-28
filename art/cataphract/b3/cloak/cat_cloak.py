"""The Cataphract's team-coloured cloak (the author, 2026-09-27: "Can we give the cataphract a team colored cloak?").
Opt-in: cat_common, the builders and the atlas's unit module are unchanged; unit_cataphract_cloak.py (this folder)
adds the cloak to their frames.

A chlamys: a rectangle of wool pinned by a gold brooch at the right shoulder, so the weapon arm stays free. It hangs
from the shoulders down the back and falls over the saddle's cantle onto the horse's croup, 1.17 m long and 1 m
wide at the hem. It is all team colour, like the plume and the pennon: its material and object carry
team_colour = 1, it renders neutral (albedo 0.67) for the atlas's colour pass, and the mask pass marks it red. The
brooch is metal at the metal standard (metallic 0.9, roughness 0.3).

Cloth, semi-rigid like the barding's skirt: ROWS x COLS nodes, the top row pinned along the shoulders (each pin
rides the chest or its collarbone, as the skin would). Position-based dynamics: Verlet steps with gravity and
damping; distance constraints along the rows and the columns (it does not stretch), across the diagonals (shear)
and over every second node (bending stiffness); friction where it rests. Colliders, measured at every sample of a
state: the rider's back and shoulders as depth fields seen from behind and from above, carried by his chest; the
horse, its barding (shell and skirt), the saddle and the rider's legs as a height field seen from above, carried by
the horse's back; the ground; the weapon and the plume as capsules, and in a death the helmet. With the shield
(cat_shield.py) the board is a collider too: its outline in its plane and the depth from its boss to its straps, a
node inside that (with PLATE_CLEAR round it) goes out the nearest way, in front of it, behind it or past its rim, so
the cloak's left edge drapes behind or over it. A spring holds the cloth near its drape at rest as the body carries it
(SHAPE_HZ). Loops (walk, gallop, idle, melee) run LOOP_CYCLES times round and keep the last, so they join (as the
barding's panels); a death runs in order from a settled start, so the cloak falls with him.
"""

import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
B3 = HERE.parent
if str(B3) not in sys.path:
    sys.path.insert(0, str(B3))
import cat_common as cc  # noqa: E402

br, bm, hc = cc.br, cc.bm, cc.hc

# the cloth
ROWS, COLS = 19, 15
SEG = 0.065                     # m between rows: 1.17 m from the shoulders to the hem
HEM_SPAN = 1.0                  # m across the hem (the top row is the neckline, about 0.52 m round the shoulders)
THICK = 0.008                   # the wool's thickness (a solidify modifier)
CLEAR = 0.02                    # m: the cloth's middle stays this far off every surface (its faces sag between nodes)
PLATE_CLEAR = 0.04              # m: off the shield's board, faces and rim: a face from a node behind it to one past
                                # its rim then clears the corner between them
NECK_OFF = 0.02                 # m: the pins off the coat
STIFF = {"stretch": 1.0, "shear": 0.7, "bend": 0.08}
ITER, OMEGA = 8, 1.0            # constraint passes per step; Jacobi relaxation
DAMP = 10.0                     # 1/s: air damping (a heavy wool)
# semi-rigid, as the barding's panels: a spring (this frequency) pulls every node toward its drape at rest as the
# body carries it, the part on the rider's back by his chest, the part on the croup by the horse's back; gravity and
# the motion make it lag and sway about that. In a death he leaves the horse: no spring, the cloth falls with him
SHAPE_HZ = {"both": 2.0, "rider": 0.0}
REST_SETTLE_S = 3.0             # the drape at rest settles this long
FRICTION = 25.0                 # 1/s: a resting node loses its speed at this rate
GRAVITY = np.array([0.0, 0.0, -9.81])
LOOP_CYCLES, STEPS_PER_S = 12, 480
SETTLE_S = 1.5                  # a still settle at the first sample before a loop or a sequence
# the fields (reference space, m): the rider's back seen from behind over (x, z), his shoulders from above over (x, y),
# both carried by his chest; the horse, its barding, the saddle and his legs from above over (x, y), carried by the
# horse's back. Grid, ray start, the dilation (a max over this many cells either way, so a face between two nodes
# clears a ridge under it) and the band (a node further inside than this is under an overhang, not in the surface)
FIELDS = {"back": {"grid": ((-0.5, 0.5), (1.25, 2.30), 0.025), "axes": (0, 2, 1), "far": 1.2, "grow": 1, "band": 0.08},
          "shoulders": {"grid": ((-0.40, 0.40), (-0.45, 0.05), 0.025), "axes": (0, 1, 2), "far": 3.0, "grow": 1,
                        "band": 0.04},
          "top": {"grid": ((-0.7, 0.7), (-0.45, 1.15), 0.025), "axes": (0, 1, 2), "far": 3.0, "grow": 2, "band": 0.08}}
ANCHOR = (-0.3107, 2.1097)      # m: his neck (neck_01's head, y and z) seated on the Quaternius saddle, where the pins'
                                # key points and the fields' grids were measured
LEG_PARTS = ("Male_Peasant_Legs", "Male_Peasant_Feet")
HEAD_PARTS = cc.HEAD_PARTS
BROOCH = {"radius": 0.032, "depth": 0.012, "rgb": (0.83, 0.60, 0.22), "metallic": 0.9, "roughness": 0.3}
WOOL_ROUGHNESS = 0.85
SHAFT_R = 0.05                  # m: a shaft's capsule for the cloth (a pole it drapes over, wider than the 18-22 mm
                                # shaft so no face between two nodes cuts it)


def _frame_fit(mats, loop):
    """A drive over the samples: f(t) -> 4x4, t in cycles (loop: a periodic fit) or in samples (a sequence:
    piecewise linear), its rotation made orthonormal again."""
    arr = np.array([np.array(m) for m in mats], dtype=float)
    if loop:
        fit = cc.cycle_fit(arr)
    else:
        def fit(t, order=0):
            k = min(max(t, 0.0), len(arr) - 1.0)
            i = min(int(k), len(arr) - 2) if len(arr) > 1 else 0
            w = k - i
            return arr[i] * (1.0 - w) + arr[min(i + 1, len(arr) - 1)] * w

    def at(t):
        m = np.array(fit(t))
        x, y = m[:3, 0], m[:3, 1]
        x = x / np.linalg.norm(x)
        y = y - x * (x @ y)
        y = y / np.linalg.norm(y)
        m[:3, 0], m[:3, 1], m[:3, 2] = x, y, np.cross(x, y)
        return m
    return at


def _points_fit(pts, loop):
    arr = np.array(pts, dtype=float)
    if loop:
        fit = cc.cycle_fit(arr)
        return lambda t: np.array(fit(t))

    def at(t):
        k = min(max(t, 0.0), len(arr) - 1.0)
        i = min(int(k), len(arr) - 2) if len(arr) > 1 else 0
        w = k - i
        return arr[i] * (1.0 - w) + arr[min(i + 1, len(arr) - 1)] * w
    return at


def _tree(objs):
    co, tr, off = [], [], 0
    for o in objs:
        c, t = hc.ac.world_mesh(o)
        if not len(c):
            continue
        co.append(c)
        tr.append(t + off)
        off += len(c)
    return BVHTree.FromPolygons(np.vstack(co).tolist(), np.vstack(tr).tolist(), all_triangles=True)


def _lookup(grid, g0, h, a, b):
    """Grid values at points (a, b): bilinear where the four corners are known; NaN outside the grid and in a cell at
    a silhouette's edge (a corner found nothing), so no node is snapped across the edge."""
    na, nb = grid.shape
    fa, fb = (a - g0[0]) / h, (b - g0[1]) / h
    ia, ib = np.floor(fa).astype(int), np.floor(fb).astype(int)
    inside = (ia >= 0) & (ib >= 0) & (ia < na - 1) & (ib < nb - 1)
    out = np.full(len(a), np.nan)
    if not inside.any():
        return out
    ia, ib, fa, fb = ia[inside], ib[inside], fa[inside], fb[inside]
    ta, tb = fa - ia, fb - ib
    v00, v10, v01, v11 = grid[ia, ib], grid[ia + 1, ib], grid[ia, ib + 1], grid[ia + 1, ib + 1]
    bil = (1 - ta) * (1 - tb) * v00 + ta * (1 - tb) * v10 + (1 - ta) * tb * v01 + ta * tb * v11
    out[inside] = bil                                  # (NaN wherever a corner is NaN)
    return out


class Cloak:
    """The cloak on a cat_common.Stage: its mesh and brooch (parented to the review turntable, so every facing
    carries them; vertex positions in the turntable's space), its pins, its colliders and its simulations."""

    def __init__(self, st, shield=None):
        self.st, self.sc = st, st.sc
        sc = self.sc
        self.shield = shield
        if shield is not None:                             # the board's outline: each edge's outward normal and offset
            P = np.asarray(shield.outline, dtype=float)
            E = np.roll(P, -1, axis=0) - P
            nrm = np.stack([E[:, 1], -E[:, 0]], axis=1)
            nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
            self.edge_n, self.edge_d = nrm, (nrm * P).sum(axis=1)
        # the flat cloth: a trapezoid, the neckline at the top, HEM_SPAN at the bottom
        self.n = ROWS * COLS
        self.idx = np.arange(self.n).reshape(ROWS, COLS)
        # the pins, from the rider's seated pose (family A's carry on the saddle at rest)
        spin, rear = sc.tt.rotation_euler.z, sc.horse_tt.matrix_basis.copy()
        sc.tt.rotation_euler.z = 0.0
        sc.horse_tt.matrix_basis = Matrix.Identity(4)
        self.ref, _rep, _w = st.carry(st.s0, 0.0, "A")
        bm.apply_rider(sc, self.ref)
        bpy.context.view_layer.update()
        # the neckline's key points and the rider's fields were measured with him on the Quaternius saddle (ANCHOR):
        # on another horse (the Kenchoo sits him 75 mm lower) they move with his neck
        neck = self.ref.head("neck_01")
        self.shift = (neck.y - ANCHOR[0], neck.z - ANCHOR[1])
        self.fields = dict(FIELDS)
        for key, axis in (("back", 1), ("shoulders", 1)):
            grid = list(FIELDS[key]["grid"])
            lo, hi = grid[axis]
            s = self.shift[1] if key == "back" else self.shift[0]
            grid[axis] = (lo + s, hi + s)
            self.fields[key] = dict(FIELDS[key], grid=tuple(grid))
        self._pins()
        self._layout()
        self._helmet_capsule()
        if shield is not None:                             # the drape at rest with the shield's rein fist (the same
            self.ref = shield.ref                          # chest, collarbones and head: the pins ride as they did)
        # the horse's back at rest, for the height field's frame
        sc.horse_rest()
        bpy.context.view_layer.update()
        self.horse_ref = np.array(sc.horse.matrix_world @ sc.horse.pose.bones["Torso2"].matrix)
        # the drape at rest: settled under gravity on the rider and the horse at rest; the shape the cloth sways about
        self.rest_back = None
        st.show("Idle", 0.0, self.ref, st.props(self.ref, st.horse_pose("Idle", 0.0), st.s0, "A", None))
        plate = None
        if shield is not None:
            plate = shield.matrix(self.ref, st.s0)
            shield.show(plate)
        bpy.context.view_layer.update()
        s = self.sample(self.ref, None, plate=plate)
        X = self.simulate([s], 0.1, loop=False, settle=REST_SETTLE_S)[0][0]
        ib, ih = np.linalg.inv(s["d_back"]), np.linalg.inv(s["d_horse"])
        self.rest_back = X @ ib[:3, :3].T + ib[:3, 3]
        self.rest_horse = X @ ih[:3, :3].T + ih[:3, 3]
        u = np.clip((0.10 - X[:, 1]) / 0.20, 0.0, 1.0)
        self.rest_w = u * u * (3.0 - 2.0 * u)              # 1 on his back, 0 on the croup (y along the horse)
        self.X_rest = X
        sc.tt.rotation_euler.z = spin
        sc.horse_tt.matrix_basis = rear
        self._build()
        self.tint(None)

    # ------------------------------------------------------------------------------------------ the pins
    def _pins(self):
        """COLS pins along the neckline: from the brooch on the front of the right shoulder, over the right shoulder,
        across the upper back under the aventail's hem, to the top of the left shoulder; each on its bones."""
        sc, ref = self.sc, self.ref
        torso = [o for o in self.st.body if o.name not in HEAD_PARTS and o.name not in LEG_PARTS
                 and o.name != "Cataphract_Helmet"]
        tree = _tree(torso)

        dy, dz = self.shift

        def down(x, y):
            hit, nrm, _i, _d = tree.ray_cast(Vector((x, y + dy, 3.0)), Vector((0.0, 0.0, -1.0)))
            return hit + nrm * NECK_OFF, nrm

        def back(x, z):
            hit, nrm, _i, _d = tree.ray_cast(Vector((x, 1.5, z + dz)), Vector((0.0, -1.0, 0.0)))
            return hit + nrm * NECK_OFF, nrm
        keys = [down(-0.195, -0.25), back(-0.16, 2.07), back(-0.085, 2.04), back(0.0, 2.04), back(0.085, 2.04),
                back(0.16, 2.07), down(0.195, -0.25)]
        pts = np.array([list(p) for p, _n in keys])
        seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
        s = np.concatenate([[0.0], np.cumsum(seg)])
        want = np.linspace(0.0, s[-1], COLS)
        pins = np.array([[np.interp(w, s, pts[:, k]) for k in range(3)] for w in want])
        # between the key points the neckline's chords cut the round of the shoulders: each pin NECK_OFF off the
        # nearest surface
        for _ in range(3):
            for i, p in enumerate(pins):
                loc, nrm, _i, _d = tree.find_nearest(Vector(p))
                if loc is not None and (Vector(p) - loc).dot(nrm) < NECK_OFF:
                    pins[i] = list(loc + nrm * NECK_OFF)
        self.neck_len = float(s[-1])
        self.brooch_normal = Vector(keys[0][1]).normalized()
        self.pin_bones = []
        mats = {b: ref.m[b] for b in ("spine_03", "clavicle_l", "clavicle_r")}
        for p in pins:
            side = "clavicle_l" if p[0] > 0 else "clavicle_r"
            t = min(max((abs(p[0]) - 0.06) / 0.10, 0.0), 1.0)
            w = t * t * (3.0 - 2.0 * t)
            ws = [(b, v) for b, v in (("spine_03", 1.0 - w), (side, w)) if v > 1e-6]
            self.pin_bones.append([(b, v, mats[b].inverted() @ Vector(p)) for b, v in ws])
        cr = mats["clavicle_r"].inverted()
        self.brooch_local = (cr @ Vector(pins[0]), cr.to_3x3() @ self.brooch_normal)
        self.pins_ref = pins

    def _helmet_capsule(self):
        """The helmet as a capsule in the Head bone's frame (the rider at his reference pose): along the head's axis
        through the bowl's centre, from the aventail's hem to below the finial, its radius the helmet's (95th
        percentile) off that axis."""
        head = self.ref.m["Head"]
        co, _t = hc.ac.world_mesh(self.st.helmet)
        inv = np.array(head.inverted())
        loc = co @ inv[:3, :3].T + inv[:3, 3]
        y0, y1 = float(loc[:, 1].min()), float(loc[:, 1].max())
        cut = y0 + 0.85 * (y1 - y0)                        # the finial left out
        body = loc[loc[:, 1] < cut]
        cx, cz = float(body[:, 0].mean()), float(body[:, 2].mean())
        r = float(np.percentile(np.hypot(body[:, 0] - cx, body[:, 2] - cz), 95))
        self.helmet_cap = (Vector((cx, y0 + 0.5 * r, cz)), Vector((cx, cut, cz)), r)

    def pins(self, pose):
        """The pins' positions (COLS, 3) for a rider pose (armature space: the turntable's)."""
        return np.array([list(sum(((pose.m[b] @ loc) * w for b, w, loc in bones), Vector()))
                         for bones in self.pin_bones])

    def _layout(self):
        """The cloth laid flat: node (r, c) in a trapezoid, the rows SEG apart; every rest length from it."""
        top = self.neck_len
        span = np.array([top + (HEM_SPAN - top) * r / (ROWS - 1) for r in range(ROWS)])
        flat = np.zeros((ROWS, COLS, 2))
        for r in range(ROWS):
            flat[r, :, 0] = (np.arange(COLS) - (COLS - 1) / 2.0) * span[r] / (COLS - 1)
            flat[r, :, 1] = -r * SEG
        self.flat = flat.reshape(-1, 2)
        pairs = []
        idx = self.idx
        for r in range(ROWS):
            for c in range(COLS):
                if c + 1 < COLS:
                    pairs.append((idx[r, c], idx[r, c + 1], "stretch"))
                if r + 1 < ROWS:
                    pairs.append((idx[r, c], idx[r + 1, c], "stretch"))
                if r + 1 < ROWS and c + 1 < COLS:
                    pairs.append((idx[r, c], idx[r + 1, c + 1], "shear"))
                    pairs.append((idx[r, c + 1], idx[r + 1, c], "shear"))
                if c + 2 < COLS:
                    pairs.append((idx[r, c], idx[r, c + 2], "bend"))
                if r + 2 < ROWS:
                    pairs.append((idx[r, c], idx[r + 2, c], "bend"))
        self.I = np.array([p[0] for p in pairs])
        self.J = np.array([p[1] for p in pairs])
        self.K = np.array([STIFF[p[2]] for p in pairs])
        self.REST = np.linalg.norm(self.flat[self.J] - self.flat[self.I], axis=1)
        inv = np.ones(self.n)
        inv[idx[0]] = 0.0                                  # the pinned neckline
        self.inv = inv
        tot = inv[self.I] + inv[self.J]
        self.SI = np.where(tot > 0, inv[self.I] / np.maximum(tot, 1e-9), 0.0)
        self.SJ = np.where(tot > 0, inv[self.J] / np.maximum(tot, 1e-9), 0.0)
        self.deg = np.maximum(np.bincount(self.I, minlength=self.n) + np.bincount(self.J, minlength=self.n), 1)

    # ------------------------------------------------------------------------------------------ mesh and look
    def _build(self):
        sc = self.sc
        me = bpy.data.meshes.new("Cataphract_Cloak_Mesh")
        faces = [(self.idx[r, c], self.idx[r, c + 1], self.idx[r + 1, c + 1], self.idx[r + 1, c])
                 for r in range(ROWS - 1) for c in range(COLS - 1)]
        me.from_pydata([(0.0, 0.0, -0.01 * i) for i in range(self.n)], [], faces)
        self.mat = self._wool()
        me.materials.append(self.mat)
        for p in me.polygons:
            p.use_smooth = True
        me.update()
        self.obj = bpy.data.objects.new("Cataphract_Cloak", me)
        bpy.context.scene.collection.objects.link(self.obj)
        self.obj.parent = sc.tt
        self.obj.matrix_parent_inverse = Matrix.Identity(4)
        self.obj["team_colour"] = 1.0
        solid = self.obj.modifiers.new("thickness", "SOLIDIFY")
        solid.thickness, solid.offset = THICK, 0.0
        # the brooch: a gold disc on the front of the right shoulder
        bmb = bmesh.new()
        bmesh.ops.create_cone(bmb, cap_ends=True, cap_tris=False, segments=16, radius1=BROOCH["radius"],
                              radius2=BROOCH["radius"] * 0.8, depth=BROOCH["depth"])
        bme = bpy.data.meshes.new("Cataphract_Cloak_Brooch_Mesh")
        bmb.to_mesh(bme)
        bmb.free()
        bme.materials.append(self._gold())
        self.brooch = bpy.data.objects.new("Cataphract_Cloak_Brooch", bme)
        bpy.context.scene.collection.objects.link(self.brooch)
        self.brooch.parent = sc.tt
        self.brooch.matrix_parent_inverse = Matrix.Identity(4)

    def _wool(self):
        mat = bpy.data.materials.get("Cataphract_Cloak_Team") or bpy.data.materials.new("Cataphract_Cloak_Team")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = WOOL_ROUGHNESS
        mat.metallic, mat.roughness = 0.0, WOOL_ROUGHNESS
        mat["team_colour"] = 1.0                            # for the atlas's mask pass: this material is team colour
        return mat

    def _gold(self):
        mat = bpy.data.materials.get("Cataphract_Cloak_Brooch_Gold") or bpy.data.materials.new("Cataphract_Cloak_Brooch_Gold")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = tuple(BROOCH["rgb"]) + (1.0,)
        bsdf.inputs["Metallic"].default_value = BROOCH["metallic"]
        bsdf.inputs["Roughness"].default_value = BROOCH["roughness"]
        mat.diffuse_color = tuple(BROOCH["rgb"]) + (1.0,)
        mat.metallic, mat.roughness = BROOCH["metallic"], BROOCH["roughness"]
        return mat

    def tint(self, team):
        """The wool in a team's colour as the game would show it (cc.team_tint), or neutral (None: the atlas's colour
        pass, whose team mask then carries the colour)."""
        rgb = cc.team_tint(team) if team is not None else (cc.TEAM_BASE,) * 3
        self.mat.diffuse_color = tuple(rgb) + (1.0,)
        self.mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = tuple(rgb) + (1.0,)

    def objects(self):
        return [self.obj, self.brooch]

    def show(self, X, pose):
        """Set the cloth to node positions X (the turntable's space) and the brooch on the rider's right shoulder."""
        self.obj.data.vertices.foreach_set("co", np.asarray(X, dtype=float).ravel())
        self.obj.data.update()
        loc, nrm = self.brooch_local
        m = pose.m["clavicle_r"]
        p, n = m @ loc, (m.to_3x3() @ nrm).normalized()
        self.brooch.matrix_basis = (Matrix.Translation(p + n * (BROOCH["depth"] * 0.5))
                                    @ Vector((0.0, 0.0, 1.0)).rotation_difference(n).to_matrix().to_4x4())

    # ------------------------------------------------------------------------------------------ colliders
    def sample(self, pose, weapon=None, helmet=False, plate=None):
        """What the cloth meets at one sample, as the scene now stands (posed, turntable at facing 3): the pins; the
        back's depth field (from behind, in the chest's rest frame) and the horse's height field (from above, in its
        back's rest frame), each with the frame carrying it; the capsules of the weapon and the plume, and with
        `helmet` (a death, where the cloak can fly over his head) the helmet's; with the shield, its matrix `plate`
        (kept without its scale, as a rigid frame for the fit between samples)."""
        sc, st = self.sc, self.st
        d_back = np.array(pose.m["spine_03"] @ self.ref.m["spine_03"].inverted())
        m_horse = np.array(sc.horse.matrix_world @ sc.horse.pose.bones["Torso2"].matrix)
        d_horse = m_horse @ np.linalg.inv(self.horse_ref)
        rider = [o for o in st.body if o.name not in HEAD_PARTS]
        upper = [o for o in rider if o.name not in LEG_PARTS and o.name != "Cataphract_Helmet"]
        horse = [sc.horse_mesh, st.barding, st.skirt.obj, st.tack] + [o for o in st.body if o.name in LEG_PARTS]
        fields = {"back": self._field(_tree(rider), d_back, "back"),
                  "shoulders": self._field(_tree(upper), d_back, "shoulders"),
                  "top": self._field(_tree(horse), d_horse, "top")}
        caps = []
        if weapon is not None and not weapon.hide_render:
            wm = weapon.matrix_world
            if weapon == st.mace:
                caps += [(wm @ Vector((0, 0, 0)), wm @ Vector((0, 0, 0.62)), SHAFT_R),
                         (wm @ Vector((0, 0, 0.72)), wm @ Vector((0, 0, 0.72)), 0.065)]
            else:
                caps += [(wm @ Vector((0, 0, 0)), wm @ Vector((0, 0, cc.LANCE_LEN)), SHAFT_R)]
        pco, _t = hc.ac.world_mesh(st.plume.obj)
        rings = [pco[10 * k:10 * k + 10].mean(axis=0) for k in range(5)]
        caps += [(Vector(rings[0]), Vector(rings[2]), 0.03), (Vector(rings[2]), Vector(rings[4]), 0.05)]
        if helmet:
            a, b, r = self.helmet_cap
            head = pose.m["Head"]
            caps += [(head @ a, head @ b, r)]
        rigid = None
        if plate is not None and self.shield is not None:
            rigid = np.array(plate @ Matrix.Scale(1.0 / self.shield.scale, 4))
        return {"pins": self.pins(pose), "d_back": d_back, "d_horse": d_horse, **fields,
                "caps": np.array([[list(a), list(b), [r, 0.0, 0.0]] for a, b, r in caps]), "pose": pose,
                "plate": rigid}

    def _field(self, tree, d, key):
        """FIELDS[key] (its grid moved with the seat: self.fields): ray cast along -axes[2] from `far` over the grid
        of axes[0], axes[1] in the reference space, carried to the scene by d: the surface's height (reference space)
        at each grid point, NaN where nothing is hit, then grown by its dilation."""
        spec = self.fields[key]
        (a0, a1), (b0, b1), h = spec["grid"]
        ia, ib, ic = spec["axes"]
        far = spec["far"]
        av, bv = np.arange(a0, a1 + 1e-9, h), np.arange(b0, b1 + 1e-9, h)
        out = np.full((len(av), len(bv)), np.nan)
        rot, off = d[:3, :3], d[:3, 3]
        direc = np.zeros(3)
        direc[ic] = -1.0
        dw = Vector(rot @ direc)
        inv = np.linalg.inv(d)
        for i, a in enumerate(av):
            for j, b in enumerate(bv):
                o = np.zeros(3)
                o[ia], o[ib], o[ic] = a, b, far
                hit = tree.ray_cast(Vector(rot @ o + off), dw)[0]
                if hit is not None:
                    out[i, j] = (inv[:3, :3] @ np.array(hit) + inv[:3, 3])[ic]
        g = spec["grow"]
        if g:
            pad = np.pad(out, g, constant_values=np.nan)
            stack = np.stack([pad[g + di:g + di + out.shape[0], g + dj:g + dj + out.shape[1]]
                              for di in range(-g, g + 1) for dj in range(-g, g + 1)])
            known = np.isfinite(stack)
            grown = np.where(known, stack, -np.inf).max(axis=0)
            out = np.where(known.any(axis=0), grown, np.nan)
        return {"grid": out, "g0": (a0, b0), "h": h, "axes": spec["axes"], "band": spec["band"]}

    # ------------------------------------------------------------------------------------------ the dynamics
    def _plate(self, X, R, contact, moved):
        """Push the free nodes out of the shield at rigid frame R (sample(): the model's units times its scale): out
        of its outline in its plane (x, z) and the depth it spans (y), PLATE_CLEAR round both, the nearest way: in
        front of it, behind it or past its rim."""
        sh = self.shield
        s = sh.scale
        inv = np.linalg.inv(R)
        L = (X @ inv[:3, :3].T + inv[:3, 3]) / s
        c = PLATE_CLEAR / s
        dist = L[:, [0, 2]] @ self.edge_n.T - self.edge_d        # per edge: + outside its line
        out, k = dist.max(axis=1), dist.argmax(axis=1)
        y0, y1 = sh.y_range
        hit = (self.inv > 0) & (out < c) & (L[:, 1] > y0 - c) & (L[:, 1] < y1 + c)
        if not hit.any():
            return X
        i = np.where(hit)[0]
        ways = np.stack([L[i, 1] - (y0 - c), (y1 + c) - L[i, 1], c - out[i]])   # in front, behind, past the rim
        way = np.argmin(ways, axis=0)
        Lh = L[i].copy()
        Lh[way == 0, 1] = y0 - c
        Lh[way == 1, 1] = y1 + c
        r = way == 2
        nk = self.edge_n[k[i][r]]
        Lh[r, 0] += nk[:, 0] * ways[2, r]
        Lh[r, 2] += nk[:, 1] * ways[2, r]
        new = (Lh * s) @ R[:3, :3].T + R[:3, 3]
        moved[i] += new - X[i]
        X[i] = new
        contact[i] = True
        return X

    def _collide(self, X, s0, s1, w, d_back, d_horse, caps, contact, moved, plate=None):
        """Push the free nodes out of the fields (blended between the two samples around this moment), the capsules,
        the shield and the ground; mark the nodes pushed and add each push to `moved` (so it gives the node no
        speed)."""
        for d, key in ((d_back, "back"), (d_back, "shoulders"), (d_horse, "top")):
            f0, f1 = s0[key], s1[key]
            ia, ib, ic = f0["axes"]
            inv = np.linalg.inv(d)
            L = X @ inv[:3, :3].T + inv[:3, 3]
            v0 = _lookup(f0["grid"], f0["g0"], f0["h"], L[:, ia], L[:, ib])
            v1 = _lookup(f1["grid"], f1["g0"], f1["h"], L[:, ia], L[:, ib])
            val = np.where(np.isfinite(v0) & np.isfinite(v1), v0 * (1.0 - w) + v1 * w,
                           np.where(np.isfinite(v0), v0, v1)) + CLEAR
            hit = np.isfinite(val) & (L[:, ic] < val) & (L[:, ic] > val - f0["band"])
            hit &= self.inv > 0
            if hit.any():
                L[hit, ic] = val[hit]
                new = L[hit] @ d[:3, :3].T + d[:3, 3]
                moved[hit] += new - X[hit]
                X[hit] = new
                contact |= hit
        for a, b, r in caps:
            a, b, r = np.array(a), np.array(b), r[0]
            ab = b - a
            den = max(float(ab @ ab), 1e-12)
            t = np.clip(((X - a) @ ab) / den, 0.0, 1.0)
            q = a + t[:, None] * ab
            v = X - q
            dist = np.linalg.norm(v, axis=1)
            hit = (dist < r + CLEAR) & (self.inv > 0)
            if hit.any():
                new = q[hit] + v[hit] / np.maximum(dist[hit], 1e-9)[:, None] * (r + CLEAR)
                moved[hit] += new - X[hit]
                X[hit] = new
                contact |= hit
        if plate is not None and self.shield is not None:
            X = self._plate(X, plate, contact, moved)
        low = X[:, 2] < hc.GROUND_Z + CLEAR
        low &= self.inv > 0
        if low.any():
            moved[low, 2] += hc.GROUND_Z + CLEAR - X[low, 2]
            X[low, 2] = hc.GROUND_Z + CLEAR
            contact |= low
        return X

    def _constrain(self, X):
        for _ in range(ITER):
            d = X[self.J] - X[self.I]
            L = np.linalg.norm(d, axis=1)
            c = d * (((L - self.REST) / np.maximum(L, 1e-9)) * self.K)[:, None]
            acc = np.zeros_like(X)
            for k in range(3):
                acc[:, k] = (np.bincount(self.I, c[:, k] * self.SI, minlength=self.n)
                             - np.bincount(self.J, c[:, k] * self.SJ, minlength=self.n))
            X += acc / self.deg[:, None] * OMEGA
        return X

    def initial(self, s):
        """A first drape from the sample's pins: down the back, over the cantle and back along the croup above it,
        widening toward the hem (the settle then lets it fall onto them)."""
        pins = s["pins"]
        d = s["d_horse"]
        out = np.zeros((ROWS, COLS, 3))
        for c in range(COLS):
            p = pins[c]
            # behind the shoulder line, then down the back, over the cantle and back along the croup (the last three
            # in the horse's rest space, carried to this sample)
            path = [p, np.array([p[0], max(p[1], -0.20), p[2]])] + [
                d[:3, :3] @ q + d[:3, 3] for q in (np.array([p[0], -0.12, 1.70]), np.array([p[0], 0.08, 1.70]),
                                                   np.array([p[0], 0.95, 1.55]))]
            seg = [np.linalg.norm(b - a) for a, b in zip(path, path[1:])]
            cum = np.concatenate([[0.0], np.cumsum(seg)])
            hem_x = (c - (COLS - 1) / 2.0) * HEM_SPAN / (COLS - 1)
            for r in range(ROWS):
                sr = min(r * SEG, cum[-1])
                k = min(np.searchsorted(cum, sr, side="right") - 1, len(seg) - 1)
                w = (sr - cum[k]) / max(seg[k], 1e-9)
                q = path[k] * (1 - w) + path[k + 1] * w
                q[0] = p[0] + (hem_x - p[0]) * r / (ROWS - 1)
                out[r, c] = q
        return out.reshape(-1, 3)

    def simulate(self, samples, period, loop=True, X0=None, settle=SETTLE_S, carry="both"):
        """The cloth over a state's samples, `period` s between the first and (for a loop) the return to it. A loop
        runs LOOP_CYCLES times round after a still settle and keeps the last cycle; a sequence settles at its first
        sample, then runs through once. Returns the node positions per sample and a report: the join (mm, a loop's
        start against its end), the largest step between samples (mm) and the resting contact share."""
        n = len(samples)
        pins = _points_fit([s["pins"] for s in samples], loop)
        backs = _frame_fit([s["d_back"] for s in samples], loop)
        horses = _frame_fit([s["d_horse"] for s in samples], loop)
        caps = _points_fit([s["caps"] for s in samples], loop)
        plates = (_frame_fit([s["plate"] for s in samples], loop)
                  if all(s.get("plate") is not None for s in samples) else None)
        dt = 1.0 / STEPS_PER_S
        if X0 is not None:
            X = np.array(X0, dtype=float)
        elif self.rest_back is not None:                   # the drape at rest, carried to the first sample
            s, sh = samples[0], (self.rest_w if carry == "both" else np.ones(self.n))[:, None]
            X = ((self.rest_back @ s["d_back"][:3, :3].T + s["d_back"][:3, 3]) * sh
                 + (self.rest_horse @ s["d_horse"][:3, :3].T + s["d_horse"][:3, 3]) * (1.0 - sh))
        else:
            X = self.initial(samples[0])
        top = self.idx[0]
        Xp = X.copy()

        def around(t):
            """The two samples around moment t and the weight of the later one."""
            if loop:
                tk = (t % 1.0) * n
                k0 = int(math.floor(tk)) % n
                return samples[k0], samples[(k0 + 1) % n], tk - math.floor(tk)
            k0 = min(int(t), n - 2) if n > 1 else 0
            return samples[k0], samples[min(k0 + 1, n - 1)], min(max(t - k0, 0.0), 1.0)

        spring = (2.0 * math.pi * SHAPE_HZ[carry] * dt) ** 2 if self.rest_back is not None and SHAPE_HZ[carry] else 0.0
        share = (self.rest_w if carry == "both" else np.ones(self.n))[:, None] if spring else None

        def step(t, Xp, X):
            V = (X - Xp) * (1.0 - DAMP * dt)
            Xp = X.copy()
            X = X + V + GRAVITY * dt * dt
            X[top] = pins(t)
            contact = np.zeros(self.n, dtype=bool)
            moved = np.zeros_like(X)
            s0, s1, w = around(t)
            db, dh, cp = backs(t), horses(t), caps(t)
            pl = plates(t) if plates is not None else None
            if spring:                                     # toward the drape at rest, as the body carries it
                target = ((self.rest_back @ db[:3, :3].T + db[:3, 3]) * share
                          + (self.rest_horse @ dh[:3, :3].T + dh[:3, 3]) * (1.0 - share))
                X += (target - X) * spring * (self.inv > 0)[:, None]
            for _ in range(2):
                X = self._constrain(X)
                X[top] = pins(t)
                X = self._collide(X, s0, s1, w, db, dh, cp, contact, moved, pl)
            Xp += moved                                    # a push moves the node; it does not throw it
            if contact.any():
                keep = math.exp(-FRICTION * dt)
                Xp[contact] = X[contact] - (X[contact] - Xp[contact]) * keep
            return Xp, X, contact
        # the settle: the first sample held still
        for _ in range(int(settle * STEPS_PER_S)):
            Xp, X, _c = step(0.0, Xp, X)
        out, contacts = [None] * n, []
        if loop:
            steps = int(round(period * STEPS_PER_S))
            per = steps / n
            join0 = None
            for cyc in range(LOOP_CYCLES):
                last = cyc == LOOP_CYCLES - 1
                for s_ in range(steps):
                    t = s_ / steps
                    if last and s_ % per < 1.0 and out[int(s_ / per)] is None:
                        out[int(s_ / per)] = X.copy()
                        if s_ == 0:
                            join0 = X.copy()
                    Xp, X, c = step(t, Xp, X)
                    if last:
                        contacts.append(c.mean())
            drift = X - join0                              # the last cycle's end against its start
            join = float(np.linalg.norm(drift, axis=1).max()) * 1000.0
            # the loop closed: the small drift spread over the cycle, so the last sample leads into the first
            out = [x - drift * (k / n) for k, x in enumerate(out)]
        else:
            sub = int(round(period * STEPS_PER_S))
            out[0] = X.copy()
            for k in range(n - 1):
                for s_ in range(sub):
                    Xp, X, c = step(k + (s_ + 1) / sub, Xp, X)
                    contacts.append(c.mean())
                out[k + 1] = X.copy()
            join = 0.0
        stepmm = max(float(np.linalg.norm(b - a, axis=1).max()) for a, b in zip(out, out[1:] + (out[:1] if loop else out[-1:])))
        return out, {"join_mm": round(join, 1), "largest_step_mm": round(stepmm * 1000.0, 1),
                     "resting_share": round(float(np.mean(contacts)) if contacts else 0.0, 3)}
