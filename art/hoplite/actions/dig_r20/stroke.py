"""R20 dig stroke from posed key blends (author 2026-10-06: from the approved primed pose, bend over so the
shovel hits the ground and digs soil; "make sure we can roll it back to this point" = tag hoplite-dig-primed-v14).

Keys are ik_key.py outputs (posed .blend files). Per frame: every bone's local pose is blended between the two
surrounding keys (smoothstep), the shovel moves with its blade tip on a straight line and its rotation slerped,
the legs are re-solved to the planted ankles, and both hands are re-pinned to the shaft (hand-in-shovel matrix
blended between keys, so the left hand slides along the shaft) with the elbow kept nearest its blended position.
The back shield follows spine_02. Renders game-rate frames from fixed cameras and writes GIFs.
Usage: blender -b out/key/BASE.blend --python stroke.py -- STROKE.json OUTDIR
"""
import bpy, sys, json, math
from pathlib import Path
from mathutils import Matrix, Vector, Quaternion

H = Path(__file__).resolve().parent
A = H.parent
argv = sys.argv[sys.argv.index('--') + 1:]
SP = json.loads((H / argv[0]).read_text())
out = H / argv[1]
out.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
pb = rig.pose.bones
W = rig.matrix_world
shovel = bpy.data.objects['B3_Shovel']
soil = bpy.data.objects['B3_Soil_Lump']
shield = bpy.data.objects['Byzantine_Left_Forearm_Shield']
mount = Matrix(json.loads((A / 'dig_complete_r13' / 'out' / 'cycle_checks.json').read_text())['equipment']['shield_mount'])
for b in pb:
    b.rotation_mode = 'QUATERNION'


def heads(names):
    bpy.context.view_layer.update()
    return {n: (W @ pb[n].matrix).translation.copy() for n in names}


def rotate_world(name, R, pivot):
    M = W @ pb[name].matrix
    pb[name].matrix = W.inverted() @ (Matrix.Translation(pivot) @ R.to_4x4() @ Matrix.Translation(-pivot) @ M)
    bpy.context.view_layer.update()


def load_key(path):
    """Key pose dumped by dump_key.py from an ik_key.py blend."""
    d = json.loads(Path(path).read_text())
    k = {'basis': {n: Matrix(m) for n, m in d['basis'].items()}, 'shovel': Matrix(d['shovel']), 'soil': Matrix(d['soil']),
         'hand_rel': {s_: Matrix(m) for s_, m in d['hand_rel'].items()}, 'tip': Vector(d['tip'])}
    return k


KEYS = {name: load_key(H / 'out' / 'key' / f'{name}_key.json') for name in {k['key'] for k in SP['keys']}}
P0 = json.loads((H / SP['params']).read_text())      # leg targets (planted ankles, knee poles) from the primed params


def smooth(t):
    return t * t * (3 - 2 * t)


def blend_mat(Ma, Mb, t):
    la, ra, sa = Ma.decompose(); lb, rb, sb = Mb.decompose()
    return Matrix.LocRotScale(la.lerp(lb, t), ra.slerp(rb, t), sa.lerp(sb, t))


def two_bone(upper, lower, end, target, pole, end_rot):
    for n in (upper, lower, end):
        pb[n].matrix_basis = Matrix()
    h = heads([upper, lower, end])
    S, E0, W0 = h[upper], h[lower], h[end]
    a, b = (E0 - S).length, (W0 - E0).length
    d = min((target - S).length, a + b - 1e-4)
    u = (target - S).normalized()
    pv = pole - S
    v = (pv - u * pv.dot(u)).normalized()
    ca = max(-1, min(1, (a * a + d * d - b * b) / (2 * a * d)))
    E = S + u * (a * ca) + v * (a * math.sqrt(1 - ca * ca))
    rotate_world(upper, (E0 - S).rotation_difference(E - S).to_matrix(), S)
    h = heads([lower, end])
    ax = (E - S).normalized()
    cur = h[end] - h[lower]; want = target - E
    c1 = (cur - ax * cur.dot(ax)); c2 = (want - ax * want.dot(ax))
    if c1.length > 1e-6 and c2.length > 1e-6:
        rotate_world(upper, c1.normalized().rotation_difference(c2.normalized()).to_matrix(), S)
    h = heads([lower, end])
    rotate_world(lower, (h[end] - h[lower]).rotation_difference(target - h[lower]).to_matrix(), h[lower])
    M = W @ pb[end].matrix
    newM = end_rot.to_4x4(); newM.translation = M.translation
    pb[end].matrix = W.inverted() @ newM
    bpy.context.view_layer.update()


