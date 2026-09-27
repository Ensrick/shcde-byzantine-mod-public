"""The Cataphract on the Knight carrier (art/hoplite/CARRIER_KNIGHT.md), a quality placeholder: the scene,
the kit and the solves shared by this folder's builders.

The rider is Sol's Cataphract outfit (art/outfits/outfit_cataphract.blend: the uniform-scale base in dark
steel lamellar, the fitted helmet with its mail aventail, and a mail gorget). Each builder opens that file,
which is only read. The horse, its gaits, the saddle, the seat and the two-bone limbs are the Border
Rider's (art/border_rider/br_common.py and build_mounted.py, the calibrated seat in its data/mounted.json)
and the horse folder's (art/horse/), imported read only. Added here:
- barding: a lamellar caparison on the Quaternius horse in rows of steel plates on dark lines: a shell
  12 mm off its neck, body and haunches that deforms with it (open under the saddle and behind), and a long
  skirt hanging from it over the flanks and the chest to about the knees, parted at the back for the tail and
  hindquarters, semi-rigid (chains of stiff lamellar links swinging with the horse's motion, pushed clear of
  the legs; Skirt);
- the two families' weapons (the Knight draws even unit indices from family A, odd ones from family B):
  family A a flanged mace, family B a 3.3 m lance with a pennant;
- the reins in the left fist over the pommel.
"""

import json
import math
import os
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

HERE = Path(__file__).resolve().parent
ART = HERE.parent.parent
sys.path.insert(0, str(ART / "border_rider"))
import br_common as br  # noqa: E402
import build_mounted as bm  # noqa: E402

hc = br.hc
hc.WORK, hc.REVIEW = HERE / "_work", HERE / "review"      # this process renders into art/cataphract/b3/
DATA = HERE / "data"
UP = Vector((0.0, 0.0, 1.0))
NORENDER = os.environ.get("CAT_NORENDER") == "1"      # the builders' checks only: no renders, no data written
# the outfit keeps its lamellar, helmet and mail; the Hoplite's shield and spear and the ground are hidden
br.HIDE = ("Byzantine_Left_Forearm_Shield", "Shield_Band_lower_Rivet", "Shield_Band_upper_Rivet",
           "Shield_Leather_Forearm_Band", "Byzantine_Right_Hand_Spear", "Ground")

MACE_SCALE, MACE_GRIP = 1.2, 0.12           # the gear kit's mace, 20 % larger for the sprite; grip from its butt
LANCE_LEN, LANCE_GRIP = 3.30, 1.05          # the lance: the Border Rider's spear stretched; the fist near its balance
PENNANT_AT = 0.42                           # the pennant's hoist, this far below the lance's tip
# carry poses in the saddle frame (x left, y back, z up): where the fist holds, and the shaft's directions
# tried (clear of rider and horse, then the straightest wrist, cat_common.calibrate)
CARRY = {"A": (Vector((-0.27, -0.30, 0.28)),                                   # mace upright at the right hip
               [Vector((dx, dy, 1.0)).normalized() for dx in (-0.4, -0.15, 0.1) for dy in (-0.5, -0.2, 0.1)]),
         "B": (Vector((-0.36, -0.28, 0.40)),                                   # lance upright, butt ahead of the right foot
               [Vector((dx, dy, 1.0)).normalized() for dx in (-0.03, 0.02, 0.07) for dy in (-0.05, 0.05, 0.12)])}
# the left fist over the pommel, thumb up: its channel axis within 45 deg of straight up
REIN_FIST = (Vector((0.08, -0.34, 0.27)),
             [Vector((0.0, 0.0, 1.0))] + [Vector((math.cos(math.radians(e)) * math.cos(math.radians(a)),
                                                  math.cos(math.radians(e)) * math.sin(math.radians(a)),
                                                  math.sin(math.radians(e))))
                                          for e in (45.0, 57.5, 70.0, 82.5) for a in range(0, 360, 30)])
ROLLS = [float(r) for r in range(0, 360, 15)]
HANDS_FOLLOW = 0.8                          # the fists ride the chest's bounce, as the Border Rider's bow hand
SWIVELS = [float(s) for s in range(-120, 121, 15)]
FAMILIES = {"A": "mace (even unit index)", "B": "lance with a pennant (odd unit index)"}

BARDING = ((0.05, 0.05, 0.06), (0.34, 0.36, 0.39), (0.30, 0.16, 0.08))        # the lines, the plates, the hem
BARDING_ROW, BARDING_HEM = 0.08, 0.95       # plate rows 8 cm high (4.6 px at 57.37 px/m); leather below 0.95 m
BARDING_LINE = 0.025                        # a dark line under each row of plates (None: dark and light rows alike)
BARDING_REAR = (0.56, 1.20)                 # the shell leaves the buttocks free: behind this y, below this height

# the long skirt (author, 2026-09-27: "hang long over the flanks and the front with a parting on the back side
# for the tail and behind"): columns hung from a top line round the flanks and the chest, open at the back
SKIRT_HEM = 0.55            # the hem's height at rest, about the knees (front knee 0.48 m, hock 0.54 m); the
                            # shell's rows run on down the skirt (0.95 - 5 x 0.08)
