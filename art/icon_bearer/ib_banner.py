"""The Icon Bearer's banner as cloth (icon-helper; the author, 2026-09-27: "for the Icon Bearer, the standard he's carrying
should it not be the cross with the disks?"). Every state's builder runs it over the state's samples and saves the
cloth's lattice nodes per frame (ib_common.BANNER's lattice, in the standard's own space) beside the props; ib_common's
pose_banner shapes the render mesh from them, in the reviews and in the atlas.

Semi-rigid cloth, position-based (Verlet steps at about HZ a second):
- the lattice's top row pinned under the crossbar's front edge, in front of the pole, carried by the standard;
- gravity, and air drag toward the air's own speed (the walk and the run move him forward through still air, which
  the in-place samples leave out; a stiffened banner feels WIND_SHARE of his ground speed as a steady push, which
  presses it back toward the pole);
- distance constraints along the rows and the columns (no stretch), across each cell (shear) and between every second
  node (bending), so it swings as a sheet and does not crumple;
- in a loop, a weak spring toward its flat hang in the standard's frame (SHAPE_HZ), as a stiffened banner keeps its
  shape; none in a death, so it falls freely;
- colliders: the ground (with friction), the standard's pole (a capsule), and his body and gear as posed at the nearest
  sample (every visible mesh in one BVH: a node nearer than MARGIN to a surface, or behind it, goes out along its
  normal); the crossbar, as a stop: the cloth stays below its pinned top edge in the standard's frame, so it never
  folds over the bar (a death's landing would otherwise throw it over, through the bar and the finial); and a wall
  across the cloth's whole width at the pole's axis plane (round the pole's surface on the cloth's side within its
  radius): the cloth never goes behind the pole, as a stiffened bandon would not. In the walk and the run the air
  presses it back on the pole and the wall, flat, instead of wrapping it round the pole, so from the front the cross
  and discs stay whole; the lattice, coarser than the pole, would cut through it where wrapped. In a falling
  standard the cloth, flung back by the fall, lies flat against the wall, and it comes down first. As the standard
  lies down (LIE_TILT) the pole's margin narrows to LIE_MARGIN, so the cloth fits on the ground under it.
  ib_common.pose_banner keeps the finer render mesh off the pole besides.
A death lands the standard with +Y up, so the standard lies on the cloth: ib_deaths settles the lying standard on the
cloth's pinned edge and its ferrule.

Timing: a loop (walk, run, idle, blessing) is driven by a periodic fit of its samples at the carrier's game time, run
round CYCLES times after a still settle, the last kept; the small drift between its start and end is spread over the
cycle so the loop joins exactly. A death runs through its phases in order from the idle's phase 1, at its game time.
"""

import math

import bpy
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

import ib_common as ib
from ib_common import b1

HZ = 480.0
GRAVITY = np.array([0.0, 0.0, -9.81])
AIR = 6.0                   # 1/s: the cloth's drag toward the air it feels
WIND_SHARE = 0.35           # the share of the air's speed a stiffened banner feels as a steady push
ITERATIONS = 12
STIFFNESS = {"stretch": 1.0, "shear": 0.9, "bend": 0.8}
SHAPE_HZ = 1.0              # loops: the pull toward the flat hang in the standard's frame
MARGIN = {"body": 0.012, "pole": 0.012, "ground": 0.004}
FRICTION = 25.0             # 1/s: a node on the ground loses its speed along it
LIE_TILT = (30.0, 60.0)     # deg from upright over which the pole's margin narrows as the standard goes down
LIE_MARGIN = 0.004          # m: the pole's margin once it lies, the cloth under it on the ground
CYCLES, SETTLE_S = 6, 1.5


def constraints():
    """The lattice's rest positions, pinned row and distance constraints (node i, node j, rest length, stiffness)."""
    rest, uv, pin, faces = ib.banner_lattice()
    s = ib.BANNER["step"]
    at = {(int(round(v / s)), int(round(u / s))): i for i, (u, v) in enumerate(uv)}
    pairs = {}
    for f in faces:
        if len(f) == 4:
            for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
                pairs[tuple(sorted((f[a], f[b])))] = "stretch"
            for a, b in ((0, 2), (1, 3)):
                pairs.setdefault(tuple(sorted((f[a], f[b]))), "shear")
        else:
            for a, b in ((0, 1), (1, 2), (2, 0)):
                pairs[tuple(sorted((f[a], f[b])))] = "stretch"
    for (r, c), i in at.items():
        for dr, dc in ((0, 2), (2, 0)):
            if (r + dr, c + dc) in at:
                pairs.setdefault(tuple(sorted((i, at[(r + dr, c + dc)]))), "bend")
    keys = sorted(pairs)
    I, J = np.array([k[0] for k in keys]), np.array([k[1] for k in keys])
    L = np.linalg.norm(rest[J] - rest[I], axis=1)
    K = np.array([STIFFNESS[pairs[k]] for k in keys])
    return rest, pin, (I, J, L, K)


