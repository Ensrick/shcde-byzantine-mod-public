"""Rigid / hanging partition of horse barding by geometry, and the rigid rig that fastens the resting parts.

Author (2026-10-06): "make the armor resting on the surfaces of the top of the horse rigid (like they're securely
fastened/rigged) and then let the hanging parts hang naturally."

REUSABLE: `rigid_barding()` is the single entry point (pure numpy, no Blender). It takes the barding vertices at one
reference phase, the horse body vertices at every phase and the body faces, and returns which barding vertices are
rigid plus their per-phase positions. The Cataphract port only has to pass its own arrays.

Rule (all at the reference phase):
  1. Each barding vertex x is projected to the nearest point p of the horse body surface, excluding leg triangles
     (`exclude_body_vertices`: the Mameluke passes body vertices with upper+lower leg weight > .5; shoulder and haunch
     tops are trunk-weighted and stay), with the smooth surface normal n at p (vertex normals interpolated with the
     barycentric coordinates of p).
  2. x is RIGID when it rests on a top surface:
        |x - p| <= max_gap  and  n_z >= min_normal_z  and  x_z >= widest-line z of the trunk at x_y.
     The widest line: in 20 mm slices along the body (y), the z of the non-leg body vertex with the largest |x|.
     n_z >= 0 means the surface faces upward or horizontally outward. Together: back, croup, withers, neck top and the
     tops of the shoulders and haunches. `force` adds vertices that must be rigid regardless (the Mameluke passes its
     neck-weighted vertices, "neck static").
     R51f (hind): `min_normal_z=None` drops the normal test. The rear slope over the buttocks faces backward, so an
     upward-normal test misses it. The hind then uses proximity plus height above the trunk's widest line only, with
     a generous `max_gap` so parts sitting off the body at rest are included and snapped to `offset`. `widest_exclude`
     lets a caller compute the widest line from other vertices; including the thighs was tried and rejected
     (11 thigh-side vertices up to 31 mm inside the swinging legs). `widest_floor=(y_from, z)` keeps the line from
     dropping below z behind y_from: the Mameluke hind uses the hindquarters' widest point (y 0.30, z 1.128), because
     the trunk slices behind the haunch are only the tail root and their line falls onto the buttocks/thighs.
     `widest_level=(y_from, z)` replaces the line by one level z behind y_from. The Mameluke R51f hind uses one level at
     the hindquarters' widest point (z 1.128) for the whole piece: per-slice lines rose to z 1.22 at y 0.45-0.55 and
     left the flying rump curtain (R51e, up to 105 mm off the horse) below them.
  3. A rigid vertex is fastened to its bound triangle: at phase k its position is the same barycentric point of the
     deformed triangle plus `offset` along the surface normal averaged over the trunk vertices within `normal_radius`
     of the anchor (Gaussian weights; a single triangle's normal flips where the skinned horse folds, e.g. the spine
     crease at gallop phase 8). It follows the galloping horse exactly and stays `offset` outside the surface.
     `keep_tangent=True` (R51f): each rigid vertex also keeps its rest TANGENTIAL offset from its anchor (the part of
     x - p in the anchor's tangent plane), rotated each phase with the smoothed normal. Without it, vertices sitting
     off the body whose nearest point is the same triangle edge or corner snap onto ONE point. R51f had zero-length
     edges and degenerate cloth-boundary triangles, and the cloth exploded on the first step.
     A float `keep_tangent` (metres) compresses the kept tangent smoothly: |t| -> tau * tanh(|t| / tau). It stays
     monotone, so vertices remain distinct, but the vertex can sit at most about sqrt(offset^2 + tau^2) from the body.
     Uncompressed tangents kept rest-pose outliers up to 88.6 mm off the horse (R51f lift-off gate).
  4. Envelope: the offset of each rigid vertex is a per-vertex CONSTANT (the same at every phase, so the piece stays
     rigid): max(offset, highest point of the whole body (legs included) lying within `clear_radius` of the normal
     line through the anchor, at any phase, + `clear_margin`). This lifts the shell over folds such as the hip crease
     that rises about 50 mm above the croup at gallop phase 8. 0 disables it (default). Tried on the Mameluke R51d with
     40 mm / 8 mm: it raised 48 hind vertices by up to 140 mm (side normals reach the thighs) and failed the self-check,
     so it is OFF in the R51d bake.
  Everything else hangs (cloth), pinned at its boundary to the rigid vertices by the caller.

CLI for the Mameluke R51d (py -3): writes D:/.../rigid_partition_r51d.npz and rigid_partition_r51d.json here.
"""
import json
from pathlib import Path
import numpy as np


