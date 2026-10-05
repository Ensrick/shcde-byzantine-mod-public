"""R54 cape: position-based cloth on the cape's own 15 x 19 grid, in a canter headwind.

Why not Blender cloth (local measurements, README): its WIND and FORCE fields push
along face normals only; with the R52/R53 soft pin (0.16) the wind cannot move the
cape at all, and with the pin lowered or removed the cape folds into a bundle at the
shoulders (spine extent 0.26-0.96 m of 1.11 m, 4-9 cm per-frame jumps), with or
without collisions, self-collision, normal wind or a gravity-borne rearward push.

Model, per substep: gravity; air drag toward the relative wind (direction-preserving,
like the plume chain) plus a smaller face-pressure term for billow; Laplacian
velocity damping; Verlet; Jacobi distance constraints on the grid edges, diagonals
and two-apart bending pairs with the APPROVED drape's rest lengths; sewn top row on
its exact R53 targets; collision with height fields of the topmost lamellar /
saddle / horse surface and of the rider's back, sampled from the actual meshes at
all 32 gait phases (vertices kept `margin` above / behind them). Forcing repeats
every 128 frames, so the settled motion loops. Args after '--': key=value.
"""
import bpy, json, math, sys, numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

H = Path(__file__).resolve().parent
R53 = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_current_r53')
W = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_headwind_r54')
CONFIG = {'tag': 'cape_pbd', 'wind_speed': 6.0, 'drag': 2.8, 'pressure': 2.0,
          'gust': 0.15, 'yaw_deg': 3.0, 'flutter_deg': 5.0, 'flutter_period': 16,
          'stretch': 1.0, 'shear': 0.6, 'bend': 0.15, 'iters': 6, 'substeps': 10, 'damp': 0.15,
          'margin': 0.035, 'back_margin': 0.03, 'cycles': 8}
for arg in sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []:
    k, v = arg.split('=', 1); CONFIG[k] = type(CONFIG[k])(v) if not isinstance(CONFIG[k], str) else v

meta = json.loads((H.parent / 'canter_current_r53/capture_receipt.json').read_text())
CAPE = 'Cataphract_Native_Cloth_Cloak_R1'
T = np.load(R53 / 'physics_input.npz')[CAPE]                      # (32, 285, 3) sewn-row targets ride the rider
cap = np.load(R53 / 'capture.npz'); armor = np.load(R53 / 'native_physics_loop.npz')
faces = meta['topology'][CAPE]

# ---- grid ordering (rows from the sewn edge down, columns along it) ----
nb = {i: set() for i in range(len(T[0]))}
for f in faces:
    for i in range(4): a, b = f[i], f[(i + 1) % 4]; nb[a].add(b); nb[b].add(a)
grid = [list(range(15))]; used = set(grid[0])
while len(grid) < 19:
    nxt = []
    for v in grid[-1]:
        c = [u for u in nb[v] if u not in used]; assert len(c) == 1, ('grid', v, c); nxt.append(c[0])
    grid.append(nxt); used.update(nxt)
G = np.array(grid); assert G.shape == (19, 15) and len(set(G.ravel())) == 285
PIN = G[0]; FREE = np.setdiff1d(np.arange(285), PIN)
def pairs(a, b): return np.c_[a.ravel(), b.ravel()]
C_STRETCH = np.r_[pairs(G[:, :-1], G[:, 1:]), pairs(G[:-1], G[1:])]
C_SHEAR = np.r_[pairs(G[:-1, :-1], G[1:, 1:]), pairs(G[:-1, 1:], G[1:, :-1])]
C_BEND = np.r_[pairs(G[:, :-2], G[:, 2:]), pairs(G[:-2], G[2:])]
rest = T[0]
sets = [(c, np.linalg.norm(rest[c[:, 0]] - rest[c[:, 1]], axis=1), k) for c, k in
        [(C_STRETCH, CONFIG['stretch']), (C_SHEAR, CONFIG['shear']), (C_BEND, CONFIG['bend'])]]
