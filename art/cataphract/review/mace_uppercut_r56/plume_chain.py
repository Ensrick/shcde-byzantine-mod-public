"""R55 plume (adapted copy of canter_headwind_r54/plume_chain.py, which stays unchanged): reads a capture
(inputs=<dir>, capture.npz / capture_meta.json from mace_swing_r55/melee.py capture), any period.

R54 plume: damped spring chain through the five plume rings, driven by the helmet and a headwind.

Why not Blender cloth (local measurements, see README): with helmet collision the
cloth tube flips forward within 0.5 s; without it, the hollow tube folds back on
itself (32 cm plume measures 11-18 cm) at every tested goal, damping, tilt,
internal-spring and pressure setting.

Model: nodes = ring centroids (ring 0 rides the helmet exactly). Each step applies
gravity and linear air drag toward the relative wind, keeps segment lengths,
bends each segment toward its rest angle relative to its parent (root segment
relative to the helmet), and keeps every node outside the actual helmet mesh by
its ring radius plus a margin. Rings are then moved rigidly (minimal rotation of
their rest frames), so the mesh, UVs, materials and roots are the original ones.
Forcing repeats every 128 frames (gait 32 | wind 128), so the settled motion loops.
Args after '--': key=value overrides of CONFIG.
"""
import bpy, json, math, sys, numpy as np
from pathlib import Path
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

H = Path(__file__).resolve().parent
R53 = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_current_r53')
W = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_headwind_r54')
CONFIG = {
    'tag': 'chain', 'wind_speed': 6.0,   # m/s, a canter (relative air speed)
    'drag_rate': 4.5,                    # drag force / mass per (m/s) of relative air, 1/s
    'gust': 0.15, 'yaw_deg': 3.0, 'tilt_deg': 0.0,      # slow 3.2 s cycle (128 frames)
    'flutter_deg': 4.0, 'flutter_period': 16,           # fast periodic wind wobble (divides 128)
    'bend_root': 0.08, 'bend_tip': 0.01,                # per-substep pull toward rest angle
    'margin': 0.006, 'substeps': 12, 'cycles': 10, 'collide': 1, 'inputs': 'D:/CodexScratch/shcde-byzantine-mod/cataphract/mace_uppercut_r56',
    'damp': 0.0,                         # per-substep damping of each node's velocity relative to its parent (hair friction)

}
for arg in sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []:
    k, v = arg.split('=', 1); CONFIG[k] = type(CONFIG[k])(v) if not isinstance(CONFIG[k], str) else v

IN = Path(CONFIG['inputs']); cap = np.load(IN / 'capture.npz'); cmeta = json.loads((IN / 'capture_meta.json').read_text(encoding='utf-8'))
T = cap['plume']; P = cmeta['period']; LOOP = P; W = IN                # (P, 52, 3) rigid with the helmet
meta = json.loads((H.parent / 'canter_current_r53/capture_receipt.json').read_text())
helmet0 = cap['collider_Helmet'][0]
helmet_tree = BVHTree.FromPolygons(helmet0.tolist(), cmeta['faces']['collider_Helmet'])
# Helmet normals must face outward for the inside test: probe points well outside the helmet.
_probes = [Vector((0, -.4, 2.9)), Vector((.5, -.4, 2.3)), Vector((-.5, -.4, 2.3)), Vector((0, .2, 2.4)), Vector((0, -1.0, 2.3))]
_signs = [(q - helmet_tree.find_nearest(q)[0]).dot(helmet_tree.find_nearest(q)[1]) > 0 for q in _probes]
assert all(_signs), ('Helmet collider normals are not outward at all probes', _signs)
RINGS = [list(range(r * 10, r * 10 + 10)) for r in range(5)]
CAP_ROOT, CAP_TIP = 50, 51
rest = T[0]
c_rest = np.array([rest[r].mean(0) for r in RINGS]); radius = np.array([np.linalg.norm(rest[r] - c_rest[i], axis=1).mean() for i, r in enumerate(RINGS)])
L = np.linalg.norm(np.diff(c_rest, axis=0), axis=1)

def kabsch(A, B):
    ca, cb = A.mean(0), B.mean(0); U, S, Vt = np.linalg.svd((A - ca).T @ (B - cb))
    D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]); R = Vt.T @ D @ U.T; return R, cb - R @ ca
