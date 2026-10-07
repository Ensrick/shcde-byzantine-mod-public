"""R57 shared constants and numpy-only geometry helpers (usable inside Blender and with plain Python).

Inside test: a point is inside the horse when the generalized winding number of any one connected shell of the
horse mesh exceeds 0.5 (the Kenchoo body is a composite of overlapping shells, so a single nearest-normal sign is
not reliable; the same test as the read-only Cataphract audit of 2026-10-06).
"""
import hashlib
from pathlib import Path
import numpy as np

H = Path(__file__).resolve().parent
REPO = H.parents[3]
W = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/rear_attachment_rollback_r63')
SCRATCH = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract')

# Approved assemblies (never written): the shown R54 canter and R52 walk, plus the barding recipes they reuse.
GAITS = {
    'canter': {
        'preview': SCRATCH / 'canter_headwind_r54/Cataphract_Canter_R54_Preview.blend',
        'preview_sha256': 'a0af1eb4e82b0c7bcd8f7350169366b1454f801eb2f8a20376781955eaf920fa',
        'barding_round': 'canter_current_r53',
        'setup': SCRATCH / 'canter_current_r53/Native_Physics_Setup_R53.blend',
        'settle_cycles': 10,          # canter_current_r53/simulate_armor.py
        'crown_clearance_m': .055,    # canter_current_r53/native_physics.py moving sewn-target fit
        'period_frames': 128, 'cloth_cache': SCRATCH / 'canter_headwind_r54/cloth_loop.npz',
    },
    'walk': {
        'preview': SCRATCH / 'fitted_walk_barding_r59/Cataphract_Walk_R59_Preview.blend',
        'preview_sha256': '5778b799771b875e338c62da2d03669a1c0ffba6ec12596b4ce95c6c70f99b74',
        'barding_round': 'heavy_walk_r50',
        'setup': SCRATCH / 'heavy_walk_r50/Native_Physics_Setup_R50.blend',
        'settle_cycles': 4,           # heavy_walk_r50 README: CAT_HEAVY_SETTLE=4 (physics_settings.json settle_cycles)
        'crown_clearance_m': .045,    # heavy_walk_r50/native_physics.py moving sewn-target fit
        'period_frames': 128, 'cloth_cache': SCRATCH / 'soft_cloth_r52/cloth_loop.npz',
    },
}
ARMOR = ['Cataphract_R6_Front_Quarter_Armor', 'Cataphract_R7_Hind_Quarter_Armor']
PHYS = {n: 'R50_Physics_' + n for n in ARMOR}
EDGES = {n: n + '_Simulated_Leather_Edges' for n in ARMOR}
HORSE = 'Kenchoo_Body_CC0_Gaits_PROOF'
R8 = 'Cataphract_R8_Fitted_Throat_Neck_Armor'
R9 = 'Cataphract_R9_Joined_Poll_Face_Armor'


def approved_dir(gait):
    return SCRATCH / GAITS[gait]['barding_round']


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def leg_families(names):
    """Mameluke R51d horse_weights.py families: lower legs (*LowerLeg*, FF*), upper legs (*UpperLeg*, BackLeg*)."""
    lower = [i for i, n in enumerate(names) if 'LowerLeg' in n or n.startswith('FF')]
    upper = [i for i, n in enumerate(names) if 'UpperLeg' in n or n.startswith('BackLeg')]
    return lower, upper


def r53_leg_groups(names):
    """canter_current_r53/render.py leg selection: groups with 'Leg' or 'Shoulder' in the name or starting 'FF'."""
    return [i for i, n in enumerate(names) if 'Leg' in n or 'Shoulder' in n or n.startswith('FF')]


def triangles(faces):
    out = []
    for f in faces:
        for k in range(1, len(f) - 1): out.append((f[0], f[k], f[k + 1]))
    return np.array(out, dtype=np.int64)


def components(n_vertices, tris):
    """Connected components of a triangle mesh (union-find, numpy)."""
    parent = np.arange(n_vertices)
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for a, b, c in tris:
        ra, rb, rc = find(a), find(b), find(c)
        parent[rb] = ra; parent[find(rc)] = ra
    roots = np.array([find(i) for i in range(n_vertices)])
    _, lab = np.unique(roots, return_inverse=True)
    return lab


