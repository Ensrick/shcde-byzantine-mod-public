"""Skirt measurements on the evaluated (skinned) meshes, world space (Blender 4.4).

Every number is taken the same way on the base (before) and on a fix (after):
- lowest skirt / liner point above the review ground (mm; must be >= 0);
- skirt-to-leg intersections: intersecting triangle pairs between the skirt and the trousers and
  boots, against the standing (rest) baseline, and the deepest skirt vertex inside the trousers;
- edge strain of the skirt: stretch and compression of every skirt edge against its rest length;
- sheet area: skirt faces lying within 37 deg of horizontal with nothing under them (no leg, boot,
  body or ground within 60 mm straight below the face centre), in cm2. Cloth hanging freely has
  none, and cloth resting on a thigh or on the ground is supported; the disc between the knees is
  exactly this.
"""

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

GROUND_Z = -0.004
FLAT_NZ = 0.8          # |normal z| above this = within 37 deg of horizontal
SUPPORT_M = 0.06       # something within this distance straight below holds the cloth up
FREE_BELOW_Z = 0.87    # rest height below which the skirt hangs free of the hips
PINNED_M = 0.025       # a skirt triangle this close to the ground lies on it (under a leg, if it meets one)


def _world(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    try:
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        mw = np.array(ev.matrix_world)
        co = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        me.calc_loop_triangles()
        tris = np.empty(len(me.loop_triangles) * 3, dtype=np.int32)
        me.loop_triangles.foreach_get("vertices", tris)
    finally:
        ev.to_mesh_clear()
    return co, tris.reshape(-1, 3)


class SkirtMetrics:
    """Rest data for one open file; measure() reads the current evaluated pose."""

    def __init__(self, body, skirt_idx, legs, feet, liner=None, supports=()):
        self.body, self.legs, self.feet, self.liner = body, legs, feet, liner
        self.supports = list(supports)        # other meshes that can hold the cloth up (torso armour)
        self.idx = np.asarray(skirt_idx)
        inside = np.zeros(len(body.data.vertices), dtype=bool)
        inside[self.idx] = True
        self.mask = inside
        me = body.data
        me.calc_loop_triangles()
        tris = np.empty(len(me.loop_triangles) * 3, dtype=np.int32)
        me.loop_triangles.foreach_get("vertices", tris)
        tris = tris.reshape(-1, 3)
        self.tris = tris[inside[tris].all(axis=1)]
        rest_co = np.array([v.co[:] for v in me.vertices])
        # the sheet test looks at the free skirt only (below the hips), not the fitted part at the belt
        self.free = rest_co[self.tris].mean(axis=1)[:, 2] < FREE_BELOW_Z
        edges = np.array([tuple(e.vertices) for e in me.edges])
        self.edges = edges[inside[edges].all(axis=1)]
        rest = np.array([v.co[:] for v in me.vertices])
        self.rest_len = np.linalg.norm(rest[self.edges[:, 0]] - rest[self.edges[:, 1]], axis=1)
        ok = self.rest_len > 1e-6
        self.edges, self.rest_len = self.edges[ok], self.rest_len[ok]

    def skirt_co(self):
        return _world(self.body)[0][self.idx]

    def measure(self, heavy=True):
        co, _t = _world(self.body)
        out = {"skirt_low_mm": float((co[self.idx, 2].min() - GROUND_Z) * 1000)}
        if self.liner is not None:
            lco, ltris = _world(self.liner)
            out["liner_low_mm"] = float((lco[:, 2].min() - GROUND_Z) * 1000)
        cur = np.linalg.norm(co[self.edges[:, 0]] - co[self.edges[:, 1]], axis=1)
        ln = cur / self.rest_len - 1.0
        out["stretch_max"] = float(ln.max())
        out["stretch_mm_max"] = float((cur - self.rest_len).max() * 1000)      # absolute: short edges inflate ratios
        out["compress_max"] = float(-ln.min())
        out["strain_p99"] = float(np.percentile(np.abs(ln), 99))
        worst = self.edges[int(ln.argmax())]
        out["stretch_where"] = [int(worst[0]), int(worst[1])]
        if not heavy:
            return out
        legs_co, legs_tris = _world(self.legs)
        feet_co, feet_tris = _world(self.feet)
        tree_legs = BVHTree.FromPolygons(legs_co.tolist(), legs_tris.tolist(), all_triangles=True)
        tree_feet = BVHTree.FromPolygons(feet_co.tolist(), feet_tris.tolist(), all_triangles=True)
        tree_skirt = BVHTree.FromPolygons(co.tolist(), self.tris.tolist(), all_triangles=True)
        pairs = tree_skirt.overlap(tree_legs)
        out["leg_pairs"] = len(pairs)
        # pairs where the cloth is not lying on the ground (pinned under a leg on the ground is expected)
        tri_z = co[self.tris].mean(axis=1)[:, 2] - GROUND_Z
        out["leg_pairs_free"] = int(sum(1 for i, _j in pairs if tri_z[i] > PINNED_M))
        out["boot_pairs"] = len(tree_skirt.overlap(tree_feet))
        if self.liner is not None:
            tree_liner = BVHTree.FromPolygons(lco.tolist(), ltris.tolist(), all_triangles=True)
            out["liner_leg_pairs"] = len(tree_liner.overlap(tree_legs))
        depth, depth_free, inside = 0.0, 0.0, 0
        for p in co[self.idx]:
            hit = tree_legs.find_nearest(p, 0.08)
            if hit[0] is None:
                continue
            loc, nrm, _i, dist = hit
            if (p - np.array(loc)) @ np.array(nrm) < 0.0:
                inside += 1
                depth = max(depth, dist)
                if p[2] - GROUND_Z > PINNED_M:
                    depth_free = max(depth_free, dist)
        out["leg_depth_mm"] = depth * 1000
        out["leg_depth_free_mm"] = depth_free * 1000
        out["leg_inside_vertices"] = inside
        # unsupported near-horizontal skirt area (the "disc"): nothing straight below within SUPPORT_M
        a, b, c = co[self.tris[:, 0]], co[self.tris[:, 1]], co[self.tris[:, 2]]
        cr = np.cross(b - a, c - a)
        area = 0.5 * np.linalg.norm(cr, axis=1)
        nz = np.abs(cr[:, 2]) / np.maximum(2 * area, 1e-12)
        centre = (a + b + c) / 3.0
        flat = np.where((nz > FLAT_NZ) & (centre[:, 2] - GROUND_Z > SUPPORT_M) & self.free)[0]
        body_rest = np.ones(len(co), dtype=bool)
        body_rest[self.idx] = False
        keep_tris = _t[body_rest[_t].all(axis=1)]
        trees = [tree_legs, tree_feet]
        if len(keep_tris):
            trees.append(BVHTree.FromPolygons(co.tolist(), keep_tris.tolist(), all_triangles=True))
        for obj in self.supports:
            sco, stris = _world(obj)
            trees.append(BVHTree.FromPolygons(sco.tolist(), stris.tolist(), all_triangles=True))
        down = (0.0, 0.0, -1.0)
        sheet = 0.0
        for i in flat:
            p = centre[i] + np.array((0.0, 0.0, -0.002))
            if not any(t.ray_cast(p, down, SUPPORT_M)[0] is not None for t in trees):
                sheet += area[i]
        out["sheet_cm2"] = sheet * 1e4
        return out


def jumps(skirt, legs, pairs, gain=1.5):
    """Pose-to-pose motion of every skirt vertex against the motion of the nearest trousers vertex (at
    the first pose of the pair). skirt (F, n, 3) and legs (F, m, 3) are world positions; pairs are
    (a, b) frame indices. Per pair: the largest excess |d skirt| - gain * |d trousers| (mm), and over
    all pairs the number of vertex moves with an excess above 10 mm."""
    out, over = [], 0
    for a, b in pairs:
        s0, s1, l0, l1 = skirt[a], skirt[b], legs[a], legs[b]
        near = np.empty(len(s0), dtype=np.int64)
        for k in range(0, len(s0), 64):                   # nearest trousers vertex, in blocks
            d2 = ((s0[k:k + 64, None, :] - l0[None, :, :]) ** 2).sum(axis=2)
            near[k:k + 64] = d2.argmin(axis=1)
        ds = np.linalg.norm(s1 - s0, axis=1)
        dt = np.linalg.norm(l1[near] - l0[near], axis=1)
        ex = (ds - gain * dt) * 1000
        i = int(ex.argmax())
        over += int((ex > 10.0).sum())
        out.append({"pair": [int(a), int(b)], "excess_mm": float(ex[i]), "skirt_mm": float(ds[i] * 1000),
                    "trousers_mm": float(dt[i] * 1000), "vertex": i})
    worst = max(out, key=lambda r: r["excess_mm"]) if out else None
    return {"worst": worst, "moves_over_10mm": over, "pairs": out}


def widths(skirt_co, ppm):
    """Skirt extent in px at the game camera: facing 3 (front) sees world x, facing 1 (side) world y."""
    return {"g3_px": float(np.ptp(skirt_co[:, 0]) * ppm), "g1_px": float(np.ptp(skirt_co[:, 1]) * ppm)}


def summarize(rows, loop_seam=None):
    """Per-state summary of per-frame measure() rows."""
    keys = rows[0].keys()
    out = {}
    for k in keys:
        vals = np.array([r[k] for r in rows], dtype=float)
        if k.endswith("low_mm"):
            out[k] = {"min": float(vals.min()), "frame": int(vals.argmin())}
        else:
            out[k] = {"max": float(vals.max()), "frame": int(vals.argmax()), "mean": float(vals.mean())}
    if loop_seam is not None:
        out["loop_seam_mm"] = loop_seam
    return out