def place_arm(s_, Mh, E, share):
    """Same construction as ik_key.place_arm: rest elbow hinge mapped to the shoulder-elbow-wrist plane."""
    up, lo, en = 'upperarm_' + s_, 'lowerarm_' + s_, 'hand_' + s_
    for n in (up, lo, en):
        pb[n].matrix_basis = Matrix()
    h0 = heads([up, lo, en])
    S, E0 = h0[up], h0[lo]
    Wr = Mh.translation
    rotate_world(up, (E0 - S).rotation_difference(E - S).to_matrix(), S)
    Rrest = (W @ rig.data.bones[up].matrix_local).to_3x3().normalized()
    hcur = (W @ pb[up].matrix).to_3x3().normalized() @ (Rrest.inverted() @ Vector((0, 0, 1 if s_ == 'l' else -1)))
    hwant = (S - E).cross(Wr - E).normalized()
    ax = (E - S).normalized()
    c1 = (hcur - ax * hcur.dot(ax)).normalized(); c2 = (hwant - ax * hwant.dot(ax)).normalized()
    rotate_world(up, Matrix.Rotation(math.atan2(c1.cross(c2).dot(ax), c1.dot(c2)), 3, ax), S)
    h = heads([lo, en])
    rotate_world(lo, (h[en] - h[lo]).rotation_difference(Wr - h[lo]).to_matrix(), h[lo])
    h = heads([lo, en])
    fa = (h[en] - h[lo]).normalized()
    q = (Mh.to_3x3() @ (W @ pb[en].matrix).to_3x3().inverted()).to_quaternion()
    tw = Quaternion((q.w, *(fa * Vector((q.x, q.y, q.z)).dot(fa)))).normalized()
    t_ang = tw.angle if tw.angle <= math.pi else tw.angle - 2 * math.pi
    rotate_world(lo, Matrix.Rotation(t_ang * share * (1 if Vector((tw.x, tw.y, tw.z)).dot(fa) >= 0 else -1), 3, fa), h[lo])
    M = W @ pb[en].matrix
    newM = Mh.to_3x3().to_4x4(); newM.translation = M.translation
    pb[en].matrix = W.inverted() @ newM
    bpy.context.view_layer.update()


def elbow_on_circle(s_, Wr, E_want):
    up, lo, en = 'upperarm_' + s_, 'lowerarm_' + s_, 'hand_' + s_
    bl = rig.data.bones
    La = (bl[lo].head_local - bl[up].head_local).length; Lb = (bl[en].head_local - bl[lo].head_local).length
    S = heads([up])[up]
    d = min((Wr - S).length, La + Lb - 1e-4)
    u = (Wr - S).normalized()
    ca = (La * La + d * d - Lb * Lb) / (2 * La * d)
    C = S + u * La * ca; rho = La * math.sqrt(max(0, 1 - ca * ca))
    v = E_want - C; v = v - u * v.dot(u)
    return C + v.normalized() * rho, (Wr - S).length - (La + Lb)


frames = []
timeline = SP['keys']                     # [{'key': name, 'frame': n}, ...] in order
for i in range(len(timeline) - 1):
    ka, kb = timeline[i], timeline[i + 1]
    for f in range(ka['frame'], kb['frame']):
        frames.append((f, KEYS[ka['key']], KEYS[kb['key']], smooth((f - ka['frame']) / (kb['frame'] - ka['frame'])), ka, kb))
if not SP.get('loop'):
    last = timeline[-1]
    frames.append((last['frame'], KEYS[last['key']], KEYS[last['key']], 0.0, last, last))

report = []
foot_rest = {s_: (W @ rig.data.bones['foot_' + s_].matrix_local).to_3x3() for s_ in 'lr'}
for f, ka, kb, t, ia, ib in frames:
    for b in pb:
        b.matrix_basis = blend_mat(ka['basis'][b.name], kb['basis'][b.name], t)
    bpy.context.view_layer.update()
    blended_elbow = heads(['lowerarm_l', 'lowerarm_r'])
    # shovel: tip on a straight line, rotation slerped
    R = ka['shovel'].to_quaternion().slerp(kb['shovel'].to_quaternion(), t).to_matrix().to_4x4()
    tip = ka['tip'].lerp(kb['tip'], t)
    R.translation = tip - R.to_3x3() @ Vector((0, 0, 1.3))
    shovel.matrix_world = R
    on = ia.get('soil', False) if t < 0.5 else ib.get('soil', False)
    soil.hide_render = not on
    soil.matrix_world = R @ (ka['shovel'].inverted() @ ka['soil'])
    # legs back onto the planted ankles
    for s_ in 'lr':
        two_bone('thigh_' + s_, 'calf_' + s_, 'foot_' + s_, Vector(P0['ankle_' + s_]), Vector(P0['knee_pole_' + s_]),
                 Matrix.Rotation(math.radians(P0.get('foot_yaw_' + s_, 0)), 3, 'Z') @ foot_rest[s_])
    # hands pinned to the shaft, elbows nearest their blended place
    row = {'frame': f}
    for s_ in 'lr':
        Mh = R @ blend_mat(ka['hand_rel'][s_], kb['hand_rel'][s_], t)
        E, over = elbow_on_circle(s_, Mh.translation, blended_elbow['lowerarm_' + s_])
        place_arm(s_, Mh, E, P0.get('twist_share', 0.5))
        row['reach_over_' + s_] = round(max(0.0, over), 4)
        row['hand_error_' + s_] = round(((W @ pb['hand_' + s_].matrix).translation - Mh.translation).length, 4)
    shield.parent = None
    shield.matrix_world = W @ pb['spine_02'].matrix @ mount
    bpy.context.view_layer.update()
    row['tip_z'] = round(tip.z, 3)
    report.append(row)
    for name, off in SP.get('views', [['front', [0, -4, .8]], ['front34', [-2.8, -4, 1.5]], ['right', [-4, 0, .5]], ['game', [-2.4, -2.4, 3.0]]]):
        cam = scene.camera
        o = Vector(off); fc = W @ Vector(SP.get('focus', (0, -0.35, 0.7)))
        cam.location = fc + o
        cam.rotation_euler = (-o).to_track_quat('-Z', 'Y').to_euler()
        cam.data.ortho_scale = 2.1
        scene.render.filepath = str(out / f'{name}_{f:02d}.png')
        bpy.ops.render.render(write_still=True)
    print('FRAME', json.dumps(row), flush=True)
(out / 'stroke_report.json').write_text(json.dumps({'stroke': SP, 'frames': report}, indent=1))
print('STROKE_DONE', flush=True)