poses = []
for p in range(P):
    R, t = kabsch(rest, T[p]); assert np.abs(rest @ R.T + t - T[p]).max() < 1e-5
    poses.append((Quaternion(Matrix(R.tolist()).to_quaternion()), Vector(t.tolist())))

def helmet_pose(time_frames):
    """Rigid helmet transform at fractional frame (gait phase repeats every 32 frames)."""
    f = time_frames % P; a = int(math.floor(f)); u = f - a; b = (a + 1) % P
    q = poses[a][0].slerp(poses[b][0], u); t = poses[a][1].lerp(poses[b][1], u)
    return q.to_matrix(), t

def wind(time_frames):
    ang = 2 * math.pi * time_frames / LOOP; fl = 2 * math.pi * time_frames / CONFIG['flutter_period']
    speed = CONFIG['wind_speed'] * (1 - CONFIG['gust'] * math.cos(ang))
    yaw = math.radians(CONFIG['yaw_deg'] * math.sin(ang) + CONFIG['flutter_deg'] * math.sin(fl))
    pitch = math.radians(CONFIG['tilt_deg'] + .6 * CONFIG['flutter_deg'] * math.sin(fl + 1.3))
    return speed * Vector((math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), math.sin(pitch)))

n = len(c_rest); sub = CONFIG['substeps']; dt = 1 / 40 / sub
bend = np.linspace(CONFIG['bend_root'], CONFIG['bend_tip'], n - 1)
g = Vector((0, 0, -9.81))
Rm, t = helmet_pose(0); x = [Rm @ Vector(c.tolist()) + t for c in c_rest]; xp = [v.copy() for v in x]
rest_dir = [Vector((c_rest[i + 1] - c_rest[i]).tolist()).normalized() for i in range(n - 1)]
frames_total = LOOP * CONFIG['cycles']; out = []; contacts = 0; contact_frames = set()
for frame in range(frames_total + 1):
    if frame > 0:
        for s in range(sub):
            tf = frame - 1 + (s + 1) / sub
            Rm, t = helmet_pose(tf); w = wind(tf)
            xp[0] = x[0].copy(); x[0] = Rm @ Vector(c_rest[0].tolist()) + t
            vel = [(x[i] - xp[i]) / dt for i in range(n)]; vel[0] = Vector((0, 0, 0)) if s == 0 and frame == 1 else vel[0]
            for i in range(1, n):            # Verlet with gravity, drag on relative air, internal damping
                v = vel[i] - (vel[i] - vel[i - 1]) * CONFIG['damp']; acc = g + CONFIG['drag_rate'] * (w - v)
                xp[i] = x[i].copy(); x[i] = x[i] + v * dt + acc * dt * dt
            parent = Rm.to_quaternion()
            for i in range(n - 1):           # bending toward rest angle in the parent frame
                d_rest_world = parent @ rest_dir[i]
                target = x[i] + d_rest_world * L[i]
                x[i + 1] = x[i + 1] + (target - x[i + 1]) * bend[i]
                cur = (x[i + 1] - x[i]).normalized()
                parent = d_rest_world.rotation_difference(cur) @ parent
            for _ in range(4):               # inextensible segments, root fixed
                for i in range(n - 1):
                    d = x[i + 1] - x[i]; k = d.length
                    if k > 1e-9: x[i + 1] = x[i] + d * (L[i] / k)
            Rinv = Rm.transposed()           # helmet collision in the rest frame
            for i in range(1, n if CONFIG['collide'] else 1):
                local = Rinv @ (x[i] - t); p, nrm, _, dist = helmet_tree.find_nearest(local)
                if p is None: continue
                inside = (local - p).dot(nrm) < 0; need = radius[i] + CONFIG['margin']
                if inside or dist < need:
                    old = x[i].copy(); x[i] = Rm @ (p + nrm * need) + t
                    # Inelastic contact: keep tangential velocity, drop motion into the helmet.
                    nw = Rm @ nrm; v = (old - xp[i]) / dt; vn = v.dot(nw)
                    if vn < 0: v = v - nw * vn
                    xp[i] = x[i] - v * dt; contacts += 1; contact_frames.add(frame)
    if frame >= frames_total - LOOP:
        out.append([Vector(v) for v in x])