invm = np.ones(285); invm[PIN] = 0
# Tethers (long-range attachments): no vertex may be farther from its column's sewn vertex than
# the cloth's rest length down that column; stops drag load from stretching the cape.
vert_len = np.linalg.norm(rest[G[1:]] - rest[G[:-1]], axis=2)
TETHER_MAX = np.zeros(285); TETHER_ANCHOR = np.zeros(285, int)
for r in range(1, 19):
    TETHER_MAX[G[r]] = vert_len[:r].sum(0); TETHER_ANCHOR[G[r]] = G[0]

# ---- collision fields from the actual meshes, all 32 phases ----
bpy.ops.wm.open_mainfile(filepath=str(R53 / 'Native_Physics_Setup_R53.blend'))
def obj_faces(name): return [tuple(p.vertices) for p in bpy.data.objects[name].data.polygons]
lam_faces = {n: obj_faces('R50_Physics_' + n) for n in ['Cataphract_R6_Front_Quarter_Armor', 'Cataphract_R7_Hind_Quarter_Armor']}
for n, f in lam_faces.items(): assert max(max(x) for x in f) < armor[n].shape[1]
XS = np.arange(-.7, .7001, .02); YS = np.arange(-.7, 1.3001, .02); ZS = np.arange(1.2, 2.6001, .02)
top = np.full((32, len(XS), len(YS)), -10.0); back = np.full((32, len(XS), len(ZS)), -10.0)
for p in range(32):
    trees = [BVHTree.FromPolygons(armor[n][p].tolist(), f) for n, f in lam_faces.items()]
    trees += [BVHTree.FromPolygons(cap['collider_' + n][p].tolist(), meta['collider_faces'][n]) for n in ['Horse', 'Saddle']]
    for i, x in enumerate(XS):
        for j, y in enumerate(YS):
            for tr in trees:
                hit = tr.ray_cast(Vector((x, y, 3.0)), Vector((0, 0, -1)))
                if hit[0] is not None and hit[0].z > top[p, i, j]: top[p, i, j] = hit[0].z
    rtrees = [BVHTree.FromPolygons(cap['collider_' + n][p].tolist(), meta['collider_faces'][n]) for n in ['Rider', 'Helmet']]
    for i, x in enumerate(XS):
        for k, z in enumerate(ZS):
            for tr in rtrees:
                hit = tr.ray_cast(Vector((x, 2.0, z)), Vector((0, -1, 0)))
                if hit[0] is not None and hit[0].y > back[p, i, k]: back[p, i, k] = hit[0].y
print('## fields built', flush=True)

def sample(field, axis0, axis1, a, b):
    """Bilinear sample of field[:, :] at coordinates a (axis0) and b (axis1); -10 outside."""
    fa = (a - axis0[0]) / (axis0[1] - axis0[0]); fb = (b - axis1[0]) / (axis1[1] - axis1[0])
    ok = (fa >= 0) & (fa < len(axis0) - 1) & (fb >= 0) & (fb < len(axis1) - 1)
    ia = np.clip(fa.astype(int), 0, len(axis0) - 2); ib = np.clip(fb.astype(int), 0, len(axis1) - 2)
    ua = np.clip(fa - ia, 0, 1); ub = np.clip(fb - ib, 0, 1)
    v = (field[ia, ib] * (1 - ua) * (1 - ub) + field[ia + 1, ib] * ua * (1 - ub) + field[ia, ib + 1] * (1 - ua) * ub + field[ia + 1, ib + 1] * ua * ub)
    # A sample touching a miss (-10) is not a surface.
    lo = np.minimum.reduce([field[ia, ib], field[ia + 1, ib], field[ia, ib + 1], field[ia + 1, ib + 1]])
    return np.where(ok & (lo > -9), v, -10.0)

