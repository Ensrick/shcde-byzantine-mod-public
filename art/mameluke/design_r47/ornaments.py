"""R47 lance ornaments: bigger, shaped by cloth physics (numpy solvers, as the Cataphract R54 cape and plume).

Author, 2026-10-05: "Make them a bit bigger, especially the tassel one, and they must have cloth physics."

Why not Blender cloth: measured on the Cataphract R54 canter, its wind pushes along face normals only and
coarse free cloth folds into bundles (shcde-byzantine-mod art/cataphract/review/canter_headwind_r54). The
models here follow that commit's `cape_pbd.py` (grid position-based cloth: gravity, drag toward the
relative wind plus a face-pressure term, Laplacian damping, distance/shear/bend constraints, tethers) and
`plume_chain.py` (damped chains with root stiffness). Both collide with the lance (shaft, socket, head).

A swallow-tail pennon 0.36 x 0.80 m (was 0.30 x 0.62), B streamer 0.30 x 1.30 m (was 0.26 x 1.00),
C tassel 0.42 m strands (R46 0.19; the author asked again for a bigger tassel after approving the pennons) under a
3.2 cm knop. Masks, materials and team node: design_r46.
States: 'standing' (still air, light 1 m/s breeze) and 'riding' (6 m/s canter headwind with flutter).
The rider faces -Y, so the relative air flows +Y.
"""
import math, random
import numpy as np
from mathutils import Vector
import pennons as pn

STATES = {'standing': {'wind': 1.0, 'flutter_deg': 12.0}, 'riding': {'wind': 6.0, 'flutter_deg': 6.0}}
FPS, SUB, ITERS, FRAMES = 40, 10, 6, 200
G = np.array([0, 0, -9.81])


def wind(state, tf):
    s = STATES[state]; fl = 2 * math.pi * tf / 16; slow = 2 * math.pi * tf / 128
    speed = s['wind'] * (1 - .15 * math.cos(slow))
    yaw = math.radians(s['flutter_deg'] * math.sin(fl) + 3 * math.sin(slow))
    pitch = math.radians(.6 * s['flutter_deg'] * math.sin(fl + 1.3))
    return speed * np.array([math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), math.sin(pitch)])


class Lance:
    """Capsule collision with the R42 lance in its local frame (z along the shaft)."""
    def __init__(self, lance):
        m = lance.matrix_world
        self.M = np.array(m); self.Mi = np.array(m.inverted())

    def radius(self, z):
        return np.where(z < 2.58, .020, np.where(z < 2.80, .028, np.where(z < 3.05, .036, 0.0)))

    def push(self, x):
        loc = x @ self.Mi[:3, :3].T + self.Mi[:3, 3]
        r = np.hypot(loc[:, 0], loc[:, 1]); rad = self.radius(loc[:, 2])
        hit = (loc[:, 2] > 0) & (loc[:, 2] < 3.05) & (r < rad)
        if hit.any():
            sc = rad[hit] / np.maximum(r[hit], 1e-6)
            loc[hit, 0] *= sc; loc[hit, 1] *= sc
            x = x.copy(); x[hit] = loc[hit] @ self.M[:3, :3].T + self.M[:3, 3]
        return x, int(hit.sum())