class Track:
    """The standard's world frame through time from its samples (dt s apart): positions by Catmull-Rom, turns by
    slerp; round the loop when `cyclic`, else held at the ends."""

    def __init__(self, mats, dt, cyclic):
        self.n, self.dt, self.cyclic = len(mats), dt, cyclic
        self.p = [m.translation.copy() for m in mats]
        self.q = [m.to_quaternion() for m in mats]
        for k in range(1, self.n):
            if self.q[k].dot(self.q[k - 1]) < 0.0:
                self.q[k].negate()
        if cyclic and self.q[0].dot(self.q[-1]) < 0.0:
            self.q[0].negate()
            for k in range(1, self.n):
                if self.q[k].dot(self.q[k - 1]) < 0.0:
                    self.q[k].negate()

    def _i(self, k):
        return k % self.n if self.cyclic else min(max(k, 0), self.n - 1)

    def at(self, t):
        s = t / self.dt
        k = math.floor(s)
        f = s - k
        p0, p1, p2, p3 = (self.p[self._i(k + d)] for d in (-1, 0, 1, 2))
        p = 0.5 * (2 * p1 + (-p0 + p2) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f
                   + (-p0 + 3 * p1 - 3 * p2 + p3) * f ** 3)
        q1, q2 = self.q[self._i(k)], self.q[self._i(k + 1)]
        if q1.dot(q2) < 0.0:
            q2 = -q2
        return Matrix.Translation(p) @ q1.slerp(q2, f).to_matrix().to_4x4()

    def sample(self, t):
        return self._i(int(round(t / self.dt)))


def collider(objs):
    """One BVH over the objects' world meshes as posed now (their evaluated triangles), with its box."""
    cos, tris, base = [], [], 0
    for o in objs:
        co, t = b1.ac.world_mesh(o)
        if len(t):
            cos.append(co)
            tris.append(t + base)
            base += len(co)
    co, t = np.vstack(cos), np.vstack(tris)
    return BVHTree.FromPolygons(co.tolist(), t.tolist(), all_triangles=True), co.min(0), co.max(0)


def pole_axis(m):
    """The pole's axis in the world under the standard's matrix m: butt and top, and its collision radius."""
    return (np.array(m @ ib.Vector((0.0, 0.0, -ib.ICON["grip_z"]))), np.array(m @ ib.Vector((0.0, 0.0, ib.ICON["bar_z"]))),
            ib.ICON["pole_r"] + MARGIN["pole"])