def at(tf, arr):
    a = int(math.floor(tf)) % 32; b = (a + 1) % 32; u = tf - math.floor(tf); return arr[a] * (1 - u) + arr[b] * u

def wind(tf):
    ang = 2 * math.pi * tf / 128; fl = 2 * math.pi * tf / CONFIG['flutter_period']
    s = CONFIG['wind_speed'] * (1 - CONFIG['gust'] * math.cos(ang))
    yaw = math.radians(CONFIG['yaw_deg'] * math.sin(ang) + CONFIG['flutter_deg'] * math.sin(fl))
    pitch = math.radians(.6 * CONFIG['flutter_deg'] * math.sin(fl + 1.3))
    return s * np.array([math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), math.sin(pitch)])

def normals(x):
    P = x[G]; du = np.gradient(P, axis=1); dv = np.gradient(P, axis=0); n = np.cross(du, dv)
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9); out = np.zeros_like(x); out[G.ravel()] = n.reshape(-1, 3); return out

nbr = [np.array(sorted(nb[i])) for i in range(285)]
nbr_idx = np.concatenate(nbr); nbr_owner = np.repeat(np.arange(285), [len(a) for a in nbr]); nbr_cnt = np.array([len(a) for a in nbr])
sub = CONFIG['substeps']; dt = 1 / 40 / sub; g = np.array([0, 0, -9.81])
x = T[0].copy(); xp = x.copy(); frames_total = 128 * CONFIG['cycles']; out = []; contacts = {'top': 0, 'back': 0}
for frame in range(frames_total + 1):
    if frame > 0:
        for s in range(sub):
            tf = frame - 1 + (s + 1) / sub
            pins = at(tf, T)[PIN]; w = wind(tf)
            v = (x - xp) / dt
            avg = np.zeros_like(v); np.add.at(avg, nbr_owner, v[nbr_idx]); avg /= nbr_cnt[:, None]
            v = v - CONFIG['damp'] * (v - avg)
            n = normals(x); vrel = w - v
            acc = g + CONFIG['drag'] * vrel + CONFIG['pressure'] * (vrel * n).sum(1, keepdims=True) * n
            xp = x.copy(); x = x + v * dt + acc * dt * dt
            x[PIN] = pins; xp[PIN] = at(tf - 1 / sub, T)[PIN]
            for _ in range(CONFIG['iters']):
                dx = np.zeros_like(x); cnt = np.zeros(285)
                for c, L, k in sets:
                    a, b = c[:, 0], c[:, 1]; d = x[b] - x[a]; ln = np.maximum(np.linalg.norm(d, axis=1), 1e-9)
                    wsum = invm[a] + invm[b]; ok = wsum > 0
                    corr = (k * (ln - L) / ln / np.where(ok, wsum, 1))[:, None] * d * ok[:, None]
                    np.add.at(dx, a, corr * invm[a][:, None]); np.add.at(dx, b, -corr * invm[b][:, None])
                    np.add.at(cnt, a, ok * invm[a]); np.add.at(cnt, b, ok * invm[b])
                x = x + dx / np.maximum(cnt, 1)[:, None]; x[PIN] = pins
                d = x[FREE] - x[TETHER_ANCHOR[FREE]]; ln = np.linalg.norm(d, axis=1); over = ln > TETHER_MAX[FREE]
                if over.any(): x[FREE[over]] = x[TETHER_ANCHOR[FREE[over]]] + d[over] * (TETHER_MAX[FREE[over]] / ln[over])[:, None]
            # collisions: stay above the topmost lamellar/saddle/horse surface and behind the rider's back
            hf = sample(at(tf, top), XS, YS, x[:, 0], x[:, 1])
            hit = (x[:, 2] < hf + CONFIG['margin']) & (x[:, 2] > hf - .3) & (invm > 0)
            if hit.any():
                contacts['top'] += int(hit.sum()); vz = (x[hit, 2] - xp[hit, 2]); x[hit, 2] = hf[hit] + CONFIG['margin']
                xp[hit, 2] = x[hit, 2] - np.maximum(vz, 0)
            bf = sample(at(tf, back), XS, ZS, x[:, 0], x[:, 2])
            hit = (x[:, 1] < bf + CONFIG['back_margin']) & (x[:, 1] > bf - .15) & (invm > 0)
            if hit.any():
                contacts['back'] += int(hit.sum()); vy = (x[hit, 1] - xp[hit, 1]); x[hit, 1] = bf[hit] + CONFIG['back_margin']
                xp[hit, 1] = x[hit, 1] - np.maximum(vy, 0)
        assert np.isfinite(x).all(), ('cape solver diverged', frame)
    if frame >= frames_total - 128: out.append(x.copy())