SKIRT_TOP = ((-0.55, 1.08), (-0.40, 1.03), (0.10, 1.01), (0.30, 1.08), (0.62, 1.17))   # the top line: (y, height)
SKIRT_FRONT_Y = -0.55       # the chest's arc is centred here; the flanks run from it back to the parting
SKIRT_REAR = 0.62           # each flank's skirt ends here: behind it the tail and hindquarters are free
SKIRT_OFF, SKIRT_FLARE = 0.035, 0.04        # the top line off the skin; the hem hangs this much further out
SKIRT_STEP, SKIRT_ROWS = 0.05, 46           # m between columns along the top line; rows of vertices per column
SKIRT_THICK, SKIRT_EDGE = 0.008, 0.03       # the lamellar's thickness; the leather edge along the hem
# semi-rigid physics: each column a chain of SKIRT_LINKS stiff links, every node a damped spring toward the
# column's straight hang (half carried by the body, half hanging plumb); the legs push nodes out (their bones
# as capsules; the thighs', under the shell and far fatter than a capsule, only past each node's rest clearance)
SKIRT_LINKS = 7
SKIRT_HZ, SKIRT_DAMPING, SKIRT_PLUMB = 2.5, 0.35, 0.5
SKIRT_SUBSTEPS, SKIRT_CYCLES = 6, 4
LEG_BONES = ("FrontUpperLeg", "FrontLowerLeg", "BackLeg", "BackUpperLeg", "BackLowerLeg")
LEG_MARGIN = 0.02


def material(name, rgb):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = tuple(rgb) + (1.0,)
    return mat


def frame_z(point, z, roll_deg, ref):
    """A frame at `point` with +Z along `z`, turned `roll_deg` about it from the reference axis `ref`."""
    z = Vector(z).normalized()
    x = Vector(ref) - z * Vector(ref).dot(z)
    if x.length < 1e-6:
        x = z.orthogonal()
    x.normalize()
    x = Quaternion(z, math.radians(roll_deg)) @ x
    return Matrix.Translation(Vector(point)) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()


def blend(a, b, w):
    ta, qa, _ = a.decompose()
    tb, qb, _ = b.decompose()
    return Matrix.Translation(ta.lerp(tb, w)) @ qa.slerp(qb, w).to_matrix().to_4x4()


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


# --------------------------------------------------------------------------- props

def build_barding(sc, back_z, row=None, line=None, name="Cataphract_Barding"):
    """The caparison's shell (the long skirt below it is Skirt): the horse's mesh copied and pushed 12 mm out
    along its normals, kept on the neck, body and haunches, open under the saddle cloth and behind the
    hindquarters (BARDING_REAR: the parting); it keeps the horse's vertex groups and armature modifier, so it
    deforms with the horse. Rows of plates by height (the mesh is cut level at every row's edge, so the rows
    run straight), a leather hem along the lower edge."""
    row = BARDING_ROW if row is None else row
    line = BARDING_LINE if line is None else (line or None)
    src = sc.horse_mesh
    me = src.data.copy()
    me.name = f"{name}_Mesh"
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = src.parent
    obj.matrix_parent_inverse = src.matrix_parent_inverse.copy()
    obj.matrix_basis = src.matrix_basis.copy()
    arm = obj.modifiers.new("Armature", "ARMATURE")
    arm.object = next(m.object for m in src.modifiers if m.type == "ARMATURE")
    names = {g.index: g.name for g in src.vertex_groups}
    for g in src.vertex_groups:
        obj.vertex_groups.new(name=g.name)
    body = {"Torso", "Torso2", "Torso3", "Back", "BackLeg.L", "BackLeg.R", "FrontShoulder.L", "FrontShoulder.R",
            "Neck1", "Neck2", "Neck3"}
    keep = set()
    for v in me.vertices:
        if not v.groups:
            continue
        g = names[max(v.groups, key=lambda e: e.weight).group]
        p = v.co
        under_saddle = abs(p.x) < 0.21 and p.z > back_z - 0.09 and abs(p.y - br.SADDLE_Y) < 0.33
        behind = p.y > BARDING_REAR[0] and p.z < BARDING_REAR[1]
        if g in body and not under_saddle and not behind:
            keep.add(v.index)
    bm_ = bmesh.new()
    bm_.from_mesh(me)
    bm_.verts.ensure_lookup_table()
    bmesh.ops.delete(bm_, geom=[v for v in bm_.verts if v.index not in keep], context="VERTS")
    # the horse's faces are larger than a row: cut the mesh level at every row's edge (the new vertices
    # take interpolated weights), so each face lies in one row
    top = max(v.co.z for v in bm_.verts)
    cuts = [BARDING_HEM]
    while cuts[-1] < top:
        cuts += [cuts[-1] + line, cuts[-1] + row] if line else [cuts[-1] + row]
    for z in cuts:
        bmesh.ops.bisect_plane(bm_, geom=bm_.verts[:] + bm_.edges[:] + bm_.faces[:], dist=1e-5,
                               plane_co=(0.0, 0.0, z), plane_no=(0.0, 0.0, 1.0))
    bm_.normal_update()

    def band(f):
        z = f.calc_center_median().z
        if z < BARDING_HEM:
            return 2
        if f.normal.z > 0.8:                  # level tops (croup, crest) stay plain: no rings of lines
            return 1
        k, r = divmod(z - BARDING_HEM, row)
        return (0 if r < line else 1) if line else int(k) % 2

    rows = [band(f) for f in bm_.faces]       # by the rest height, before the offset
    for v in bm_.verts:
        v.co += v.normal * 0.012
    bm_.to_mesh(me)
    bm_.free()
    me.materials.clear()                     # (clearing the slots resets the faces' indices: set them after)
    for k, rgb in enumerate(BARDING):
        me.materials.append(material(f"cat_barding_{k}", rgb))
    me.polygons.foreach_set("material_index", rows)
    me.update()
    return obj