def simulate(mats, dt, cyclic, colliders, wind=(0.0, 0.0, 0.0), start=None, ground=None):
    """The banner over a state's samples: `mats` the standard's world matrices at its samples, `dt` s apart at game
    time; `colliders` per sample (collider(), or None); `wind` the air's speed in the world (m/s); `start` the lattice
    in icon space to start from (a death: the idle's phase 1; a loop starts flat and settles). Returns (per sample the
    lattice in icon space, (n_samples, n_nodes, 3), and a report)."""
    rest, pin, (I, J, L, K) = constraints()
    track = Track(mats, dt, cyclic)
    steps_per = max(1, int(round(dt * HZ)))
    h = dt / steps_per
    ground = b1.GROUND_Z + MARGIN["ground"] if ground is None else ground
    wind = np.asarray(wind, dtype=float) * WIND_SHARE
    inv_m = (~pin).astype(float)
    k_shape = (2 * math.pi * SHAPE_HZ) ** 2 if cyclic else 0.0
    z_top = ib.ICON["bar_z"] - ib.BANNER["hang"]    # the pinned top edge, under the crossbar
    far = -math.copysign(1.0, ib.BANNER["y"])       # the pole's far side from the cloth, along the standard's Y
    report = {"body_pushes": 0, "pole_pushes": 0, "bar_stops": 0, "wall_pushes": 0, "ground_contacts": 0,
              "max_speed_mps": 0.0}

    def world(m, pts):
        return pts @ np.array(m.to_3x3()).T + np.array(m.translation)

    m0 = track.at(0.0)
    x = world(m0, rest if start is None else np.asarray(start).reshape(-1, 3))
    xp = x.copy()

    def step(t, x, xp, air, shape):
        m = track.at(t + h)                  # the standard where the step ends, so a sample's cloth is at its time
        pin_pos = world(m, rest[pin])
        v = (x - xp) / h
        acc = GRAVITY + air * (wind - v)
        if shape:
            acc = acc + shape * (world(m, rest) - x)
        xn = x + v * h + acc * h * h
        xn[pin] = pin_pos
        for _ in range(ITERATIONS):
            d = xn[J] - xn[I]
            dist = np.maximum(np.linalg.norm(d, axis=1), 1e-9)
            wi, wj = inv_m[I], inv_m[J]
            ws = wi + wj
            corr = ((dist - L) / dist * K / np.where(ws > 0, ws, 1.0))[:, None] * d
            acc_c, cnt = np.zeros_like(xn), np.zeros(len(xn))
            np.add.at(acc_c, I, corr * wi[:, None])
            np.add.at(acc_c, J, -corr * wj[:, None])
            np.add.at(cnt, I, (ws > 0) * 1.0)
            np.add.at(cnt, J, (ws > 0) * 1.0)
            xn += 1.5 * acc_c / np.maximum(cnt, 1.0)[:, None]
            xn[pin] = pin_pos
        free = xn.copy()                     # before the colliders: a push moves a node but never throws it
        # how far the standard lies down: 0 up to LIE_TILT[0] from upright, 1 from LIE_TILT[1] (smoothly)
        rot, org = np.array(m.to_3x3()), np.array(m.translation)
        tilt = math.degrees(math.acos(min(1.0, max(-1.0, float(rot[2, 2])))))
        s = min(max((tilt - LIE_TILT[0]) / (LIE_TILT[1] - LIE_TILT[0]), 0.0), 1.0)
        s = s * s * (3.0 - 2.0 * s)
        # the pole's collision radius: its margin narrows to LIE_MARGIN as it lies down, so the cloth fits between the
        # lying pole and the ground
        a, b, r = pole_axis(m)
        r -= (MARGIN["pole"] - LIE_MARGIN) * s
        # the wall first: the cloth never goes behind the pole, across its whole width: nothing past the pole's axis
        # plane, or within the pole's radius past its surface on the cloth's side; a node there goes straight back to
        # it (so the pole never pushes a node aside through the cloth)
        loc = (xn - org) @ rot
        behind = far * loc[:, 1] + np.sqrt(np.maximum(r * r - loc[:, 0] ** 2, 0.0))       # > 0 past the wall
        wall = (behind > 0.0) & (loc[:, 2] > -ib.ICON["grip_z"]) & (loc[:, 2] < ib.ICON["bar_z"]) & ~pin
        if wall.any():
            loc[wall, 1] -= far * behind[wall]
            xn[wall] = loc[wall] @ rot.T + org
            report["wall_pushes"] += int(wall.sum())
        # then the pole: out of its capsule, square to its axis
        ab = b - a
        u = np.clip(((xn - a) @ ab) / (ab @ ab), 0.0, 1.0)
        c = a + u[:, None] * ab
        off = xn - c
        dist = np.linalg.norm(off, axis=1)
        hit = (dist < r) & ~pin
        if hit.any():
            out = -far * np.array(m.to_3x3().col[1])                     # a node on the axis: to the cloth's side
            dirs = np.where(dist[hit, None] > 1e-6, off[hit] / np.maximum(dist[hit], 1e-9)[:, None], out)
            xn[hit] = c[hit] + dirs * r
            report["pole_pushes"] += int(hit.sum())
        # the crossbar: nothing above the top edge's line, along the standard's axis
        up = np.array(m.to_3x3().col[2])
        over = (xn - np.array(m @ ib.Vector((0.0, 0.0, z_top)))) @ up
        high = (over > 0.0) & ~pin
        if high.any():
            xn[high] -= over[high, None] * up
            report["bar_stops"] += int(high.sum())
        # the body and his gear at the nearest sample: out along the surface's normal, on the side it came from
        col = colliders[track.sample(t)] if colliders else None
        if col is not None:
            bvh, lo, hi = col
            near = np.all((xn > lo - 0.1) & (xn < hi + 0.1), axis=1) & ~pin
            for i in np.nonzero(near)[0]:
                q, n, _f, _d = bvh.find_nearest(ib.Vector(xn[i]), 0.1)
                if q is None:
                    continue
                q, n = np.array(q), np.array(n)
                side = 1.0 if (x[i] - q) @ n >= 0.0 else -1.0
                if (xn[i] - q) @ (side * n) < MARGIN["body"]:
                    xn[i] = q + side * n * MARGIN["body"]
                    report["body_pushes"] += 1
        new_prev = x + (xn - free)           # the pushes carried into the last position: no speed from them
        # the ground, with friction
        low = xn[:, 2] < ground
        if low.any():
            xn[low, 2] = ground
            keep = math.exp(-FRICTION * h)
            new_prev[low, :2] = xn[low, :2] - (xn[low, :2] - x[low, :2]) * keep
            new_prev[low, 2] = ground
            report["ground_contacts"] += int(low.sum())
        report["max_speed_mps"] = max(report["max_speed_mps"], float(np.linalg.norm(xn - x, axis=1).max() / h))
        return xn, new_prev

    # settle: the first sample held still, heavily damped
    for s in range(int(SETTLE_S / h) if start is None else int(0.25 / h)):
        x, xp = step(0.0, x, xp, 8.0, k_shape)
    report["max_speed_mps"] = 0.0
    n = track.n
    out = []
    if cyclic:
        period = n * dt
        for _cycle in range(CYCLES - 1):
            for s in range(n * steps_per):
                x, xp = step(_cycle * period + s * h, x, xp, AIR, k_shape)
        rec = []
        for k in range(n + 1):
            m = mats[k % n]
            inv = np.array(m.inverted())
            rec.append(x @ inv[:3, :3].T + inv[:3, 3])
            if k < n:
                for s in range(steps_per):
                    x, xp = step(k * dt + s * h, x, xp, AIR, k_shape)
        drift = rec[n] - rec[0]
        out = [rec[k] - drift * k / n for k in range(n)]
        report["loop_drift_mm"] = round(float(np.linalg.norm(drift, axis=1).max()) * 1000, 1)
    else:
        for k in range(n):
            m = mats[k]
            inv = np.array(m.inverted())
            out.append(x @ inv[:3, :3].T + inv[:3, 3])
            if k < n - 1:
                for s in range(steps_per):
                    x, xp = step(k * dt + s * h, x, xp, AIR, 0.0)
    report["max_speed_mps"] = round(report["max_speed_mps"], 2)
    return np.array(out), report