def pbd_grid(rest, Gi, pin, state, col, drag=3.2, pressure=2.0, damp=.15, k=(1.0, .6, .15)):
    """Settle a pinned cloth grid. rest (n,3); Gi (rows, cols) vertex indices; pin: pinned vertex ids."""
    n = len(rest); pin = np.asarray(pin); free = np.setdiff1d(np.arange(n), pin)
    def pairs(a, b): return np.c_[a.ravel(), b.ravel()]
    cs = [(np.r_[pairs(Gi[:, :-1], Gi[:, 1:]), pairs(Gi[:-1], Gi[1:])], k[0]),
          (np.r_[pairs(Gi[:-1, :-1], Gi[1:, 1:]), pairs(Gi[:-1, 1:], Gi[1:, :-1])], k[1]),
          (np.r_[pairs(Gi[:, :-2], Gi[:, 2:]), pairs(Gi[:-2], Gi[2:])], k[2])]
    sets = [(c, np.linalg.norm(rest[c[:, 0]] - rest[c[:, 1]], axis=1), kk) for c, kk in cs]
    invm = np.ones(n); invm[pin] = 0
    # Tethers: each vertex stays within its rest distance of the nearest pinned (hoist) vertex.
    d0 = np.linalg.norm(rest[:, None] - rest[pin][None], axis=2); anchor = pin[d0.argmin(1)]; tmax = d0.min(1)
    nb = [set() for _ in range(n)]
    for c, _, _ in sets[:1]:
        for a, b in c: nb[a].add(b); nb[b].add(a)
    nbr_idx = np.concatenate([sorted(s) for s in nb]); owner = np.repeat(np.arange(n), [len(s) for s in nb])
    cnt_nb = np.array([len(s) for s in nb])
    def normals(x):
        P = x[Gi]; du = np.gradient(P, axis=1); dv = np.gradient(P, axis=0); nn = np.cross(du, dv)
        nn /= np.maximum(np.linalg.norm(nn, axis=2, keepdims=True), 1e-9); out = np.zeros_like(x); out[Gi.ravel()] = nn.reshape(-1, 3); return out
    dt = 1 / FPS / SUB; x = rest.copy(); xp = x.copy(); contacts = 0
    for f in range(FRAMES):
        for s in range(SUB):
            tf = f + (s + 1) / SUB; w = wind(state, tf)
            v = (x - xp) / dt
            avg = np.zeros_like(v); np.add.at(avg, owner, v[nbr_idx]); avg /= cnt_nb[:, None]
            v = v - damp * (v - avg)
            nn = normals(x); vrel = w - v
            acc = G + drag * vrel + pressure * (vrel * nn).sum(1, keepdims=True) * nn
            xp = x.copy(); x = x + v * dt + acc * dt * dt; x[pin] = rest[pin]
            for _ in range(ITERS):
                dx = np.zeros_like(x); cnt = np.zeros(n)
                for c, L, kk in sets:
                    a, b = c[:, 0], c[:, 1]; d = x[b] - x[a]; ln = np.maximum(np.linalg.norm(d, axis=1), 1e-9)
                    wsum = invm[a] + invm[b]; ok = wsum > 0
                    corr = (kk * (ln - L) / ln / np.where(ok, wsum, 1))[:, None] * d * ok[:, None]
                    np.add.at(dx, a, corr * invm[a][:, None]); np.add.at(dx, b, -corr * invm[b][:, None])
                    np.add.at(cnt, a, ok * invm[a]); np.add.at(cnt, b, ok * invm[b])
                x = x + dx / np.maximum(cnt, 1)[:, None]; x[pin] = rest[pin]
                d = x[free] - x[anchor[free]]; ln = np.linalg.norm(d, axis=1); over = ln > tmax[free]
                if over.any(): x[free[over]] = x[anchor[free[over]]] + d[over] * (tmax[free[over]] / ln[over])[:, None]
            x, c_ = col.push(x); contacts += c_; x[pin] = rest[pin]
        assert np.isfinite(x).all(), 'cloth diverged'
    stretch = max(float((np.linalg.norm(x[c[:, 1]] - x[c[:, 0]], axis=1) / L).max()) for c, L, _ in sets[:1])
    return x, {'edge_stretch_max': stretch, 'lance_contacts': contacts}


def chains(roots_fn, rest, seg, state, col, drag=4.5, damp=.05, root_k=.35):
    """Strand chains (S, K, 3); node 0 follows roots_fn(x) -> (S,3) each substep; root stiffness keeps the fan."""
    S, K, _ = rest.shape; dt = 1 / FPS / SUB
    x = rest.copy(); xp = x.copy(); rest_dir = rest[:, 1] - rest[:, 0]
    for f in range(FRAMES):
        for s in range(SUB):
            tf = f + (s + 1) / SUB; w = wind(state, tf)
            v = (x - xp) / dt; v[:, 1:] -= damp * (v[:, 1:] - v[:, :-1])
            xp = x.copy(); x = x + v * dt + (G + drag * (w - v)) * dt * dt
            root, frame_dir = roots_fn(x)
            x[:, 0] = root
            for _ in range(ITERS):
                x[:, 1] += root_k * ((x[:, 0] + frame_dir) - x[:, 1])
                for kx in range(K - 1):
                    d = x[:, kx + 1] - x[:, kx]; ln = np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
                    corr = (ln - seg) / ln * d
                    if kx == 0: x[:, 1] -= corr
                    else: x[:, kx] += .5 * corr; x[:, kx + 1] -= .5 * corr
                x[:, 0] = root
            flat, _ = col.push(x.reshape(-1, 3)); x = flat.reshape(S, K, 3); x[:, 0] = root
        assert np.isfinite(x).all(), 'chain diverged'
    return x