def winding_max(P, V, T, tri_comp, ncomp, chunk=64, near=.3):
    """Max over connected shells of the generalized winding number at each point P (m,3).

    Only shells with a vertex inside the points' bounding box grown by `near` (m) are summed: a closed shell farther
    away contributes ~0 (the read-only audit's r9_visibility.py restriction). Triangles are grouped by shell once and
    summed with np.add.reduceat."""
    out = np.zeros(len(P))
    if not len(P): return out
    lo = P.min(0) - near; hi = P.max(0) + near
    inbox = ((V >= lo) & (V <= hi)).all(1)
    keep = np.unique(tri_comp[inbox[T].any(1)])
    sel = np.isin(tri_comp, keep); Ts = T[sel]; cs = tri_comp[sel]
    order = np.argsort(cs, kind='stable'); Ts = Ts[order]; cs = cs[order]
    starts = np.r_[0, np.flatnonzero(np.diff(cs)) + 1]
    a0, b0, c0 = V[Ts[:, 0]], V[Ts[:, 1]], V[Ts[:, 2]]
    for s in range(0, len(P), chunk):
        p = P[s:s + chunk, None, :]
        a = a0[None] - p; b = b0[None] - p; c = c0[None] - p
        la, lb, lc = np.linalg.norm(a, axis=-1), np.linalg.norm(b, axis=-1), np.linalg.norm(c, axis=-1)
        num = (a * np.cross(b, c)).sum(-1)
        den = la * lb * lc + (a * b).sum(-1) * lc + (b * c).sum(-1) * la + (c * a).sum(-1) * lb
        om = 2 * np.arctan2(num, den) / (4 * np.pi)
        out[s:s + chunk] = np.add.reduceat(om, starts, axis=1).max(1)
    return out


def point_tri_closest(P, A, B, Cc):
    """Closest points on triangles (A, B, Cc) (...,3) to points P (...,3), broadcast (Ericson)."""
    ab = B - A; ac = Cc - A; ap = P - A
    d1 = (ab * ap).sum(-1); d2 = (ac * ap).sum(-1)
    bp = P - B; d3 = (ab * bp).sum(-1); d4 = (ac * bp).sum(-1)
    cp = P - Cc; d5 = (ab * cp).sum(-1); d6 = (ac * cp).sum(-1)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
    s = va + vb + vc; s = np.where(np.abs(s) < 1e-18, 1e-18, s)
    Q = A + ab * (vb / s)[..., None] + ac * (vc / s)[..., None]
    def sd(x): return np.where(np.abs(x) < 1e-18, 1e-18, x)
    m = (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0); t = (d4 - d3) / sd((d4 - d3) + (d5 - d6)); Q = np.where(m[..., None], B + (Cc - B) * t[..., None], Q)
    m = (vb <= 0) & (d2 >= 0) & (d6 <= 0); t = d2 / sd(d2 - d6); Q = np.where(m[..., None], A + ac * t[..., None], Q)
    m = (vc <= 0) & (d1 >= 0) & (d3 <= 0); t = d1 / sd(d1 - d3); Q = np.where(m[..., None], A + ab * t[..., None], Q)
    m = (d6 >= 0) & (d5 <= d6); Q = np.where(m[..., None], Cc, Q)
    m = (d3 >= 0) & (d4 <= d3); Q = np.where(m[..., None], B, Q)
    m = (d1 <= 0) & (d2 <= 0); Q = np.where(m[..., None], A, Q)
    return Q


def point_tri_dist(P, A, B, Cc):
    """Distance from points P (...,3) to triangles (A, B, Cc) (...,3), broadcast."""
    return np.linalg.norm(P - point_tri_closest(P, A, B, Cc), axis=-1)


def surf_dist(P, V, T, k=48):
    """Unsigned distance to a triangle mesh, over the k triangles with the nearest centroids (needs scipy)."""
    from scipy.spatial import cKDTree
    _, idx = cKDTree(V[T].mean(1)).query(P, k=min(k, len(T))); out = np.empty(len(P)); tri = np.empty(len(P), dtype=np.int64)
    for s in range(0, len(P), 4000):
        ii = idx[s:s + 4000]; p = P[s:s + 4000, None, :]
        d = point_tri_dist(p, V[T[ii, 0]], V[T[ii, 1]], V[T[ii, 2]]); j = d.argmin(1)
        out[s:s + 4000] = d[np.arange(len(ii)), j]; tri[s:s + 4000] = ii[np.arange(len(ii)), j]
    return out, tri


def closest_points(P, V, T, k=48):
    """Nearest point on a triangle mesh, its triangle and distance, over the k nearest-centroid triangles (scipy)."""
    from scipy.spatial import cKDTree
    _, idx = cKDTree(V[T].mean(1)).query(P, k=min(k, len(T)))
    q = np.empty_like(P); tri = np.empty(len(P), dtype=np.int64)
    for s in range(0, len(P), 4000):
        ii = idx[s:s + 4000]; p = P[s:s + 4000, None, :]
        Q = point_tri_closest(p, V[T[ii, 0]], V[T[ii, 1]], V[T[ii, 2]]); d = np.linalg.norm(p - Q, axis=-1); j = d.argmin(1)
        r = np.arange(len(ii)); q[s:s + 4000] = Q[r, j]; tri[s:s + 4000] = ii[r, j]
    return q, tri, np.linalg.norm(P - q, axis=1)