def rows(nodes, digits=4):
    """The lattice per frame as the data keep it: a flat list of x, y, z per node, icon space."""
    return [[round(float(v), digits) for v in f.ravel()] for f in nodes]


def checks(ctx, icon, gear=()):
    """What the banner meets as posed now: triangle pairs with each visible body mesh and gear object and with the
    standard's rigid parts, and its lowest point above the ground (mm)."""
    ban = ib.banner_of(icon)
    out = {}
    for o in ib.visible_body(ctx) + [g for g in gear if not g.hide_render]:
        if o is ban:
            continue
        if n := ib.b2.overlap_count(ban, o):
            out[o.name] = n
    if n := ib.b2.overlap_count(ban, icon):
        out["standard"] = n
    low = float(b1.ac.world_mesh(ban)[0][:, 2].min())
    return {"meets": out, "low_mm": round((low - b1.GROUND_Z) * 1000, 1)}


def note(report, hits, n, unit, how):
    """The sheets' banner line."""
    joins = f"; the loop joins within {report['loop_drift_mm']} mm" if "loop_drift_mm" in report else ""
    return (f"Banner (ib_banner.py): a bandon in the team colour (shown in palette 1, red, as the game tints its neutral "
            f"field), the cross with four golden discs in gold, hung from the crossbar; semi-rigid cloth that {how}. It "
            f"meets him, his gear or the standard in {hits} of {n} {unit}{joins}.")


def body_colliders(ctx, n, pose_at, gear=()):
    """Per sample the body and gear as one collider: `pose_at(k)` poses sample k (body, digits, props)."""
    out = []
    for k in range(n):
        pose_at(k)
        objs = [o for o in ib.visible_body(ctx) + [g for g in gear if not g.hide_render]
                if o.type == "MESH" and not o.name.startswith(("IB_Banner", "IB_Icon"))]
        out.append(collider(objs))
    return out
