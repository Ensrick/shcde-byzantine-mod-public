"""R48 tassel: fanned out, each strand its own (author: "fan the tassel out a bit and make each strand a bit
more it's own thing so it's less like a thick noodle or wind chime hanging").

R47 strands all felt the same wind and drag and nothing kept them apart, so they moved as one bundle.
Changes, R47 -> R48:
- 96 thinner strands (64 -> 96; tube radius 4.0-2.6 mm -> 2.6-1.1 mm), 16 nodes each (12 -> 16) so they curve;
- each strand leaves the wrap at its own fan angle, 16-30 deg off the knop axis (R47: a 7 cm spread at the tip),
  held by root stiffness on its first two segments;
- per-strand drag (x0.7-1.35), length (-14% to +6%) and turbulence: a travelling gust per strand with its own
  phase, frequency and amplitude, so neighbours flutter differently;
- soft strand-to-strand repulsion (7 mm) from the third node down, so they cannot merge into a noodle.
Knop pendulum, cord, wrap, sizes and materials are R47's.
"""
import math, random
import numpy as np
from mathutils import Vector
import pennons as pn
import ornaments as o47

TURB = {'standing': .55, 'riding': 1.6}   # m/s, per-strand gust amplitude scale


def chains_individual(roots_fn, rest, seg, state, col, drag, amp, phase, freq, root_k=.45, root_k2=.15, damp=.04, dmin=.007):
    S, K, _ = rest.shape; dt = 1 / o47.FPS / o47.SUB
    x = rest.copy(); xp = x.copy(); kk = np.arange(K)[None, :, None]
    for f in range(o47.FRAMES):
        for s in range(o47.SUB):
            tf = f + (s + 1) / o47.SUB; t = tf / o47.FPS; w = o47.wind(state, tf)
            # travelling gust per strand: varies along the strand (k) and in time, its own phase/frequency
            ph = phase[:, None, :] + 2 * math.pi * freq[:, None, None] * t - .55 * kk
            turb = amp[:, None, None] * np.concatenate([np.sin(ph[..., :1]), np.sin(1.3 * ph[..., 1:2]), .6 * np.sin(.8 * ph[..., 2:3])], 2)
            v = (x - xp) / dt; v[:, 1:] -= damp * (v[:, 1:] - v[:, :-1])
            xp = x.copy(); x = x + v * dt + (o47.G + drag[:, None, None] * (w + turb - v)) * dt * dt
            root, fdir = roots_fn(x); x[:, 0] = root
            for _ in range(o47.ITERS):
                x[:, 1] += root_k * ((root + fdir) - x[:, 1])
                x[:, 2] += root_k2 * ((root + 2 * fdir) - x[:, 2])
                for k in range(K - 1):
                    d = x[:, k + 1] - x[:, k]; ln = np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
                    corr = (ln - seg) / ln * d
                    if k == 0: x[:, 1] -= corr
                    else: x[:, k] += .5 * corr; x[:, k + 1] -= .5 * corr
                x[:, 0] = root
            # soft repulsion between strands, node layer by node layer
            P = x[:, 2:]; D = P[:, None] - P[None]; dist = np.linalg.norm(D, axis=3)
            dist[np.arange(S), np.arange(S)] = 1.0
            close = dist < dmin
            if close.any():
                push = np.where(close, (dmin - dist) / np.maximum(dist, 1e-6) * .5, 0)[..., None] * D
                x[:, 2:] += push.sum(1) * .5
            flat, _ = col.push(x.reshape(-1, 3)); x = flat.reshape(S, K, 3); x[:, 0] = root
        assert np.isfinite(x).all(), 'chain diverged'
    return x