def build_mace():
    mace = hc.gk.build_mace("Cataphract_Mace")
    mace.data.transform(Matrix.Scale(MACE_SCALE, 4))
    return mace


def build_lance():
    """The lance: the Border Rider's spear (leaf blade, butt spike, 18 mm shaft) stretched to 3.3 m."""
    lance = br.build_spear()
    lance.name = "Cataphract_Lance"
    lance.data.transform(Matrix.Scale(LANCE_LEN / br.SPEAR_LEN, 4, Vector((0.0, 0.0, 1.0))))
    return lance


def build_pennant():
    """A swallow-tailed pennant, two colours (no team colour): hoist along +Z (0.26 m), fly along +X
    (0.48 m), rippled a little. Pennant space: the hoist's foot at the origin."""
    bm_ = bmesh.new()
    cols = 8
    inner_verts = {}
    for band, (outer, inner) in enumerate(((0.0, 0.13), (0.26, 0.13))):
        grid = []
        for c in range(cols + 1):
            x = 0.48 * c / cols
            xi = round(min(x, 0.30), 4)                          # the swallow tail: the middle stops short
            if xi not in inner_verts:
                inner_verts[xi] = bm_.verts.new((xi, 0.025 * math.sin(xi * 11.0), inner))
            grid.append((bm_.verts.new((x, 0.025 * math.sin(x * 11.0), outer)), inner_verts[xi]))
        for (a0, a1), (b0, b1) in zip(grid, grid[1:]):
            bm_.faces.new((a0, b0, b1, a1) if b1 is not a1 else (a0, b0, a1)).material_index = band
    return br.mesh_object("Cataphract_Pennant", bm_, [material("cat_pennant_light", (0.82, 0.78, 0.66)),
                                                     material("cat_pennant_dark", (0.45, 0.10, 0.08))])


# --------------------------------------------------------------------------- the long skirt

def _top_z(y):
    """The skirt's top line's height at y (SKIRT_TOP, linear between its points)."""
    pts = SKIRT_TOP
    if y <= pts[0][0]:
        return pts[0][1]
    for (y0, z0), (y1, z1) in zip(pts, pts[1:]):
        if y <= y1:
            return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
    return pts[-1][1]