def minimal(a, b):
    return a.rotation_difference(b)
result = np.zeros((LOOP + 1, 52, 3))
for k, nodes in enumerate(out):
    tf = (frames_total - LOOP + k); Rm, t = helmet_pose(tf); hq = Rm.to_quaternion()
    tang = []
    for i in range(n):
        if i == 0: d = nodes[1] - nodes[0]
        elif i == n - 1: d = nodes[i] - nodes[i - 1]
        else: d = (nodes[i + 1] - nodes[i - 1])
        tang.append(d.normalized())
    rest_tang = []
    for i in range(n):
        a = c_rest[min(i + 1, n - 1)] - c_rest[max(i - 1, 0)] if 0 < i < n - 1 else (c_rest[1] - c_rest[0] if i == 0 else c_rest[-1] - c_rest[-2])
        rest_tang.append(hq @ Vector(a.tolist()).normalized())
    for i, ring in enumerate(RINGS):
        if i == 0:
            result[k, ring] = rest[ring] @ np.array(Rm).T + np.array(t); continue
        q = minimal(rest_tang[i], tang[i]) @ hq
        Q = np.array(q.to_matrix())
        result[k, ring] = (rest[ring] - c_rest[i]) @ Q.T + np.array(nodes[i])
        if i == n - 1: result[k, CAP_TIP] = (rest[CAP_TIP] - c_rest[i]) @ Q.T + np.array(nodes[i])
    result[k, CAP_ROOT] = rest[CAP_ROOT] @ np.array(Rm).T + np.array(t)
# Exact gait-phase-0 alignment: loop index k is frame (frames_total-128+k) = gait phase k % 32.
assert (frames_total - LOOP) % P == 0
roots = RINGS[0] + [CAP_ROOT]
root_err = max(float(np.abs(result[k, roots] - T[k % P][roots]).max()) for k in range(LOOP + 1))
assert root_err < 1e-4, root_err
seam = float(np.linalg.norm(result[LOOP] - result[0], axis=1).max())
pv = result[:, CAP_TIP] - result[:, CAP_ROOT]
pitch = np.degrees(np.arctan2(pv[:, 2], pv[:, 1])); lateral = np.degrees(np.arctan2(pv[:, 0], pv[:, 1]))
length = np.array([sum((result[k, RINGS[i + 1]].mean(0) - result[k, RINGS[i]].mean(0)).dot((result[k, RINGS[i + 1]].mean(0) - result[k, RINGS[i]].mean(0))) ** .5 for i in range(n - 1)) for k in range(LOOP + 1)])
dd = np.diff(result, 2, axis=0)
metrics = {'config': CONFIG, 'seam_mm': seam * 1000, 'root_error_m': root_err,
           'pitch_deg': {'mean': float(pitch.mean()), 'min': float(pitch.min()), 'max': float(pitch.max())},
           'lateral_deg': {'mean': float(lateral.mean()), 'min': float(lateral.min()), 'max': float(lateral.max())},
           'points_back_all_frames': bool((pv[:, 1] > 0).all()), 'rest_pitch_deg': float(np.degrees(np.arctan2(*(c_rest[-1] - c_rest[0])[[2, 1]]))),
           'spine_length_m': {'rest': float(L.sum()), 'min': float(length.min()), 'max': float(length.max())},
           'tip_range_mm': float(np.linalg.norm(np.ptp(result[:, CAP_TIP], axis=0)) * 1000),
           'second_difference_rms_mm': float(np.sqrt((dd ** 2).sum(2).mean()) * 1000),
           'rigid_plume_second_difference_rms_mm': float(np.sqrt((np.diff(T[np.arange(LOOP + 1) % P], 2, axis=0) ** 2).sum(2).mean()) * 1000),
           'helmet_contact_substeps': contacts, 'helmet_contact_frames_in_loop': len([f for f in contact_frames if f >= frames_total - LOOP])}
od = W / CONFIG['tag']; od.mkdir(parents=True, exist_ok=True)
np.savez_compressed(od / 'plume_chain.npz', Cataphract_Plume=result)
(od / 'plume_metrics.json').write_text(json.dumps(metrics, indent=2), encoding='utf-8')
print('## plume chain ' + json.dumps({k: v for k, v in metrics.items() if k != 'config'}), flush=True)