def tassel(lance, trim_rgb, state, col, strands=96, K=16, length=.42, seed=11):
    m = lance.matrix_world; rnd = random.Random(seed)
    tie = np.array(m @ Vector((0, 0, pn.TOP_Z - .012)))
    CORD, KNOP_R, WRAP, WRAP_R = .085, .032, .062, .024
    down = np.array([0, 0, -1.0]); knop = tie + down * (CORD + KNOP_R); kp = knop.copy(); dt = 1 / o47.FPS / o47.SUB
    U = lambda a, b, n=strands: np.array([rnd.uniform(a, b) for _ in range(n)])
    t_ang = np.arange(strands) * math.tau / strands + U(-.05, .05)
    r_top = .019 + U(0, .004)
    fan = np.radians(U(16, 30)); twist = np.radians(U(-8, 8))
    L = length * (1 + U(-.14, .06)); seg = (L / (K - 1))[:, None]
    drag = 4.5 * U(.7, 1.35)
    amp = TURB[state] * U(.6, 1.4); freq = U(1.2, 3.0); phase = np.stack([U(0, math.tau), U(0, math.tau), U(0, math.tau)], 1)

    def frame(d):
        d = d / np.linalg.norm(d); a = np.cross(d, [0, 1.0, 0]); a = a / np.linalg.norm(a) if np.linalg.norm(a) > 1e-6 else np.array([1.0, 0, 0])
        return d, a, np.cross(d, a)

    def bundle(knop_pos):
        d, a, b = frame(knop_pos - tie); top = knop_pos + d * WRAP
        radial = np.cos(t_ang)[:, None] * a + np.sin(t_ang)[:, None] * b
        tang = -np.sin(t_ang)[:, None] * a + np.cos(t_ang)[:, None] * b
        dirs = np.cos(fan)[:, None] * d + np.sin(fan)[:, None] * (np.cos(twist)[:, None] * radial + np.sin(twist)[:, None] * tang)
        return top + radial * r_top[:, None], dirs * seg
    for f in range(o47.FRAMES):
        for s in range(o47.SUB):
            w = o47.wind(state, f + (s + 1) / o47.SUB); v = (knop - kp) / dt
            kp = knop.copy(); knop = knop + v * dt + (o47.G + 1.6 * (w - v)) * dt * dt
            dd = knop - tie; knop = tie + dd / np.linalg.norm(dd) * (CORD + KNOP_R)
    roots0, fdir0 = bundle(knop)
    rest = roots0[:, None] + fdir0[:, None] * np.arange(K)[None, :, None]
    x = chains_individual(lambda _x: bundle(knop), rest, seg, state, col, drag, amp, phase, freq)
    d, a, b = frame(knop - tie)
    verts, faces = [], []

    def ring_tube(pts, r0, r1, segs=4):
        base = len(verts); n = len(pts)
        for i, p in enumerate(pts):
            t = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]; t = t / max(np.linalg.norm(t), 1e-9)
            u = np.cross(t, [0, 0, 1.0]); u = u / np.linalg.norm(u) if np.linalg.norm(u) > 1e-6 else np.array([1.0, 0, 0]); w2 = np.cross(t, u)
            r = r0 + (r1 - r0) * i / (n - 1)
            for k in range(segs):
                ang = k * math.tau / segs; verts.append(Vector(p + (u * math.cos(ang) + w2 * math.sin(ang)) * r))
        for i in range(n - 1):
            for k in range(segs):
                o = base + i * segs; faces.append((o + k, o + (k + 1) % segs, o + segs + (k + 1) % segs, o + segs + k))
    for sx in x: ring_tube(sx, .0026, .0011)
    strands_ob = pn._link(f'Mameluke_R48_C_Tassel_Strands_{state}', verts, faces, [pn._cloth_material(f'Mameluke_R48_C_Silk_{state}', None)])
    verts, faces = [], []
    ring_tube(np.array([tie, knop - d * KNOP_R]), .0042, .0042, 6)
    cord_ob = pn._link(f'Mameluke_R48_C_Cord_{state}', verts, faces, [pn._cloth_material(f'Mameluke_R48_C_Cord_{state}_Silk', None)])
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
    knop_ob = pn._link(f'Mameluke_R48_C_Knop_Wrap_{state}', kv, kf, [pn._metal(f'Mameluke_R48_C_Gold_{state}', trim_rgb, .30)])
    tips = x[:, -1]; centre = tips.mean(0); axis = centre - x[:, 0].mean(0); axis /= np.linalg.norm(axis)
    off = tips - centre; perp = off - (off @ axis)[:, None] * axis
    P = x[:, 2:]; dist = np.linalg.norm(P[:, None] - P[None], axis=3); dist[np.arange(len(x)), np.arange(len(x))] = 9
    metrics = {'knop_tilt_from_vertical_deg': float(np.degrees(np.arccos(np.clip(np.dot(d, down), -1, 1)))),
               'tip_spread_radius_rms_mm': float(np.sqrt((perp ** 2).sum(1).mean()) * 1000),
               'min_strand_gap_mm': float(dist.min() * 1000)}
    return [strands_ob, cord_ob, knop_ob, pn._rings(lance, (pn.TOP_Z - .004,), trim_rgb, f'R48C_{state}')], metrics


VARIANTS = {'C_tassel': tassel}
STATES, Lance = o47.STATES, o47.Lance