def _grid_flag(lance, tag, hoist, fly, outline, mask, nu, nv, state, col):
    m, axis, trail, normal = pn._frame(lance)
    root = m @ Vector((0, 0, pn.TOP_Z - hoist)) + trail * .012
    rest, uvs = [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            U, V = outline(i / nu, j / nv, fly, hoist)
            rest.append(np.array(root + axis * V + trail * U)); uvs.append((U / fly, V / hoist))
    rest = np.array(rest); Gi = np.arange((nv + 1) * (nu + 1)).reshape(nv + 1, nu + 1)
    x, metrics = pbd_grid(rest, Gi, Gi[:, 0], state, col)
    faces = [(Gi[j, i], Gi[j, i + 1], Gi[j + 1, i + 1], Gi[j + 1, i]) for j in range(nv) for i in range(nu)]
    ob = pn._link(f'Mameluke_R47_{tag}_{state}', [Vector(p) for p in x], faces,
                  [pn._cloth_material(f'Mameluke_R47_{tag}_{state}_Cloth', mask)], uvs=uvs)
    sol = ob.modifiers.new('cloth thickness', 'SOLIDIFY'); sol.thickness = .0025; sol.offset = 0
    return ob, metrics


def swallowtail(lance, trim_rgb, state, col):
    hoist, fly, notch, band = .36, .80, .30, .12

    def outline(u, v, fly, hoist):
        return u * fly * (1 - notch * (1 - abs(2 * v - 1))), v * hoist

    def paint(X, Y):
        ivory = (X < band).astype(np.float32); gold = np.zeros_like(ivory)
        for cy in np.linspace(.045, hoist - .045, 4): gold = np.maximum(gold, pn._star(X, Y, band / 2, cy, .036))
        return ivory, np.maximum(gold, ((X > band) & (X < band + .009)).astype(np.float32))
    mask = pn._mask_image(f'Mameluke_R47_A_Mask_{state}', fly, hoist, paint)
    flag, metrics = _grid_flag(lance, 'A_Swallowtail', hoist, fly, outline, mask, 40, 18, state, col)
    return [flag, pn._rings(lance, (pn.TOP_Z - hoist + .004, pn.TOP_Z - .004), trim_rgb, f'R47A_{state}')], metrics


def streamer(lance, trim_rgb, state, col):
    hoist, fly = .30, 1.30

    def outline(u, v, fly, hoist):
        bottom = .97 * hoist * u
        return u * fly, bottom + v * (hoist - bottom)

    def paint(X, Y):
        bottom = .97 * hoist * (X / fly); local_h = np.maximum(hoist - bottom, 1e-4); centre = (hoist + bottom) / 2
        half = .11 * local_h + .005; stripe = (np.abs(Y - centre) < half).astype(np.float32)
        phase = np.mod(X, .10) - .05
        lozenge = ((np.abs(phase) / (half * 1.6) + np.abs(Y - centre) / (half * .8)) < 1).astype(np.float32)
        return stripe, np.maximum(lozenge * stripe, (X < .025).astype(np.float32))
    mask = pn._mask_image(f'Mameluke_R47_B_Mask_{state}', fly, hoist, paint)
    flag, metrics = _grid_flag(lance, 'B_Streamer', hoist, fly, outline, mask, 60, 14, state, col)
    return [flag, pn._rings(lance, (pn.TOP_Z - hoist + .004, pn.TOP_Z - .004), trim_rgb, f'R47B_{state}')], metrics


def tassel(lance, trim_rgb, state, col, strands=72, K=12, length=.42, seed=7):
    m = lance.matrix_world; rnd = random.Random(seed)
    tie = np.array(m @ Vector((0, 0, pn.TOP_Z - .012)))
    CORD, KNOP_R, WRAP, WRAP_R = .085, .032, .062, .024
    # Knop/cord: one heavy pendulum (tie -> knop centre), drag shared with the strand bundle.
    down = np.array([0, 0, -1.0]); knop = tie + down * (CORD + KNOP_R); kp = knop.copy(); dt = 1 / FPS / SUB
    t_ang = np.array([i * math.tau / strands + rnd.uniform(-.04, .04) for i in range(strands)])
    r_top = .020 + np.array([rnd.uniform(0, .004) for _ in range(strands)])
    r_bot = .072 + np.array([rnd.uniform(-.012, .014) for _ in range(strands)])
    L = length + np.array([rnd.uniform(-.035, .025) for _ in range(strands)])
    seg = (L / (K - 1))[:, None]

    def frame(d):
        d = d / np.linalg.norm(d); a = np.cross(d, [0, 1.0, 0]); a = a / np.linalg.norm(a) if np.linalg.norm(a) > 1e-6 else np.array([1.0, 0, 0])
        return d, a, np.cross(d, a)

    def bundle(knop_pos):
        d, a, b = frame(knop_pos - tie); top = knop_pos + d * WRAP
        side = np.cos(t_ang)[:, None] * a + np.sin(t_ang)[:, None] * b
        roots = top + side * r_top[:, None]
        spread = (side * (r_bot - r_top)[:, None] + d * L[:, None]); spread /= np.linalg.norm(spread, axis=1, keepdims=True)
        return roots, spread * seg
    roots0, fdir0 = bundle(knop)
    rest = roots0[:, None] + fdir0[:, None] * np.arange(K)[None, :, None]
    # Pendulum settle first (knop drag ~ strand bundle's), then strands follow its frame.
    for f in range(FRAMES):
        for s in range(SUB):
            w = wind(state, f + (s + 1) / SUB); v = (knop - kp) / dt
            kp = knop.copy(); knop = knop + v * dt + (G + 1.6 * (w - v)) * dt * dt
            dd = knop - tie; knop = tie + dd / np.linalg.norm(dd) * (CORD + KNOP_R)
    x = chains(lambda _x: bundle(knop), rest, seg, state, col)
    d, a, b = frame(knop - tie)
    verts, faces = [], []

    def ring_tube(pts, r0, r1, segs=5):
        base = len(verts); K_ = len(pts)
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, K_ - 1)] - pts[max(i - 1, 0)]); t = t / max(np.linalg.norm(t), 1e-9)
            u = np.cross(t, [0, 0, 1.0]); u = u / np.linalg.norm(u) if np.linalg.norm(u) > 1e-6 else np.array([1.0, 0, 0]); w2 = np.cross(t, u)
            r = r0 + (r1 - r0) * i / (K_ - 1)
            for k in range(segs):
                ang = k * math.tau / segs; verts.append(Vector(p + (u * math.cos(ang) + w2 * math.sin(ang)) * r))
        for i in range(K_ - 1):
            for k in range(segs):
                o = base + i * segs; faces.append((o + k, o + (k + 1) % segs, o + segs + (k + 1) % segs, o + segs + k))
    for sx in x: ring_tube(sx, .0040, .0026)
    strands_ob = pn._link(f'Mameluke_R47_C_Tassel_Strands_{state}', verts, faces, [pn._cloth_material(f'Mameluke_R47_C_Silk_{state}', None)])
    verts, faces = [], []
    ring_tube(np.array([tie, knop - d * KNOP_R]), .0042, .0042, 6)
    cord_ob = pn._link(f'Mameluke_R47_C_Cord_{state}', verts, faces, [pn._cloth_material(f'Mameluke_R47_C_Cord_{state}_Silk', None)])
    kv, kf = [], []
    for ring in range(9):
        th = math.pi * ring / 8; z = math.cos(th) * KNOP_R * 1.25; r = math.sin(th) * KNOP_R
        for k in range(16):
            ang = k * math.tau / 16; kv.append(Vector(knop - d * z + (a * math.cos(ang) + b * math.sin(ang)) * r))
    for ring in range(8):
        for k in range(16):
            o = ring * 16; kf.append((o + k, o + (k + 1) % 16, o + 16 + (k + 1) % 16, o + 16 + k))
    o = len(kv)
    for zc in (KNOP_R * .9, WRAP + .004):
        for k in range(16):
            ang = k * math.tau / 16; kv.append(Vector(knop + d * zc + (a * math.cos(ang) + b * math.sin(ang)) * WRAP_R))
    for k in range(16): kf.append((o + k, o + (k + 1) % 16, o + 16 + (k + 1) % 16, o + 16 + k))
    knop_ob = pn._link(f'Mameluke_R47_C_Knop_Wrap_{state}', kv, kf, [pn._metal(f'Mameluke_R47_C_Gold_{state}', trim_rgb, .30)])
    tilt = float(np.degrees(np.arccos(np.clip(np.dot(d, down), -1, 1))))
    tip = x[:, -1].mean(0) - x[:, 0].mean(0); stream = float(np.degrees(np.arctan2(tip[1], -tip[2])))
    return [strands_ob, cord_ob, knop_ob, pn._rings(lance, (pn.TOP_Z - .004,), trim_rgb, f'R47C_{state}')], \
        {'knop_tilt_from_vertical_deg': tilt, 'strand_stream_back_deg': stream}


VARIANTS = {'A_swallowtail': swallowtail, 'B_streamer': streamer, 'C_tassel': tassel}