res = np.array(out); assert res.shape == (129, 285, 3)
root_err = float(np.abs(res[:, PIN] - T[np.arange(129) % 32][:, PIN]).max()); assert root_err < 1e-6, root_err
r = res[:, PIN].mean(1); ext = np.linalg.norm(res - r[:, None], axis=2).max(1)
hem = res[:, G[-1]].mean(1) - r; hem_angle = np.degrees(np.arctan2(hem[:, 1], -hem[:, 2]))
lat = np.degrees(np.arctan2(hem[:, 0], np.hypot(hem[:, 1], hem[:, 2])))
step = np.linalg.norm(np.diff(res, axis=0), axis=2); jerk = np.linalg.norm(np.diff(res, 2, axis=0), axis=2)
stretch = np.linalg.norm(res[:, C_STRETCH[:, 1]] - res[:, C_STRETCH[:, 0]], axis=2) / sets[0][1]
clear = np.array([res[k, :, 2] - sample(top[k % 32], XS, YS, res[k, :, 0], res[k, :, 1]) for k in range(129)])
clear = np.where(clear > 5, np.inf, clear)
metrics = {'config': CONFIG, 'seam_mm': float(np.linalg.norm(res[128] - res[0], axis=1).max() * 1000), 'root_error_m': root_err,
           'extent_m': {'rest': float(np.linalg.norm(rest - rest[PIN].mean(0), axis=1).max()), 'min': float(ext.min()), 'max': float(ext.max())},
           'hem_angle_from_vertical_deg': {'rest': float(np.degrees(np.arctan2(*(rest[G[-1]].mean(0) - rest[PIN].mean(0))[[1, 2]] * [1, -1]))),
                                           'mean': float(hem_angle.mean()), 'min': float(hem_angle.min()), 'max': float(hem_angle.max())},
           'hem_lateral_deg': {'min': float(lat.min()), 'max': float(lat.max())},
           'step_rms_mm': float(np.sqrt((step ** 2).mean()) * 1000), 'second_difference_rms_mm': float(np.sqrt((jerk ** 2).mean()) * 1000),
           'edge_stretch': {'min': float(stretch.min()), 'p95': float(np.percentile(stretch, 95)), 'max': float(stretch.max()),
                            'worst_edge_rows': sorted({int(np.where(G == C_STRETCH[e, 0])[0][0]) for e in np.argsort(stretch.max(0))[-10:]}),
                            'horizontal_max': float(stretch[:, :18 * 14].max()), 'vertical_max': float(stretch[:, 18 * 14:].max())},
           'height_above_lamellar_field_mm': {'min': float(clear.min() * 1000), 'vertex_frames_below_0': int((clear < 0).sum())},
           'contacts_substep_vertices': contacts}
od = W / CONFIG['tag']; od.mkdir(parents=True, exist_ok=True)
np.savez_compressed(od / 'cape_pbd.npz', **{CAPE: res})
(od / 'cape_metrics.json').write_text(json.dumps(metrics, indent=2), encoding='utf-8')
print('## cape pbd ' + json.dumps({k: v for k, v in metrics.items() if k != 'config'}), flush=True)