def triangulate(faces):
    tris, owner = [], []
    for fi, f in enumerate(faces):
        for k in range(1, len(f) - 1): tris.append((f[0], f[k], f[k + 1])); owner.append(fi)
    return np.array(tris, dtype=np.int64), np.array(owner)


def vertex_normals(P, tris):
    a, b, c = P[tris[:, 0]], P[tris[:, 1]], P[tris[:, 2]]
    fn = np.cross(b - a, c - a); N = np.zeros_like(P)
    for k in range(3): np.add.at(N, tris[:, k], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def closest_on_triangles(X, P, tris, chunk=24):
    """Nearest point of each X on the triangle set. Returns (triangle index, barycentric (n,3), point, distance)."""
    A, B, C = P[tris[:, 0]][None], P[tris[:, 1]][None], P[tris[:, 2]][None]
    AB, AC = B - A, C - A
    out_t = np.empty(len(X), dtype=np.int64); out_w = np.empty((len(X), 3)); out_p = np.empty((len(X), 3)); out_d = np.empty(len(X))
    for s in range(0, len(X), chunk):
        p = X[s:s + chunk][:, None, :]
        ap, bp, cp = p - A, p - B, p - C
        d1, d2 = (AB * ap).sum(-1), (AC * ap).sum(-1)
        d3, d4 = (AB * bp).sum(-1), (AC * bp).sum(-1)
        d5, d6 = (AB * cp).sum(-1), (AC * cp).sum(-1)
        va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
        den = va + vb + vc; den = np.where(np.abs(den) < 1e-30, 1e-30, den)
        v, w = vb / den, vc / den; u = 1 - v - w                             # interior (lowest priority)
        def put(mask, uu, vv, ww):
            nonlocal u, v, w
            u, v, w = np.where(mask, uu, u), np.where(mask, vv, v), np.where(mask, ww, w)
        e = 1e-30
        t = (d4 - d3) / np.where(np.abs((d4 - d3) + (d5 - d6)) < e, e, (d4 - d3) + (d5 - d6))
        put((va <= 0) & (d4 - d3 >= 0) & (d5 - d6 >= 0), 0 * t, 1 - t, t)                   # edge BC
        t = d2 / np.where(np.abs(d2 - d6) < e, e, d2 - d6); put((vb <= 0) & (d2 >= 0) & (d6 <= 0), 1 - t, 0 * t, t)   # AC
        put((d6 >= 0) & (d5 <= d6), 0 * d6, 0 * d6, 1 + 0 * d6)                              # vertex C
        t = d1 / np.where(np.abs(d1 - d3) < e, e, d1 - d3); put((vc <= 0) & (d1 >= 0) & (d3 <= 0), 1 - t, t, 0 * t)   # AB
        put((d3 >= 0) & (d4 <= d3), 0 * d3, 1 + 0 * d3, 0 * d3)                              # vertex B
        put((d1 <= 0) & (d2 <= 0), 1 + 0 * d1, 0 * d1, 0 * d1)                                # vertex A (highest)
        q = u[..., None] * A + v[..., None] * B + w[..., None] * C
        dist = np.linalg.norm(p - q, axis=-1); k = dist.argmin(1); r = np.arange(len(k))
        out_t[s:s + chunk] = k; out_w[s:s + chunk] = np.stack([u[r, k], v[r, k], w[r, k]], 1)
        out_p[s:s + chunk] = q[r, k]; out_d[s:s + chunk] = dist[r, k]
    return out_t, out_w, out_p, out_d


def rigid_barding(ref_barding, body_phases, body_faces, exclude_body_vertices=None, ref_phase=0,
                  offset=.032, max_gap=.075, min_normal_z=0., force=None, normal_radius=.06, clear_radius=0.,
                  clear_margin=.008, extra_offset=None, widest_exclude=None, widest_floor=None, widest_level=None,
                  keep_tangent=False):
    """Partition barding vertices into rigid (resting on a top surface) and hanging, and rig the rigid ones.

    ref_barding   (n,3)    barding vertices at the reference phase (world)
    body_phases   (k,m,3)  horse body vertices per phase (world), same topology every phase
    body_faces    list     body polygons (vertex index lists)
    exclude_body_vertices  bool (m,) body vertices the armour may not rest on / bind to (e.g. lower legs)
    force         bool (n,) vertices that are rigid regardless of the rule
    Returns dict: rigid (n,) bool, positions (k,n,3) (NaN for hanging vertices), stats.
    """
    tris, _ = triangulate(body_faces)
    if exclude_body_vertices is not None: tris = tris[~exclude_body_vertices[tris].any(1)]
    P0 = body_phases[ref_phase]; N0 = vertex_normals(P0, tris)
    t, bw, p, d = closest_on_triangles(ref_barding, P0, tris)
    n = (bw[:, :, None] * N0[tris[t]]).sum(1); n /= np.linalg.norm(n, axis=1, keepdims=True)
    side = ((ref_barding - p) * n).sum(1)
    trunk = np.ones(len(P0), bool) if exclude_body_vertices is None else ~exclude_body_vertices
    wide_src = trunk if widest_exclude is None else ~widest_exclude
    Q = P0[wide_src]; edges = np.arange(Q[:, 1].min(), Q[:, 1].max() + .02, .02); bins = np.digitize(Q[:, 1], edges)
    zw = {b: Q[bins == b][np.abs(Q[bins == b][:, 0]).argmax(), 2] for b in np.unique(bins)}
    xb = np.clip(np.digitize(ref_barding[:, 1], edges), min(zw), max(zw))
    widest = np.array([zw.get(b, zw[min(zw, key=lambda k: abs(k - b))]) for b in xb])
    if widest_floor is not None:                                  # (y_from, z): behind y_from the line never drops below z
        y_from, z_floor = widest_floor; widest = np.where(ref_barding[:, 1] >= y_from, np.maximum(widest, z_floor), widest)
    if widest_level is not None:                                  # (y_from, z): one level for the whole region behind y_from
        y_from, z_level = widest_level; widest = np.where(ref_barding[:, 1] >= y_from, z_level, widest)
    up = np.ones(len(d), bool) if min_normal_z is None else n[:, 2] >= min_normal_z
    rigid = (d <= max_gap) & up & (ref_barding[:, 2] >= widest)
    by_rule = rigid.copy()
    if force is not None: rigid |= force
    pos = np.full((len(body_phases), len(ref_barding), 3), np.nan)
    ids = np.where(trunk)[0]; anchors = p[rigid]
    nbr = []
    for a in anchors:
        dd = np.linalg.norm(P0[ids] - a, axis=1); m = dd < normal_radius
        if m.sum() < 3: m = dd <= np.sort(dd)[2]
        nbr.append((ids[m], np.exp(-(dd[m] / (normal_radius / 2)) ** 2)))
    frames = []
    for k, Pk in enumerate(body_phases):
        Nk = vertex_normals(Pk, tris); tri = tris[t[rigid]]; w = bw[rigid]
        pt = (w[:, :, None] * Pk[tri]).sum(1)
        nk = np.array([(wj[:, None] * Nk[j]).sum(0) for j, wj in nbr]); nk /= np.linalg.norm(nk, axis=1, keepdims=True)
        frames.append((pt, nk))
    off = np.full(int(rigid.sum()), offset)
    if clear_radius > 0:
        for (pt, nk), Pk in zip(frames, body_phases):
            for s in range(0, len(pt), 64):
                dv = Pk[None, :, :] - pt[s:s + 64, None, :]; h = (dv * nk[s:s + 64, None, :]).sum(-1)
                lat = np.linalg.norm(dv - h[..., None] * nk[s:s + 64, None, :], axis=-1)
                hh = np.where((lat < clear_radius) & (h > 0) & (h < .2), h, -1.).max(1)
                off[s:s + 64] = np.maximum(off[s:s + 64], hh + clear_margin)
    if extra_offset is not None: off = off + extra_offset[rigid]          # per-vertex constant (see local_lift)
    nrm = np.full_like(pos, np.nan)
    tang = None
    if keep_tangent:
        n0 = frames[ref_phase][1]; rel = ref_barding[rigid] - frames[ref_phase][0]
        tang = rel - (rel * n0).sum(1)[:, None] * n0                  # rest tangential offset from the anchor
        if not isinstance(keep_tangent, bool):                        # smooth cap: |t| -> tau * tanh(|t| / tau)
            tau = float(keep_tangent); m = np.linalg.norm(tang, axis=1)
            tang = tang * (tau * np.tanh(m / tau) / np.maximum(m, 1e-12))[:, None]
    for k, (pt, nk) in enumerate(frames):
        tk = 0.
        if tang is not None:                                          # rotate tang with the normal (Rodrigues, n0 -> nk)
            n0 = frames[ref_phase][1]; ax = np.cross(n0, nk); s = np.linalg.norm(ax, axis=1); c = (n0 * nk).sum(1)
            ax = ax / np.maximum(s, 1e-12)[:, None]
            tk = tang * c[:, None] + np.cross(ax, tang) * s[:, None] + ax * (ax * tang).sum(1)[:, None] * (1 - c)[:, None]
        pos[k, rigid] = pt + tk + off[:, None] * nk; nrm[k, rigid] = nk
    move = np.linalg.norm(pos[ref_phase, rigid] - ref_barding[rigid], axis=1)
    stats = {'rule': {'max_gap_m': max_gap, 'min_normal_z': min_normal_z, 'offset_m': offset, 'ref_phase': ref_phase, 'normal_radius_m': normal_radius,
                      'clear_radius_m': clear_radius, 'clear_margin_m': clear_margin},
             'envelope_offset_mm': {'raised_vertices': int((off > offset + 1e-9).sum()), 'max': float(off.max() * 1000), 'mean': float(off.mean() * 1000)},
             'vertices': int(len(ref_barding)), 'rigid_by_rule': int(by_rule.sum()), 'forced_extra': int((rigid & ~by_rule).sum()),
             'rigid': int(rigid.sum()), 'hanging': int((~rigid).sum()),
             'rigid_ref_gap_mm': [float(d[rigid].min() * 1000), float(d[rigid].max() * 1000)],
             'rigid_ref_signed_side_min_mm': float(side[rigid].min() * 1000),
             'rigid_move_to_rig_at_ref_mm': {'max': float(move.max() * 1000), 'mean': float(move.mean() * 1000)}}
    return {'rigid': rigid, 'by_rule': by_rule, 'positions': pos, 'normals': nrm, 'gap': d, 'normal_z': n[:, 2], 'stats': stats}


def local_lift(ref_barding, rigid, centre, radius, amount):
    """Smooth local extra offset (R51e): amount * (1 - (r/radius)^2)^2 for rigid vertices within `radius` of `centre`
    (distance measured at the reference phase), exactly 0 outside; pass the result as rigid_barding(extra_offset=...)."""
    r = np.linalg.norm(ref_barding - np.asarray(centre)[None], axis=1) / radius
    return np.where(rigid & (r < 1), amount * np.clip(1 - r * r, 0, 1) ** 2, 0.)


def signed_depths(X, P, faces, exclude=None):
    """Approximate signed distance of points to the body (negative = inside) via the nearest triangle and its smooth normal."""
    tris, _ = triangulate(faces)
    if exclude is not None: tris = tris[~exclude[tris].any(1)]
    N = vertex_normals(P, tris); t, bw, p, d = closest_on_triangles(X, P, tris)
    n = (bw[:, :, None] * N[tris[t]]).sum(1)
    return np.sign(((X - p) * n).sum(1)) * d


if __name__ == '__main__':
    import sys
    H = Path(__file__).resolve().parent; W = Path('D:/CodexArt/shcde-mameluke-design/design_r51')
    args = dict(a.split('=', 1) for a in sys.argv[1:])
    OUT = args.get('out', 'r51d')
    # R51d (both pieces) / R51f front: max_gap 50 mm, n_z >= 0.1, legs (upper+lower) excluded, offset 32 mm.
    # R51f hind (out=r51f): max_gap HIND_GAP (default 150 mm), no normal test, bind to non-lower-leg triangles,
    # widest line of the hindquarters from all non-lower-leg vertices.
    MAX_GAP = float(args.get('max_gap', '.05')); MIN_NZ = float(args.get('min_normal_z', '.1')); OFFSET = float(args.get('offset', '.032'))
    CLEAR = float(args.get('clear_radius', '0')); HIND_GAP = float(args.get('hind_gap', '.15'))
    cap = np.load(W / 'capture.npz'); fw = np.load(W / 'capture_fitted.npz'); hw = np.load(W / 'horse_weights.npz')
    faces = json.loads((W / 'capture_topology.json').read_text())['collider_faces']['Horse']
    body = cap['collider_Horse']; legs_all = (hw['lower_leg'] + hw['upper_leg']) > .5; lower_only = hw['lower_leg'] > .5
    out = {}; report = {'source': f'{OUT}: rigid_partition.rigid_barding on the Mameluke gallop capture', 'body_excluded': 'legs (upper + lower leg weight > .5)'}
    for n in ('Cataphract_R6_Front_Quarter_Armor', 'Cataphract_R7_Hind_Quarter_Armor'):
        a = n.split('_')[1]
        neck = sum(fw[f'w_{a}_{b}'] for b in ('Neck1', 'Neck2', 'Neck3', 'Head') if f'w_{a}_{b}' in fw.files) > .5
        if OUT == 'r51f' and a == 'R7':
            # Thigh-inclusive variant (lower legs only excluded) was rejected: its widest line sits on the thighs and 11
            # thigh-side vertices went up to 31 mm inside the swinging legs. Trunk widest line + trunk binding kept.
            # Hindquarters' widest line: the non-leg vertex with the largest |x| over y 0.1-0.8 (the haunch). Behind it the
            # per-slice trunk line falls onto the tail root (|x| 0.08 m, z down to 0.61), so it is floored at that height.
            T = body[0][~legs_all]; hq = T[(T[:, 1] > .1) & (T[:, 1] < .8)]; w = hq[np.abs(hq[:, 0]).argmax()]
            # One level for the hind piece (author: "down to the widest line of the hindquarters"): per-slice trunk lines
            # rise to z 1.22 at y 0.45-0.55 (thighs excluded) and left the flying rump curtain below them.
            r = rigid_barding(fw['fitted_' + n][0], body, faces, legs_all, 0, OFFSET, HIND_GAP, None, neck, clear_radius=CLEAR,
                              widest_level=(-1., float(w[2])), keep_tangent=float(args.get('tangent_cap', '.015')))
            r['stats']['hindquarter_widest_point'] = w.round(3).tolist()
            r['stats']['rule_note'] = 'R51f hind: proximity + above the trunk widest line, no normal test; legs excluded'
        else:
            r = rigid_barding(fw['fitted_' + n][0], body, faces, legs_all, 0, OFFSET, MAX_GAP, MIN_NZ, neck, clear_radius=CLEAR)
        depth = [float(signed_depths(r['positions'][k][r['rigid']], body[k], faces).min() * 1000) for k in range(len(body))]
        r['stats']['self_check_min_signed_distance_mm_per_phase'] = [round(x, 1) for x in depth]
        r['stats']['self_check_inside_phases'] = [k for k, x in enumerate(depth) if x < 0]
        # Lift-off check (R51f): unsigned distance of rigid vertices to the nearest body surface, every phase.
        tris_all, _ = triangulate(faces)
        gap = [float(closest_on_triangles(r['positions'][k][r['rigid']], body[k], tris_all)[3].max() * 1000) for k in range(len(body))]
        r['stats']['rig_max_gap_mm'] = round(max(gap), 1)
        old = fw[f'w_{a}_Full_upper_barding'] > .5
        r['stats']['vs_old_Full_upper_barding'] = {'old': int(old.sum()), 'both': int((old & r['rigid']).sum()),
                                                    'old_only': int((old & ~r['rigid']).sum()), 'new_only': int((~old & r['rigid']).sum())}
        out[f'rigid_{a}'] = r['rigid']; out[f'by_rule_{a}'] = r['by_rule']; out[f'positions_{a}'] = r['positions']; out[f'normals_{a}'] = r['normals']
        out[f'gap_{a}'] = r['gap']; out[f'normal_z_{a}'] = r['normal_z']; report[a] = r['stats']
        print('##', a, json.dumps({k: v for k, v in r['stats'].items() if k != 'self_check_min_signed_distance_mm_per_phase'}),
              'min signed mm', min(depth), flush=True)
    np.savez_compressed(W / f'rigid_partition_{OUT}.npz', **out)
    (H / f'rigid_partition_{OUT}.json').write_text(json.dumps(report, indent=1))