def _unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Skirt:
    """The barding's long lamellar skirt, open at the back (the parting). Columns hang from a top line that runs
    round the flanks and the chest SKIRT_OFF off the horse's skin, each a chain of SKIRT_LINKS stiff links (the
    lamellar's rows laced together) down to the hem; a column's top rides the skin (the nearest skin vertices'
    bone weights). Semi-rigid physics (simulate): every node springs toward its column's straight hang, the
    links keep their length, neighbouring columns stay together, and the legs push the nodes out (their bones as
    capsules sized from the horse's mesh; each node only from as close as it sits at rest). `show` sets the mesh
    for one frame. Positions are in the horse armature's space (the skirt is parented to it)."""

    def __init__(self, sc, hr):
        self.sc, self.hr = sc, hr
        mesh = sc.horse_mesh
        vco = [v.co.copy() for v in mesh.data.vertices]
        tree = BVHTree.FromPolygons(vco, [tuple(p.vertices) for p in mesh.data.polygons])
        kd = KDTree(len(vco))
        for i, co in enumerate(vco):
            kd.insert(co, i)
        kd.balance()
        names = {g.index: g.name for g in mesh.vertex_groups}
        self.dominant = [names[max(v.groups, key=lambda e: e.weight).group] if v.groups else "" for v in mesh.data.vertices]
        # the top line: the left flank from the parting forward, the chest's arc, the right flank back
        left = []
        y = SKIRT_REAR
        while y > SKIRT_FRONT_Y + 0.01:
            left.append((Vector((0.0, y, _top_z(y))), Vector((1.0, 0.0, 0.0))))
            y -= SKIRT_STEP
        arc = []
        for k in range(15):
            phi = math.radians(180.0 * k / 14)
            arc.append((Vector((0.0, SKIRT_FRONT_Y, _top_z(SKIRT_FRONT_Y))), Vector((math.cos(phi), -math.sin(phi), 0.0))))
        right = [(Vector((0.0, c.y, c.z)), Vector((-n.x, n.y, n.z))) for c, n in reversed(left)]
        cols = []
        for centre, n in left + arc + right:
            hit = tree.ray_cast(centre + n * 1.5, -n)
            if hit[0] is None:
                raise RuntimeError(f"skirt: no skin at {tuple(centre)} along {tuple(n)}")
            top = hit[0] + n * SKIRT_OFF
            w = {}
            for co, idx, dist in kd.find_n(hit[0], 4):
                for g in mesh.data.vertices[idx].groups:
                    w[names[g.group]] = w.get(names[g.group], 0.0) + g.weight / (dist + 1e-3)
            w = sorted(w.items(), key=lambda kv: -kv[1])[:4]
            total = sum(v for _b, v in w)
            d = n * SKIRT_FLARE + Vector((0.0, 0.0, SKIRT_HEM - top.z))
            cols.append({"top": top, "n": n.copy(), "w": [(b, v / total) for b, v in w], "L": d.length,
                         "d": d.normalized()})
        self.cols = cols
        self.bones = sorted({b for c in cols for b, _w in c["w"]})
        self.top_rest = np.array([list(c["top"]) + [1.0] for c in cols])
        self.d_rest = np.array([list(c["d"]) for c in cols])
        self.n_rest = np.array([list(c["n"]) for c in cols])
        self.L = np.array([c["L"] for c in cols])
        self.frac = np.linspace(0.0, 1.0, SKIRT_LINKS + 1)
        self.link = self.L / SKIRT_LINKS
        # the legs: their bones as capsules, each radius from the mesh (the vertices it leads, 80th percentile)
        self.legs = [f"{b}.{s}" for b in LEG_BONES for s in "LR"]
        radii = []
        for b in self.legs:
            h = np.array(hr[b].translation)
            axis = np.array(hr[b] @ Vector((0.0, sc.horse.data.bones[b].length, 0.0))) - h
            pts = np.array([list(vco[i]) for i, g in enumerate(self.dominant) if g == b])
            u = np.clip((pts - h) @ axis / (axis @ axis), 0.0, 1.0)
            radii.append(float(np.percentile(np.linalg.norm(pts - (h + u[:, None] * axis), axis=1), 80)) + LEG_MARGIN)
        self.leg_r = np.array(radii)
        # the thighs (BackLeg, under the shell, far fatter than a capsule) push a node only from as close as it
        # sits at rest; the other leg bones with their full radius; neighbouring columns' node spacing at rest
        T0, D0, caps0 = self.pose(hr)
        X0 = self.hang(T0, D0)
        dist, _away = self._cap(X0, caps0)
        thigh = np.array([b.startswith("BackLeg.") for b in self.legs])
        full = np.broadcast_to(self.leg_r[None, None, :], dist.shape)
        self.r = np.where(thigh[None, None, :], np.minimum(full, dist - 0.005), full)
        self.nb = np.linalg.norm(X0[1:] - X0[:-1], axis=-1)
        X0 = self.solve(T0, X0, caps0, self._out, 8)              # the rest shape, draped over the legs
        self.nb = np.linalg.norm(X0[1:] - X0[:-1], axis=-1)
        # the mesh: a grid of columns x rows, parted at the back; faces keep their plate row from the rest height
        rows = SKIRT_ROWS
        n_cols = len(cols)
        me = bpy.data.meshes.new("Cataphract_Skirt_Mesh")
        verts = self._grid(X0)
        faces, bands = [], []
        for i in range(n_cols - 1):
            for j in range(rows):
                a, b_, c, d = i * (rows + 1) + j, (i + 1) * (rows + 1) + j, (i + 1) * (rows + 1) + j + 1, i * (rows + 1) + j + 1
                pa, pb, pd = Vector(verts[a]), Vector(verts[b_]), Vector(verts[d])
                out = Vector(self.n_rest[i] + self.n_rest[i + 1])
                faces.append((a, b_, c, d) if (pb - pa).cross(pd - pa).dot(out) > 0 else (a, d, c, b_))
                z = float(verts[[a, b_, c, d]][:, 2].mean())
                if z < SKIRT_HEM + SKIRT_EDGE:
                    bands.append(2)
                else:
                    r = (z - BARDING_HEM) % BARDING_ROW
                    bands.append((0 if r < BARDING_LINE else 1) if BARDING_LINE else int((z - BARDING_HEM) // BARDING_ROW) % 2)
        me.from_pydata([tuple(v) for v in verts], [], faces)
        for k, rgb in enumerate(BARDING):
            me.materials.append(material(f"cat_barding_{k}", rgb))
        me.polygons.foreach_set("material_index", bands)
        me.update()
        self.obj = bpy.data.objects.new("Cataphract_Skirt", me)
        bpy.context.scene.collection.objects.link(self.obj)
        self.obj.parent = sc.horse
        self.obj.matrix_parent_inverse = Matrix.Identity(4)
        solid = self.obj.modifiers.new("thickness", "SOLIDIFY")
        solid.thickness, solid.offset = SKIRT_THICK, 0.0

    def hang(self, T, D):
        """The columns' nodes hanging straight from their tops T along D: (N, SKIRT_LINKS + 1, 3)."""
        return T[:, None, :] + D[:, None, :] * (self.L[:, None] * self.frac[None, :])[..., None]

    def _grid(self, X):
        """The mesh's vertices: each column's chain resampled in SKIRT_ROWS steps, from the hem up to the top."""
        s = np.linspace(1.0, 0.0, SKIRT_ROWS + 1) * SKIRT_LINKS         # along the chain, in links from the top
        k = np.minimum(s.astype(int), SKIRT_LINKS - 1)
        t = (s - k)[None, :, None]
        return (X[:, k, :] + (X[:, k + 1, :] - X[:, k, :]) * t).reshape(-1, 3)

    def pose(self, hp, down=(0.0, 0.0, -1.0)):
        """For horse pose hp (armature space): the columns' tops (N,3), their hang directions (N,3) and the leg
        capsules (C,2,3). The hang is half carried by the body, half plumb (`down`, in the armature's space)."""
        skin = {b: np.array(hp[b] @ self.hr[b].inverted()) for b in self.bones}
        M = np.zeros((len(self.cols), 4, 4))
        for i, c in enumerate(self.cols):
            for b, w in c["w"]:
                M[i] += w * skin[b]
        T = np.einsum("nij,nj->ni", M, self.top_rest)[:, :3]
        R = M[:, :3, :3]
        body = _unit(np.einsum("nij,nj->ni", R, self.d_rest))
        out = np.einsum("nij,nj->ni", R, self.n_rest)
        dn = np.array(down, dtype=float)
        out = _unit(out - dn[None, :] * (out @ dn)[:, None])
        plumb = _unit(out * SKIRT_FLARE + dn[None, :] * (self.top_rest[:, 2] - SKIRT_HEM)[:, None])
        D = _unit((1.0 - SKIRT_PLUMB) * body + SKIRT_PLUMB * plumb)
        caps = np.array([[list(hp[b].translation), list(hp[b] @ Vector((0.0, self.sc.horse.data.bones[b].length, 0.0)))]
                         for b in self.legs])
        self._out = out
        return T, D, caps

    @staticmethod
    def _cap(X, caps):
        """Each node's distance from each capsule's axis (N, K+1, C) and the unit direction away from it."""
        a, ab = caps[:, 0], caps[:, 1] - caps[:, 0]
        t = np.clip(np.einsum("nkci,ci->nkc", X[:, :, None, :] - a, ab) / np.einsum("ci,ci->c", ab, ab), 0.0, 1.0)
        diff = X[:, :, None, :] - (a + t[..., None] * ab)
        dist = np.linalg.norm(diff, axis=-1)
        return dist, diff / np.maximum(dist, 1e-6)[..., None]

    def solve(self, T, X, caps, out, iters=4):
        """The constraints on the nodes X: tops on T, links at their length (from the top down), neighbouring
        columns no further apart than 1.25 x at rest, nodes out of the leg capsules, none swung in under the top."""
        X = X.copy()
        for _ in range(iters):
            X[:, 0] = T
            for k in range(1, SKIRT_LINKS + 1):
                X[:, k] = X[:, k - 1] + _unit(X[:, k] - X[:, k - 1]) * self.link[:, None]
            gap = X[1:] - X[:-1]
            dist = np.linalg.norm(gap, axis=-1)
            excess = np.maximum(dist - 1.25 * self.nb, 0.0)[..., None] * gap / np.maximum(dist, 1e-6)[..., None] * 0.5
            X[:-1, 1:] += excess[:, 1:]
            X[1:, 1:] -= excess[:, 1:]
            dist, away = self._cap(X, caps)
            pen = np.maximum(self.r - dist, 0.0)
            pen[:, 0] = 0.0
            X += (away * pen[..., None]).sum(2)
            lean = np.einsum("nki,ni->nk", X - T[:, None, :], out)
            X -= out[:, None, :] * np.minimum(lean, 0.0)[..., None]
        return X

    def simulate(self, hps, cycle_s, down=(0.0, 0.0, -1.0)):
        """The columns' nodes over a looping cycle of horse poses (a gait's samples, cycle_s long), run
        SKIRT_CYCLES times round: one (N, K+1, 3) array per sample, and the largest swing of a column's hem
        away from its hang (deg)."""
        frames = [self.pose(hp, down) + (self._out,) for hp in hps]
        n, m = len(hps), SKIRT_SUBSTEPS
        dt = cycle_s / (n * m)
        w = 2.0 * math.pi * SKIRT_HZ
        damp = 2.0 * SKIRT_DAMPING * w * dt
        T, D, caps, out = frames[0]
        X = self.solve(T, self.hang(T, D), caps, out, 8)
        Xp = X.copy()
        nodes, swing = [None] * n, 0.0
        for cyc in range(SKIRT_CYCLES):
            for k in range(n):
                a, b = frames[k], frames[(k + 1) % n]
                for j in range(m):
                    f = j / m
                    T = a[0] + (b[0] - a[0]) * f
                    D = _unit(a[1] + (b[1] - a[1]) * f)
                    caps = a[2] + (b[2] - a[2]) * f
                    out = _unit(a[3] + (b[3] - a[3]) * f)
                    if cyc == SKIRT_CYCLES - 1 and j == 0:
                        nodes[k] = X.copy()
                        cosang = np.clip(np.einsum("ni,ni->n", _unit(X[:, -1] - T), D), -1.0, 1.0)
                        swing = max(swing, float(np.degrees(np.arccos(cosang)).max()))
                    Xn = X + (X - Xp) * (1.0 - damp) + (self.hang(T, D) - X) * (w * dt) ** 2
                    Xp, X = X, self.solve(T, Xn, caps, out)
        return nodes, round(swing, 1)

    def show(self, hp, nodes=None, ground_z=None):
        """Set the mesh for horse pose hp: the simulated nodes (armature space), or, without them, the columns
        hanging still (pushed clear of the legs); none below the ground (world, if ground_z is given)."""
        mw = self.sc.horse.matrix_world
        down = (mw.to_3x3().inverted() @ Vector((0.0, 0.0, -1.0))).normalized()
        T, D, caps = self.pose(hp, tuple(down))
        X = self.solve(T, self.hang(T, D), caps, self._out, 8) if nodes is None else np.array(nodes)
        if ground_z is not None:
            M = np.array(mw)
            Xw = X @ M[:3, :3].T + M[:3, 3]
            if (Xw[..., 2] < ground_z + 0.01).any():
                Xw[..., 2] = np.maximum(Xw[..., 2], ground_z + 0.01)
                X = (Xw - M[:3, 3]) @ np.linalg.inv(M[:3, :3]).T
        self.obj.data.vertices.foreach_set("co", self._grid(X).ravel())
        self.obj.data.update()
        return X

    def leg_tree(self):
        """The horse's bare legs (its evaluated triangles whose corners the leg bones lead, the thighs left out:
        the shell covers those) and the rest of it, as two BVH trees (the whole horse twice if the evaluated
        mesh's vertices do not match the mesh's)."""
        co, tr = hc.ac.world_mesh(self.sc.horse_mesh)
        if len(co) != len(self.dominant):
            t = BVHTree.FromPolygons(co.tolist(), tr.tolist(), all_triangles=True)
            return t, t
        leg = np.array([("Leg" in g and not g.startswith("BackLeg.")) or g.startswith(("FF", "IK")) for g in self.dominant])
        is_leg = leg[tr].all(axis=1)
        return tuple(BVHTree.FromPolygons(co.tolist(), tr[sel].tolist(), all_triangles=True) for sel in (is_leg, ~is_leg))


# --------------------------------------------------------------------------- the stage

class Stage:
    """The scene (the outfit, the horse, the Border Rider's seat), the kit, and the carry poses."""

    def __init__(self):
        self.sc, self.rider, self.hr, self.torso_rest, self.back_z, self.s0, _c = bm.setup()
        sc = self.sc
        saved = json.loads((ART / "border_rider" / "data" / "mounted.json").read_text(encoding="utf-8"))
        bm.load_calibration(self.rider, saved["calibration"])
        self.digits = {**self.rider.digits, **{n: q.to_matrix().to_4x4() for n, q in sc.grip["r"]["digits"].items()}}
        self.sock_l, self.sock_r = sc.grip["l"]["socket"], sc.grip["r"]["socket"]
        bm.apply_rider(sc, br.Pose(sc.rig).fk({}))
        self.tack = br.build_tack(self.back_z)
        br.parent_keep(self.tack, sc.horse, "Torso2")
        self.barding = build_barding(sc, self.back_z)
        self.skirt = Skirt(sc, self.hr)
        self.mace, self.lance, self.pennant = build_mace(), build_lance(), build_pennant()
        self.reins = br.mesh_object("Cataphract_Reins", bmesh.new(), br.material("br_strap", "strap"))
        for o in (self.mace, self.lance, self.pennant, self.reins):
            o.parent = sc.tt
        head_rest = self.hr["Head"]
        self.bit = {s: head_rest.inverted() @ (head_rest @ Vector((0.0, 0.85 * sc.horse.data.bones["Head"].length, 0.0))
                                               + Vector((s * 0.05, 0.0, -0.04))) for s in (1, -1)}
        self.calib = {}
        self.body = list(sc.body)

    # the targets, in the saddle frame S
    def weapon(self, S, fam, roll, point=None, direction=None):
        """The family's weapon (butt at the origin, +Z along it) held at `point` along `direction` (the carry
        pose by default), the fist turned `roll` deg about the shaft."""
        rs = S.to_3x3()
        p0 = CARRY[fam][0]
        d0 = Vector(self.calib[fam]["direction"]) if fam in self.calib else CARRY[fam][1][0]
        p = S @ (p0 if point is None else point)
        d = rs @ (d0 if direction is None else direction)
        grip = MACE_GRIP if fam == "A" else LANCE_GRIP
        return frame_z(p, d, roll, rs @ Vector((0.0, -1.0, 0.0))) @ Matrix.Translation((0.0, 0.0, -grip))

    def weapon_hand(self, weapon_m, fam):
        grip = MACE_GRIP if fam == "A" else LANCE_GRIP
        return weapon_m @ Matrix.Translation((0.0, 0.0, grip)) @ self.sock_r.inverted()

    @staticmethod
    def grip_frame(fam, weapon_m):
        """The weapon's frame at the fist (+Z along the shaft): what a state blends between keys."""
        return weapon_m @ Matrix.Translation((0.0, 0.0, MACE_GRIP if fam == "A" else LANCE_GRIP))

    @staticmethod
    def from_grip(fam, grip_m):
        return grip_m @ Matrix.Translation((0.0, 0.0, -(MACE_GRIP if fam == "A" else LANCE_GRIP)))

    def solve_grip(self, S, pose, fam, point, directions, rolls, swivels=None):
        """The weapon held with the fist at `point` (saddle frame S) by a body `pose`: each direction and turn
        in the fist with its best elbow swivel, best first: (short, wrist_deg, direction, roll, swivel)."""
        rs, out = S.to_3x3(), []
        for d in directions:
            for r in rolls:
                hand = self.weapon_hand(self.weapon(S, fam, r, point=point, direction=d), fam)
                res = []
                for sw in (SWIVELS if swivels is None else swivels):
                    rep = self.rider._arm(pose.clone(), "r", hand, rs, sw)
                    res.append((rep["short_mm"] > 1.0, rep["wrist_deg"], sw))
                best = min(res)
                out.append((best[0], best[1], tuple(d), r, best[2]))
        out.sort()
        return out

    def hold(self, S, fam, grip_m, swivel, lean=None, twist=0.0, look=(0.0, None)):
        """The seated pose on S with the reins in the left fist and the right fist on the weapon's grip frame
        `grip_m` (world), the right elbow at `swivel`: (pose, report, weapon matrix)."""
        rider, c = self.rider, self.calib
        pose, rep = rider.body(S, lean=lean, twist=twist, look=look, digits=self.digits)
        rs = S.to_3x3()
        rep["arm_l"] = rider._arm(pose, "l", self.rein_hand(S, c["reins"]["roll"]), rs, c["reins"]["swivel"])
        w = self.from_grip(fam, grip_m)
        rep["arm_r"] = rider._arm(pose, "r", self.weapon_hand(w, fam), rs, swivel)
        return pose, rep, w

    # the horse posed by blending two source frames' bone transforms
    def horse_pose(self, action, frame):
        """The horse at `frame` of `action` from its rest pose (bones the action leaves out stay at rest)."""
        for pb in self.sc.horse.pose.bones:
            pb.matrix_basis = Matrix.Identity(4)
        return self.sc.horse_pose(action, frame)

    def horse_basis(self, action, frame):
        self.horse_pose(action, frame)
        return {pb.name: pb.matrix_basis.copy() for pb in self.sc.horse.pose.bones}

    def set_horse(self, basis):
        horse = self.sc.horse
        horse.animation_data.action = None
        for pb in horse.pose.bones:
            pb.matrix_basis = basis[pb.name]
        bpy.context.view_layer.update()
        return {pb.name: pb.matrix.copy() for pb in horse.pose.bones}

    def rein_hand(self, S, roll, axis=None):
        rs = S.to_3x3()
        p = REIN_FIST[0]
        z = Vector(self.calib["reins"]["axis"]) if axis is None else axis
        return frame_z(S @ p, rs @ z, roll, rs @ Vector((1.0, 0.0, 0.0))) @ self.sock_l.inverted()

    def follow(self, S, absorb):
        """The chest's bounce (absorb, radians) carried to the fists: a turn about the seat."""
        if not absorb:
            return Matrix.Identity(4)
        pivot = S @ self.rider.pelvis
        turn = Quaternion(S.to_3x3().col[0].normalized(), HANDS_FOLLOW * absorb).to_matrix().to_4x4()
        return Matrix.Translation(pivot) @ turn @ Matrix.Translation(-pivot)

    def pennant_frame(self, lance_m, S, swing=0.0):
        """The pennant at the lance's head, flying back (the saddle frame's +Y) square to the shaft, swung
        `swing` deg about the shaft."""
        a = lance_m.to_3x3().col[2].normalized()
        p = lance_m @ Vector((0.0, 0.0, LANCE_LEN - PENNANT_AT))
        out = S.to_3x3() @ Vector((0.0, 1.0, 0.0))
        out = Quaternion(a, math.radians(swing)) @ (out - a * out.dot(a)).normalized()
        return Matrix.Translation(p) @ Matrix((out, a.cross(out), a)).transposed().to_4x4()

    def load_calibration(self):
        """The calibration item 1 stored (data/ride.json): every state carries the same way."""
        self.calib = json.loads((DATA / "ride.json").read_text(encoding="utf-8"))["calibration"]
        return self.calib

    def calibrate(self, probes):
        """Once for every state that carries: the rein fist's turn and the weapon fist's turn about the
        shaft (per family), and each arm's elbow swivel, for the straightest wrist over the probe saddles
        (the horse at rest and samples of its gaits)."""
        rider, out = self.rider, {}
        bodies = [(S, th, rider.body(S, absorb=th, digits=self.digits)[0]) for S, th in probes]

        def worst(side, target):
            res = []
            for sw in SWIVELS:
                reps = [rider._arm(pose.clone(), side, self.follow(S, th) @ target(S), S.to_3x3(), sw)
                        for S, th, pose in bodies]
                res.append((max(r["short_mm"] for r in reps) > 1.0, max(r["wrist_deg"] for r in reps), sw))
            return min(res)

        best = min(worst("l", lambda S, r=r, a=a: self.rein_hand(S, r, a)) + (r, i)
                   for i, a in enumerate(REIN_FIST[1]) for r in ROLLS)
        out["reins"] = {"axis": tuple(round(v, 4) for v in REIN_FIST[1][best[4]]), "roll": best[3], "swivel": best[2],
                        "wrist_deg": round(best[1], 2), "short": best[0]}
        self.calib = out
        ths = [th for _S, th in probes]
        absorbs = (0.0, min(ths), max(ths))
        for fam in "AB":
            rows = []
            for i, d in enumerate(CARRY[fam][1]):          # each direction's best turn and swivel, then its crossings
                short, wrist, sw, r = min(worst("r", lambda S, r=r, d=d, fam=fam: self.weapon_hand(
                    self.weapon(S, fam, r, direction=d), fam)) + (r,) for r in ROLLS)
                out[fam] = {"direction": tuple(round(v, 4) for v in d), "roll": r, "swivel": sw,
                            "wrist_deg": round(wrist, 2), "short": short}
                rows.append((short, self.weapon_hits(fam, absorbs), wrist, i, dict(out[fam])))
            rows.sort(key=lambda t: t[:4])
            out[fam] = {**rows[0][4], "crossings": rows[0][1]}
        self.sc.horse_rest()
        print("## calibration", out)
        return out

    def weapon_hits(self, fam, absorbs=(0.0,)):
        """Triangle pairs where the carried weapon crosses the horse or its barding (at rest) or the rider
        (the fist left out; the chest at rest and at each bounce in `absorbs`)."""
        sc = self.sc
        hr = sc.horse_rest()
        obj = self.mace if fam == "A" else self.lance
        n = 0
        for k, th in enumerate(absorbs):
            pose, _rep, w = self.carry(self.s0, th, fam)
            bm.apply_rider(sc, pose)
            self.skirt.show(hr)
            obj.matrix_basis = w
            bpy.context.view_layer.update()
            grip = (pose.m["hand_r"] @ self.sock_r).translation
            n += crossings([obj], bm.tree_away(self.body, grip, 0.12))
            if k == 0:
                n += crossings([obj], tree_of([sc.horse_mesh] + self.barding_objects()))
        return n

    def carry(self, S, absorb, fam, lean=None, look=(0.0, None)):
        """The mounted carry pose on saddle frame S: the pose, its report and the props' matrices."""
        rider, c = self.rider, self.calib
        pose, rep = rider.body(S, lean=lean, look=look, absorb=absorb, digits=self.digits)
        rs, ride = S.to_3x3(), self.follow(S, absorb)
        left = ride @ self.rein_hand(S, c["reins"]["roll"])
        rep["arm_l"] = rider._arm(pose, "l", left, rs, c["reins"]["swivel"])
        w = ride @ self.weapon(S, fam, c[fam]["roll"])
        rep["arm_r"] = rider._arm(pose, "r", self.weapon_hand(w, fam), rs, c[fam]["swivel"])
        return pose, rep, w

    def props(self, pose, hp, S, fam, weapon_m, rear=None, swing=0.0):
        """The weapon where the fist holds it, the pennant, and the reins from the bit to the left fist."""
        rear = Matrix.Identity(4) if rear is None else rear
        grip = MACE_GRIP if fam == "A" else LANCE_GRIP
        w = pose.m["hand_r"] @ self.sock_r @ Matrix.Translation((0.0, 0.0, -grip)) if weapon_m is None else weapon_m
        fist = pose.m["hand_l"] @ self.sock_l
        reins = br.rein_path(rear @ hp["Head"] @ self.bit[1], rear @ hp["Head"] @ self.bit[-1], fist.translation, fist)
        return {"weapon": w, "pennant": self.pennant_frame(w, S, swing) if fam == "B" else None, "reins": reins,
                "fam": fam}

    def show(self, action, frame, pose, props, rear=None):
        """Pose the scene: the horse at `frame` of `action` (or, with action None, `frame` = its bones' basis),
        the rider, the weapon, the pennant, the reins, and the barding's skirt (props["skirt"]: its simulated hem
        points, Skirt.simulate; without them it hangs still, clear of the legs)."""
        sc = self.sc
        if action is None:
            self.set_horse(frame)
        else:
            self.horse_pose(action, frame)
        if rear is not None:
            sc.horse_tt.matrix_basis = rear
        bm.apply_rider(sc, pose)
        self.skirt.show({pb.name: pb.matrix.copy() for pb in sc.horse.pose.bones}, props.get("skirt"), hc.GROUND_Z)
        fam = props["fam"]
        self.mace.hide_render = fam != "A"
        self.lance.hide_render = self.pennant.hide_render = fam != "B"
        (self.mace if fam == "A" else self.lance).matrix_basis = props["weapon"]
        if fam == "B" and props["pennant"] is not None:
            self.pennant.matrix_basis = props["pennant"]
        self.reins.hide_render = props["reins"] is None
        if props["reins"] is not None:
            bm.set_reins(self.reins, props["reins"])
        bpy.context.view_layer.update()

    def objects(self):
        return ([self.sc.horse_mesh, self.barding, self.skirt.obj, self.tack, self.mace, self.lance, self.pennant, self.reins]
                + self.body)

    def barding_objects(self):
        """The barding: its shell and its skirt (for crossing checks)."""
        return [self.barding, self.skirt.obj]

    def gait_probes(self, actions, samples=(0, 8, 16, 24)):
        sc = self.sc
        probes = [(self.s0, 0.0)]
        for action in actions:
            saddles = [br.saddle_frame(sc.horse_pose(action, k), self.s0, self.torso_rest) for k in range(32)]
            absorb = br.absorb_pitch(saddles)
            probes += [(saddles[k], absorb[k]) for k in samples]
        sc.horse_rest()
        return probes


def crossings(objs, tree):
    return bm.crossings(objs, tree)


def pose_gap(a, b, worst=False):
    """The largest angle (deg) between the same bone's armature-space rotation in two poses (fingers left out)."""
    def ang(n):
        d = math.degrees(a.m[n].to_quaternion().rotation_difference(b.m[n].to_quaternion()).angle)
        return min(d, 360.0 - d)
    n = max((n for n in a.order if not n.startswith(("index", "middle", "ring", "pinky", "thumb"))), key=ang)
    return (round(ang(n), 1), n) if worst else round(ang(n), 1)


def horse_gap(a, b, worst=False):
    """The largest angle (deg) between the same horse bone's rotation in two poses (armature space)."""
    def ang(n):
        d = math.degrees(a[n].to_quaternion().rotation_difference(b[n].to_quaternion()).angle)
        return min(d, 360.0 - d)
    n = max(a, key=ang)
    return (round(ang(n), 1), n) if worst else round(ang(n), 1)


def blend_basis(a, b, w):
    """Bone transforms blended: translations lerped, rotations slerped the short way."""
    out = {}
    for n in a:
        ta, qa, _ = a[n].decompose()
        tb, qb, _ = b[n].decompose()
        if qa.dot(qb) < 0.0:
            qb = -qb
        out[n] = Matrix.Translation(ta.lerp(tb, w)) @ qa.slerp(qb, w).to_matrix().to_4x4()
    return out


def tree_of(objs):
    return bm.tree_of(objs)
