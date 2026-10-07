"""R20 key pose on the repaired master model with standard Blender IK (author's arm direction).

The R10-R13 constrained solver admits no pose with the author's tucked left elbow (scan_left_tuck.py,
scan_free_grip.py). This poses the plain master rig the way an animator would: two-bone IK per arm with a
pole target for the elbow direction, hands pinned to the shovel at the accepted R14 grasp (hand matrix
relative to the shovel), legs by IK to planted feet, torso by direct forward bend. Checks: wrist and elbow
angles against AAOS normal ranges, arm/sleeve vs torso mesh crossings. Renders review views.
Usage: blender -b MASTER.blend --python ik_key.py -- PARAMS.json OUTDIR TAG
"""
import bpy, sys, json, math
from pathlib import Path
from mathutils import Matrix, Vector, Euler, Quaternion
from mathutils.bvhtree import BVHTree

H = Path(__file__).resolve().parent
A = H.parent
argv = sys.argv[sys.argv.index('--') + 1:]
P = json.loads((H / argv[0]).read_text())
out = H / argv[1]
out.mkdir(parents=True, exist_ok=True)
tag = argv[2]
scene = bpy.context.scene
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
pb = rig.pose.bones
W = rig.matrix_world

# --- equipment from the dig scene: the reviewed shovel and soil lump; spear and forearm straps hidden.
lib = A.parent / 'sleeve_join_r1' / 'out' / 'r16_sleeve_join.blend'
with bpy.data.libraries.load(str(lib), link=False) as (src, dst):
    dst.objects = [n for n in src.objects if n in ('B3_Shovel', 'B3_Soil_Lump')]
for o in dst.objects:
    scene.collection.objects.link(o)
    o.parent = None
    o.hide_render = False
for n in ('Byzantine_Right_Hand_Spear', 'Shield_Leather_Forearm_Band', 'Shield_Band_lower_Rivet', 'Shield_Band_upper_Rivet', 'Shared_Humanoid_Height'):
    if n in bpy.data.objects:
        bpy.data.objects[n].hide_render = True
shovel = bpy.data.objects['B3_Shovel']
# Restore the shovel's own shaft thickness (R13 thinned it from 17 mm to 8 mm radius to fit the closed fist).
_R = P.get('shaft_radius', 0.017)
_wood = {i for f in shovel.data.polygons if shovel.data.materials[f.material_index].name == 'B2_Shovel_Wood' for i in f.vertices}
_cur = max(math.hypot(shovel.data.vertices[i].co.x, shovel.data.vertices[i].co.y) for i in _wood)
for i in _wood:
    v = shovel.data.vertices[i]; v.co.x *= _R / _cur; v.co.y *= _R / _cur
shovel.data.update()
soil = bpy.data.objects['B3_Soil_Lump']
soil.hide_render = not P.get('soil', False)

# --- closed fists: the accepted grasp's finger poses (R13 profile reference basis, fixed bones).
prof = json.loads((A / 'dig_complete_r13' / 'profile.json').read_text())
for n in prof['fixed']:
    if n in pb and any(n.startswith(f) for f in ('thumb', 'index', 'middle', 'ring', 'pinky')):
        pb[n].rotation_mode = 'QUATERNION'
        fist = Matrix(prof['reference_basis'][n]).to_quaternion()
        pb[n].rotation_quaternion = Quaternion().slerp(fist, 1 - P.get('finger_open', 0.0))

for b in pb:
    b.rotation_mode = 'QUATERNION'


def world_rot(name, axis, deg):
    """Rotate a pose bone about a WORLD axis by deg (applied on top of its current pose)."""
    bpy.context.view_layer.update()
    b = pb[name]
    M = W @ b.matrix
    R = Matrix.Rotation(math.radians(deg), 4, Vector(axis))
    piv = M.translation.copy()
    newM = Matrix.Translation(piv) @ R @ Matrix.Translation(-piv) @ M
    b.matrix = W.inverted() @ newM
    bpy.context.view_layer.update()


# --- body: hips down, forward bend at the hips and spine (about the hips' side axis), small turn.
bpy.context.view_layer.update()
pb['pelvis'].location = Vector(pb['pelvis'].location)  # keep
pel = pb['pelvis']
pel.matrix = W.inverted() @ (Matrix.Translation(Vector(P['pelvis_offset'])) @ (W @ pel.matrix))
bpy.context.view_layer.update()
world_rot('pelvis', (0, 0, 1), P.get('turn_deg', 0))
side = Matrix.Rotation(math.radians(P.get('turn_deg', 0)), 3, 'Z') @ Vector((1, 0, 0))   # bend about the TURNED body's side axis
world_rot('pelvis', side, P['pelvis_bend_deg'])
for n, d in zip(('spine_01', 'spine_02', 'spine_03'), P['spine_bend_deg']):
    world_rot(n, side, d)
world_rot('neck_01', side, P.get('neck_deg', -15))
world_rot('Head', side, P.get('head_deg', -15))
for n, e in P.get('clavicles', {}).items():
    world_rot(n, (0, 1, 0), e)
_up = ((W @ pb['neck_01'].matrix).translation - (W @ pb['pelvis'].matrix).translation).normalized()
for n, e in P.get('clavicle_protract', {}).items():   # shoulder forward around the torso's up axis
    world_rot(n, _up, -e if n.endswith('_l') else e)

# --- anatomical wrist solver (author 2026-10-06: left palm up with the wrist bent BACK and the forearm rising
# from below, as in the downloaded hand photo). Hand axes from the rig: fingers = wrist -> middle knuckle,
# radial = pinky -> index knuckle, palm normal from their cross product. Forearm rotation is measured from the
# elbow hinge: neutral palm = perpendicular to the arm plane (palm down in the T-pose), supination = palm
# turning toward the flexion side (toward the shoulder). Wrist extension = fingers toward the back of the hand.
def hand_axes(s_):
    inv = rig.data.bones['hand_' + s_].matrix_local.inverted()
    f = (inv @ rig.data.bones['middle_01_' + s_].head_local).normalized()
    r = (inv @ rig.data.bones['index_01_' + s_].head_local) - (inv @ rig.data.bones['pinky_01_' + s_].head_local)
    r = (r - f * r.dot(f)).normalized()
    return f, r, (f.cross(r) if s_ == 'l' else r.cross(f))


HAX = {s_: hand_axes(s_) for s_ in 'lr'}
for s_ in 'lr':   # rest wrist offsets: fingers vs forearm axis, along the palm normal and the radial axis
    _Rr = (W @ rig.data.bones['hand_' + s_].matrix_local).to_3x3().normalized()
    _f, _r, _n = [(_Rr @ v).normalized() for v in HAX[s_]]
    _a = (W @ rig.data.bones['hand_' + s_].head_local - W @ rig.data.bones['lowerarm_' + s_].head_local).normalized()
    print('REST_WRIST', s_, 'ext %.1f dev %.1f palm' % (math.degrees(math.asin(-_f.dot(_n) if False else -_a.dot(_n))), math.degrees(math.asin(_a.dot(_r)))),
          [round(c, 2) for c in _n], 'f.a %.3f' % _f.dot(_a), flush=True)


def wrist_decomp(s_, S, E, Wr, Rh):
    a = (Wr - E).normalized()
    se = S - E
    fd = se - a * se.dot(a)
    if fd.length < 1e-6:
        return None
    fd.normalize()
    h = se.cross(Wr - E).normalized()
    n0 = -h if s_ == 'l' else h
    f, r, n = [(Rh @ v).normalized() for v in HAX[s_]]
    npj = n - a * n.dot(a)
    ps = math.degrees(math.atan2(npj.dot(fd), npj.dot(n0)))
    n1 = n0 * math.cos(math.radians(ps)) + fd * math.sin(math.radians(ps))
    r1 = n1.cross(a) if s_ == 'l' else a.cross(n1)
    ext = math.degrees(math.asin(max(-1, min(1, -f.dot(n1)))))
    dev = math.degrees(math.asin(max(-1, min(1, f.dot(r1)))))
    return {'supination': ps, 'extension': ext, 'deviation_radial': dev, 'palm_up': n.z, 'thumb_to_blade': r.dot(zt) if 'zt' in globals() else 0.0}


def cuirass_tree_early():
    dg = bpy.context.evaluated_depsgraph_get()
    eo = bpy.data.objects['Byzantine_Quilted_Cuirass'].evaluated_get(dg)
    me = eo.to_mesh()
    t = BVHTree.FromPolygons([eo.matrix_world @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons], all_triangles=False)
    eo.to_mesh_clear()
    return t


def heads(names):
    bpy.context.view_layer.update()
    return {n: (W @ pb[n].matrix).translation.copy() for n in names}

# --- left arm first, by forward kinematics from a natural underhand grip (author 2026-10-06: "Left forearm up",
# thumbs toward the blade, wrist bent back as in the hand photo; shovel out front). Upper-arm direction, forearm
# direction, forearm rotation, wrist extension and deviation are searched; the hand's calibrated fist channel
# (R14) then fixes the shaft line, and the right hand is placed on that line. The shovel follows the hands.
# shield on the back is placed before the arms so the arm searches can keep the elbows out of it
# (author 2026-10-06: "the elbow ... stretch all the way back and through his shield").
_shield = bpy.data.objects['Byzantine_Left_Forearm_Shield']
_shield_mount = Matrix(json.loads((A / 'dig_complete_r13' / 'out' / 'cycle_checks.json').read_text())['equipment']['shield_mount'])
_shield.parent = None
_shield.matrix_world = W @ pb['spine_02'].matrix @ _shield_mount
bpy.context.view_layer.update()
_dg = bpy.context.evaluated_depsgraph_get()
_seo = _shield.evaluated_get(_dg); _sme = _seo.to_mesh()
SHIELD_T = BVHTree.FromPolygons([_seo.matrix_world @ v.co for v in _sme.vertices], [list(q.vertices) for q in _sme.polygons], all_triangles=False)
_seo.to_mesh_clear()


def shield_clear(pts):
    best = 1.0
    for q in pts:
        hit = SHIELD_T.find_nearest(q)
        if hit[0] is not None:
            best = min(best, hit[3])
    return best


LEFT_FK = None
RIGHT_FIX = None
if P.get('left_fk'):
    FK = P['left_fk']
    _cal = json.loads((A / 'dig_grip_r14' / 'surface_calibration.json').read_text())['l']
    C_l = Matrix(_cal['channel_hand_local']); nrm_l = Vector(_cal['normal_hand_local']).normalized()
    _tz = math.radians(P.get('turn_deg', 0))
    ub = ((W @ pb['neck_01'].matrix).translation - (W @ pb['pelvis'].matrix).translation).normalized()
    fb = Matrix.Rotation(_tz, 3, 'Z') @ Vector((0, -1, 0)); fb = (fb - ub * fb.dot(ub)).normalized()
    sb = ub.cross(fb)                                                   # body left
    S_l = (W @ pb['upperarm_l'].matrix).translation.copy(); S_r = (W @ pb['upperarm_r'].matrix).translation.copy()
    _bl = rig.data.bones
    La_ = (_bl['lowerarm_l'].head_local - _bl['upperarm_l'].head_local).length
    Lb_ = (_bl['hand_l'].head_local - _bl['lowerarm_l'].head_local).length
    Bl = Matrix(HAX['l']).transposed()
    _off = P.get('palm_offset_m', 0.0)
    _str = P.get('station_r', 0.18)
    tR = FK.get('right_target', [0.22, 0.0, 0.0])                      # right grip [forward, up, outward] of the right shoulder
    rad = math.radians
    cands = []
    for ff in FK.get('upper_flex', [0, 10, 20, 30, 40]):
        for ab in FK.get('upper_abd', [0, 8, 16, 24]):
            ud = (-ub * math.cos(rad(ff)) + fb * math.sin(rad(ff)))
            ud = (ud * math.cos(rad(ab)) + sb * math.sin(rad(ab))).normalized()
            E = S_l + ud * La_
            for psi in FK.get('fore_yaw', list(range(0, 90, 10))):
                for th in FK.get('fore_elev', list(range(-10, 50, 10))):
                    a = (fb * math.cos(rad(th)) * math.cos(rad(psi)) - sb * math.cos(rad(th)) * math.sin(rad(psi)) + ub * math.sin(rad(th))).normalized()
                    inner = math.degrees((S_l - E).angle(a))
                    if not FK.get('elbow_inner_min', 40) <= inner <= 170:
                        continue
                    Wr = E + a * Lb_
                    se = S_l - E
                    fd = (se - a * se.dot(a)).normalized()
                    n0 = -se.cross(Wr - E).normalized()
                    for sup in FK.get('sup', [50, 65, 80, 90]):
                        n1 = n0 * math.cos(rad(sup)) + fd * math.sin(rad(sup)); r1 = n1.cross(a)
                        for ext in FK.get('ext', [10, 25, 40, 55]):
                            f1 = a * math.cos(rad(ext)) - n1 * math.sin(rad(ext)); nn = n1 * math.cos(rad(ext)) + a * math.sin(rad(ext))
                            if nn.z < FK.get('palm_up_min', 0.4):
                                continue
                            for dev in FK.get('dev', [-30, -20, -10, 0, 10]):
                                f = f1 * math.cos(rad(dev)) + r1 * math.sin(rad(dev)); r = r1 * math.cos(rad(dev)) - f1 * math.sin(rad(dev))
                                Rh = Matrix((f, r, nn)).transposed() @ Bl.transposed()
                                Mh = Rh.to_4x4(); Mh.translation = Wr
                                Cw = Mh @ Matrix.Translation(nrm_l * _off) @ C_l
                                Lc = Cw.translation.copy(); zc = Vector(Cw.to_3x3().col[2]).normalized()
                                if zc.dot(r) < 0:
                                    zc = -zc
                                az = math.degrees(math.atan2(zc.x, -zc.y)); pit = math.degrees(math.asin(max(-1, min(1, -zc.z))))
                                for g in FK.get('gap', [0.36, 0.40, 0.44, 0.48]):
                                    R = Lc - zc * g
                                    rel = R - S_r
                                    tipv = R + zc * (1.3 - _str)
                                    cost = (((rel.dot(fb) - tR[0]) / FK.get('right_tol', [0.05, 0.06, 0.06])[0]) ** 2 + ((rel.dot(ub) - tR[1]) / FK.get('right_tol', [0.05, 0.06, 0.06])[1]) ** 2 + ((-rel.dot(sb) - tR[2]) / FK.get('right_tol', [0.05, 0.06, 0.06])[2]) ** 2
                                            + ((az - FK.get('az', 10)) / 8) ** 2 + ((pit - FK.get('pitch', 40)) / FK.get('pitch_tol', 6)) ** 2
                                            + ((tipv.x - FK.get('tip_x', 0.12)) / 0.08) ** 2
                                            + ((sup - FK.get('sup_t', 80)) / 25) ** 2 + ((ext - FK.get('ext_t', 35)) / 20) ** 2 + ((dev - FK.get('dev_t', -12)) / 15) ** 2
                                            + ((tipv.z - FK.get('tip_z', 0.35)) / 0.1) ** 2)
                                    cands.append((cost, ff, ab, psi, th, sup, ext, dev, g, E.copy(), Mh.copy(), R.copy(), zc.copy(), tipv.copy(), az, pit))
    cands.sort(key=lambda t: t[0])
    print('LEFT_FK candidates', len(cands), flush=True)
    _CT = cuirass_tree_early()
    _pr = heads(['spine_02'])['spine_02']
    _ll, _nn, _ii, _dd = _CT.find_nearest(_pr)
    _flip = -1 if (_pr - _ll).dot(_nn) > 0 else 1

    def _clr(p):
        l_, n_, i_, d_ = _CT.find_nearest(p)
        return 1.0 if l_ is None else (d_ if _flip * (p - l_).dot(n_) >= 0 else -d_)
    # right arm on each candidate shaft (author: right elbow up and out, palm down on top, thumb toward the blade):
    # roll of the fist about the shaft and elbow swivel are sampled; the best anatomical right arm is added to the cost.
    _calr = json.loads((A / 'dig_grip_r14' / 'surface_calibration.json').read_text())['r']
    C_r = Matrix(_calr['channel_hand_local']); nrm_r = Vector(_calr['normal_hand_local']).normalized()
    _hbr = rig.data.bones['hand_r'].matrix_local.inverted()
    rad_r = (_hbr @ _bl['index_01_r'].head_local) - (_hbr @ _bl['pinky_01_r'].head_local)
    Lar = (_bl['lowerarm_r'].head_local - _bl['upperarm_r'].head_local).length
    Lbr = (_bl['hand_r'].head_local - _bl['lowerarm_r'].head_local).length
    WR = {**dict(sup=-10, ext=15, dev=-5, palm_up_max=-0.05, elbow_rise=0.0, elbow_out=0.2, elbow_w=4.0), **P.get('wrist_r', {})}

    def right_best(R, zc):
        upp_ = (Vector((0, 0, 1)) - zc * zc.z).normalized()
        best_ = None
        for roll_ in range(-180, 180, 15):
            for s1 in (1, -1):
                zc_ = zc * s1; xc = upp_; yc = zc_.cross(xc)
                Cw = Matrix((xc, yc, zc_)).transposed().to_4x4(); Cw.translation = R
                Cw = Matrix.Translation(R) @ Matrix.Rotation(rad(roll_), 4, zc) @ Matrix.Translation(-R) @ Cw
                Mh_ = Cw @ C_r.inverted() @ Matrix.Translation(-nrm_r * _off)
                if (Mh_.to_3x3() @ rad_r).normalized().dot(zc) <= 0:
                    continue
                Rh_ = Mh_.to_3x3(); Wr_ = Mh_.translation
                d_ = (Wr_ - S_r).length
                if d_ > Lar + Lbr - 0.005 or d_ < abs(Lar - Lbr) + 0.02:
                    continue
                u_ = (Wr_ - S_r) / d_
                ca = (Lar * Lar + d_ * d_ - Lbr * Lbr) / (2 * Lar * d_)
                Cc = S_r + u_ * Lar * ca; rho = Lar * math.sqrt(max(0, 1 - ca * ca))
                v1 = Vector((0, 0, -1)); v1 = (v1 - u_ * v1.dot(u_)).normalized(); v2 = u_.cross(v1)
                for phi_ in range(0, 360, 15):
                    E_ = Cc + rho * (math.cos(rad(phi_)) * v1 + math.sin(rad(phi_)) * v2)
                    dc_ = wrist_decomp('r', S_r, E_, Wr_, Rh_)
                    if dc_ is None or not (-80 <= dc_['supination'] <= 88 and WR.get('ext_min', -55) <= dc_['extension'] <= 65 and WR.get('dev_min', -32) <= dc_['deviation_radial'] <= 20) or dc_['palm_up'] > WR['palm_up_max']:
                        continue
                    if E_.z - S_r.z < WR.get('elbow_min_rise', -1.0) or (E_ - S_r).dot(-sb) < WR.get('elbow_min_out', -1.0):
                        continue
                    if WR.get('elbow_max_back') is not None and -(E_ - S_r).dot(fb) > WR['elbow_max_back']:
                        continue
                    if WR.get('elbow_max_rise') is not None and E_.z - S_r.z > WR['elbow_max_rise']:
                        continue
                    if WR.get('shield_clearance_m') and shield_clear([S_r.lerp(E_, t) for t in (0.5, 0.75, 1.0)] + [E_.lerp(Wr_, t) for t in (0.25, 0.5)]) < WR['shield_clearance_m']:
                        continue
                    c_ = ((dc_['supination'] - WR['sup']) / 15) ** 2 + ((dc_['extension'] - WR['ext']) / 15) ** 2 + ((dc_['deviation_radial'] - WR['dev']) / 10) ** 2
                    c_ += WR['elbow_w'] * (((max(0, WR['elbow_rise'] - (E_.z - S_r.z))) / 0.05) ** 2 + ((max(0, WR['elbow_out'] - (E_ - S_r).dot(-sb))) / 0.05) ** 2)
                    if best_ is None or c_ < best_[0]:
                        if WR.get('presearch_clearance') and min(_clr(p_) for p_ in [S_r.lerp(E_, t) for t in (0.6, 0.8, 1.0)] + [E_.lerp(Wr_, t) for t in (0.25, 0.5, 0.75, 1.0)]) < WR.get('clearance_m', 0.01):
                            continue
                        best_ = (c_, roll_, phi_, dc_, E_ - S_r, E_.copy(), Mh_.copy())
        return best_

    if P.get('joint_shaft'):   # search the shaft line itself against both arms (author: right elbow up, looking down)
        JS = P['joint_shaft']
        _hbl = rig.data.bones['hand_l'].matrix_local.inverted()
        rad_l = (_hbl @ _bl['index_01_l'].head_local) - (_hbl @ _bl['pinky_01_l'].head_local)
        WL = {**dict(sup=75, ext=35, dev=-15, sup_min=30, ext_min=0, palm_up_min=0.3, tuck_w=0.3, elbow_above_wrist_max=0.06), **P.get('wrist_l', {})}

        def left_best(Lp, zc):
            upp_ = (Vector((0, 0, 1)) - zc * zc.z).normalized()
            best_ = None
            for roll_ in range(-180, 180, 15):
                for s1 in (1, -1):
                    zc_ = zc * s1; xc = upp_; yc = zc_.cross(xc)
                    Cw = Matrix((xc, yc, zc_)).transposed().to_4x4(); Cw.translation = Lp
                    Cw = Matrix.Translation(Lp) @ Matrix.Rotation(rad(roll_), 4, zc) @ Matrix.Translation(-Lp) @ Cw
                    Mh_ = Cw @ C_l.inverted() @ Matrix.Translation(-nrm_l * _off)
                    if (Mh_.to_3x3() @ rad_l).normalized().dot(zc) <= 0:
                        continue
                    Rh_ = Mh_.to_3x3(); Wr_ = Mh_.translation
                    d_ = (Wr_ - S_l).length
                    if d_ > La_ + Lb_ - 0.005 or d_ < abs(La_ - Lb_) + 0.02:
                        continue
                    u_ = (Wr_ - S_l) / d_
                    ca = (La_ * La_ + d_ * d_ - Lb_ * Lb_) / (2 * La_ * d_)
                    Cc = S_l + u_ * La_ * ca; rho = La_ * math.sqrt(max(0, 1 - ca * ca))
                    v1 = Vector((0, 0, -1)); v1 = (v1 - u_ * v1.dot(u_)).normalized(); v2 = u_.cross(v1)
                    for phi_ in range(0, 360, 15):
                        E_ = Cc + rho * (math.cos(rad(phi_)) * v1 + math.sin(rad(phi_)) * v2)
                        dc_ = wrist_decomp('l', S_l, E_, Wr_, Rh_)
                        if dc_ is None:
                            continue
                        why_ = ('sup' if not WL['sup_min'] <= dc_['supination'] <= 95 else 'ext' if not WL['ext_min'] <= dc_['extension'] <= WL.get('ext_max', 65) else
                                'dev' if not -35 <= dc_['deviation_radial'] <= 20 else 'palm' if dc_['palm_up'] < WL['palm_up_min'] else
                                'elbow_high' if E_.z > S_l.z - 0.03 else 'forearm_down' if E_.z > Wr_.z + WL['elbow_above_wrist_max'] else None)
                        if why_:
                            JSD['L_' + why_] = JSD.get('L_' + why_, 0) + 1
                            continue
                        tuck = S_l - ub * 0.24 + sb * 0.05
                        c_ = ((dc_['supination'] - WL['sup']) / 20) ** 2 + ((dc_['extension'] - WL['ext']) / 20) ** 2 + ((dc_['deviation_radial'] - WL['dev']) / 12) ** 2
                        c_ += WL['tuck_w'] * ((E_ - tuck).length / 0.10) ** 2
                        if best_ is not None and c_ >= best_[0]:
                            continue
                        if min(_clr(p_) for p_ in [S_l.lerp(E_, t) for t in (0.6, 0.8, 1.0)] + [E_.lerp(Wr_, t) for t in (0.25, 0.5, 0.75, 1.0)]) < P.get('arm_clearance_m', 0.02):
                            JSD['L_torso'] = JSD.get('L_torso', 0) + 1
                            continue
                        best_ = (c_, roll_, phi_, dc_, E_.copy(), Mh_.copy())
            return best_

        found = []
        JSD = {}
        _head_c = heads(['Head'])['Head'] + ub * 0.08          # middle of the head (the head is not yet turned to the blade)

        def shaft_lines():
            if 'tips' in JS:   # blade tip fixed (e.g. in the ground); the right hand follows from heading and pitch
                for tp in JS['tips']:
                    for azb in JS.get('az_body', [0, 15, 30, 45]):
                        for pit_ in JS.get('pitch', [35, 45, 55, 65]):
                            hd = fb * math.cos(rad(azb)) + sb * math.sin(rad(azb))
                            zc_ = (hd * math.cos(rad(pit_)) - Vector((0, 0, 1)) * math.sin(rad(pit_))).normalized()
                            Rp = Vector(tp) - zc_ * (1.3 - _str)
                            rel = Rp - S_r
                            yield (round(rel.dot(fb), 2), round(rel.dot(ub), 2), round(-rel.dot(sb), 2)), azb, pit_, Rp, zc_
                return
            for fw in JS.get('fwd', [0.06, 0.10, 0.14]):
                for upv in JS.get('up', [0.0, 0.06, 0.12]):
                    for ou in JS.get('out', [-0.04, 0.02, 0.08]):
                        Rp = S_r + fb * fw + ub * upv - sb * ou
                        for azb in JS.get('az_body', [0, 15, 30, 45]):
                            for pit_ in JS.get('pitch', [35, 45, 55, 65]):
                                hd = fb * math.cos(rad(azb)) + sb * math.sin(rad(azb))
                                zc_ = (hd * math.cos(rad(pit_)) - Vector((0, 0, 1)) * math.sin(rad(pit_))).normalized()
                                yield (fw, upv, ou), azb, pit_, Rp, zc_

        for (fw, upv, ou), azb, pit_, Rp, zc_ in shaft_lines():
                    if (Rp - S_r).length < JS.get('hand_min_dist', 0.0) or (Rp - S_r).length > 0.5 or _clr(Rp) < JS.get('hand_body_clear', -1.0):
                        continue
                    if (Rp - _head_c).length < JS.get('hand_head_clear', 0.0):
                        continue
                    if True:
                        if True:
                            tipv = Rp + zc_ * (1.3 - _str)
                            if not (JS.get('tip_z', [0.08, 0.45])[0] <= tipv.z <= JS.get('tip_z', [0.08, 0.45])[1]):
                                continue
                            rb = right_best(Rp, zc_)
                            if rb is None:
                                continue
                            JSD['right_ok'] = JSD.get('right_ok', 0) + 1
                            for g in JS.get('gap', [0.40, 0.46, 0.52]):
                                lb = left_best(Rp + zc_ * g, zc_)
                                if lb is None:
                                    continue
                                cost = rb[0] + lb[0] + ((tipv.x - JS.get('tip_x', 0.12)) / 0.08) ** 2 + ((pit_ - JS.get('pitch_t', 45)) / JS.get('pitch_tol', 10)) ** 2
                                if 'tip_y' in JS:
                                    cost += ((tipv.y - JS['tip_y']) / JS.get('tip_y_tol', 0.1)) ** 2
                                found.append((cost, fw, upv, ou, azb, pit_, g, rb, lb, Rp.copy(), zc_.copy(), tipv.copy()))
        found.sort(key=lambda t: t[0])
        print('JOINT_SHAFT found', len(found), JSD, flush=True)
        for f_ in found[:5]:
            print('JS', json.dumps({'cost': round(f_[0], 1), 'hand_fwd_up_out': f_[1:4], 'az_body': f_[4], 'pitch': f_[5], 'gap': f_[6],
                                    'right': [round(f_[7][0], 1), {k: round(v) for k, v in f_[7][3].items() if k != 'thumb_to_blade'}, [round(v, 2) for v in (f_[7][4].dot(fb), f_[7][4].z, f_[7][4].dot(-sb))]],
                                    'left': [round(f_[8][0], 1), {k: round(v) for k, v in f_[8][3].items() if k != 'thumb_to_blade'}, [round(v, 2) for v in (f_[8][4] - S_l)]],
                                    'tip': [round(v, 2) for v in f_[11]]}), flush=True)
        assert found, 'no shaft line suits both arms'
        f_ = found[0]
        lb = f_[8]
        R, zc, tipv, g = f_[9], f_[10], f_[11], f_[6]
        LEFT_FK = (f_[0], None, None, None, None, lb[3]['supination'], lb[3]['extension'], lb[3]['deviation_radial'], g, lb[4], lb[5], R, zc, tipv,
                   math.degrees(math.atan2(zc.x, -zc.y)), math.degrees(math.asin(-zc.z)))
        P['right_grip'] = list(R); P['station_l'] = _str + g; P['blade_tip'] = list(tipv)
        RIGHT_FIX = (f_[7][5], f_[7][6])
        if P.get('scan_only'):
            import os
            os._exit(0)
    if P.get('right_scan'):   # feasibility map: right hand placement x shaft direction -> best right arm
        RS = P['right_scan']
        for fw in RS.get('fwd', [0.08, 0.14, 0.20, 0.26]):
            for upv in RS.get('up', [-0.05, 0.03, 0.11]):
                for ou in RS.get('out', [-0.10, -0.03, 0.04]):
                    Rp = S_r + fb * fw + ub * upv - sb * ou
                    hits = []
                    for azb in RS.get('az_body', [0, 15, 30, 45]):
                        for pit_ in RS.get('pitch', [35, 45, 55, 65]):
                            hd = fb * math.cos(rad(azb)) + sb * math.sin(rad(azb))
                            zc_ = (hd * math.cos(rad(pit_)) - Vector((0, 0, 1)) * math.sin(rad(pit_))).normalized()
                            rb = right_best(Rp, zc_)
                            if rb:
                                hits.append((round(rb[0], 1), azb, pit_, [round(v, 2) for v in (rb[4].dot(fb), rb[4].z, rb[4].dot(-sb))], {k: round(v) for k, v in rb[3].items() if k != 'thumb_to_blade'}))
                    hits.sort(key=lambda t: t[0])
                    print('RSCAN', json.dumps({'hand_fwd_up_out': [fw, upv, ou], 'n': len(hits), 'best': hits[:2]}), flush=True)
        import os
        os._exit(0)
    pool = []
    for c in ([] if P.get('joint_shaft') else cands[:FK.get('pool', 3000)]):
        E, Mh = c[9], c[10]
        Wr = Mh.translation
        if min(_clr(p) for p in [S_l.lerp(E, t) for t in (0.6, 0.8, 1.0)] + [E.lerp(Wr, t) for t in (0.25, 0.5, 0.75, 1.0)]) < P.get('arm_clearance_m', 0.02):
            continue
        pool.append(c)
        if len(pool) >= FK.get('pool_right', 300):
            break
    joint = []
    for c in pool:
        rb = right_best(c[11], c[12])
        if rb is None:
            continue
        joint.append((c[0] + FK.get('right_w', 1.0) * rb[0], c, rb))
    joint.sort(key=lambda t: t[0])
    if not P.get('joint_shaft'):
        print('JOINT pool', len(pool), 'with right arm', len(joint), flush=True)
        assert joint, 'no left-arm FK candidate with a valid right arm'
        LEFT_FK = joint[0][1]
        _rb = joint[0][2]
    else:
        _rb = f_[7]
    print('RIGHT_PRE', json.dumps({'cost': round(_rb[0], 2), 'roll': _rb[1], 'swivel': _rb[2], 'wrist': {k: round(v, 1) for k, v in _rb[3].items()},
                                   'elbow_minus_shoulder': [round(v, 3) for v in _rb[4]]}), flush=True)
    cost, ff, ab, psi, th, sup, ext, dev, g, E, Mh, R, zc, tipv, az, pit = LEFT_FK
    P['right_grip'] = list(R); P['station_l'] = _str + g
    P['blade_tip'] = list(tipv)
    print('LEFT_FK', json.dumps({'cost': round(cost, 2), 'upper_flex': ff, 'upper_abd': ab, 'fore_yaw': psi, 'fore_elev': th, 'sup': sup, 'ext': ext, 'dev': dev,
                                 'gap': g, 'shaft_az': round(az, 1), 'pitch': round(pit, 1), 'right_grip': [round(v, 3) for v in R], 'tip': [round(v, 3) for v in tipv],
                                 'right_rel_shoulder_fwd_up_out': [round((R - S_r).dot(fb), 3), round((R - S_r).dot(ub), 3), round(-(R - S_r).dot(sb), 3)]}), flush=True)
    if P.get('scan_only'):
        import os
        os._exit(0)

# --- shovel: blade tip at the dig spot, shaft toward the right grip point (or heading/pitch from the right grip).
if 'right_grip_body' in P and not LEFT_FK:   # [forward, down, outward] from the posed right shoulder, in the turned body frame
    _f = Matrix.Rotation(math.radians(P.get('turn_deg', 0)), 3, 'Z') @ Vector((0, -1, 0))
    _s = Matrix.Rotation(math.radians(P.get('turn_deg', 0)), 3, 'Z') @ Vector((1, 0, 0))
    _u = ((W @ pb['neck_01'].matrix).translation - (W @ pb['pelvis'].matrix).translation).normalized()
    _a, _b, _c = P['right_grip_body']
    P['right_grip'] = list((W @ pb['upperarm_r'].matrix).translation + _f * _a - _u * _b - _s * _c)
rgrip = Vector(P['right_grip'])
if 'left_grip_body' in P and not LEFT_FK:   # shaft through both hands: left grip [forward, down, outward] from the posed left shoulder
    _a, _b, _c = P['left_grip_body']
    _lg = (W @ pb['upperarm_l'].matrix).translation + _f * _a - _u * _b + _s * _c
    P['station_l'] = P.get('station_r', 0.18) + (_lg - rgrip).length
    _z = (_lg - rgrip).normalized()
    tip = rgrip + (1.3 - P.get('station_r', 0.18)) * _z
    print('SHOVEL', json.dumps({'az': round(math.degrees(math.atan2(_z.x, -_z.y)), 1), 'pitch': round(math.degrees(math.asin(-_z.z)), 1),
                                'station_l': round(P['station_l'], 3), 'tip': [round(c, 3) for c in tip]}), flush=True)
elif 'shovel_az_deg' in P and not LEFT_FK:
    _az, _pt = math.radians(P['shovel_az_deg']), math.radians(P['shovel_pitch_deg'])
    tip = rgrip + (1.3 - P.get('station_r', 0.18)) * Vector((math.sin(_az) * math.cos(_pt), -math.cos(_az) * math.cos(_pt), -math.sin(_pt)))
else:
    tip = Vector(P['blade_tip'])
z = (tip - rgrip).normalized()                       # shaft axis top -> blade
st_r = 0.18
top = tip - z * 1.3
xh = z.cross(Vector((0, 0, 1))).normalized()
y = z.cross(xh)
T = Matrix((xh, y, z)).transposed().to_4x4()
T.translation = top
roll = P.get('shaft_roll_deg', 0)
if roll:
    T = T @ Matrix.Rotation(math.radians(roll), 4, 'Z')
shovel.matrix_world = W @ T
if P.get('look_at_blade'):
    _look = tip - z * P['look_at_blade'].get('back_m', 0.12)
    _face_l = (W @ rig.data.bones['Head'].matrix_local).to_3x3().normalized().inverted() @ Vector((0, -1, 0))
    for _n, _share in (('neck_01', P['look_at_blade'].get('neck_share', 0.45)), ('Head', 1.0)):
        bpy.context.view_layer.update()
        _Mh = (W @ pb['Head'].matrix)
        _eye = _Mh.translation + _Mh.to_3x3().normalized() @ Vector(P['look_at_blade'].get('eye_local', (0, 0.09, 0)))
        _face = (_Mh.to_3x3().normalized() @ _face_l).normalized()
        _q = _face.rotation_difference((_look - _eye).normalized())
        if _n == 'neck_01':   # people look down with the eyes too: turn the head only part way, capped
            _LOOK_TOTAL = min(_q.angle * P['look_at_blade'].get('amount', 1.0), math.radians(P['look_at_blade'].get('max_deg', 180)))
            _q = Quaternion(_q.axis, _LOOK_TOTAL * _share)
        else:
            _q = Quaternion(_q.axis, min(_q.angle, max(0.0, _LOOK_TOTAL * (1 - P['look_at_blade'].get('neck_share', 0.45)))))
        _M = W @ pb[_n].matrix
        _piv = _M.translation.copy()
        pb[_n].matrix = W.inverted() @ (Matrix.Translation(_piv) @ _q.to_matrix().to_4x4() @ Matrix.Translation(-_piv) @ _M)
    bpy.context.view_layer.update()
    _Mh = (W @ pb['Head'].matrix)
    print('LOOK', json.dumps({'face_to_blade_deg': round(math.degrees(((_Mh.to_3x3().normalized() @ _face_l)).angle(_look - _Mh.translation)), 1)}), flush=True)
soil.matrix_world = W @ T @ Matrix.Translation((0, -.032, 1.17)) @ Matrix.Diagonal((1, .6, .75, 1))

# --- analytic two-bone IK on joint positions (this rig's bone tails do not point at child joints).
SHORTEST_TWIST = bool(P.get('wrist_solver'))


def heads(names):
    bpy.context.view_layer.update()
    return {n: (W @ pb[n].matrix).translation.copy() for n in names}


def rotate_world(name, R, pivot):
    M = W @ pb[name].matrix
    pb[name].matrix = W.inverted() @ (Matrix.Translation(pivot) @ R.to_4x4() @ Matrix.Translation(-pivot) @ M)
    bpy.context.view_layer.update()


def two_bone(upper, lower, end, target, pole, end_rot=None, twist_share=0.5):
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
    # upper bone: aim at E, then roll so the elbow hinge plane holds the target
    R1 = (E0 - S).rotation_difference(E - S)
    rotate_world(upper, R1.to_matrix(), S)
    h = heads([lower, end])
    ax = (E - S).normalized()
    cur = h[end] - h[lower]; want = target - E
    c1 = (cur - ax * cur.dot(ax)); c2 = (want - ax * want.dot(ax))
    if c1.length > 1e-6 and c2.length > 1e-6:
        roll = c1.normalized().rotation_difference(c2.normalized())
        rotate_world(upper, roll.to_matrix(), S)
    h = heads([lower, end])
    R2 = (h[end] - h[lower]).rotation_difference(target - h[lower])
    rotate_world(lower, R2.to_matrix(), h[lower])
    if end_rot is not None:
        # hand/foot world orientation, with part of its twist about the forearm moved into the forearm
        h = heads([lower, end])
        fa = (h[end] - h[lower]).normalized()
        cur = (W @ pb[end].matrix).to_3x3()
        delta = end_rot @ cur.inverted()
        q = delta.to_quaternion()
        swing_axis = Vector((q.x, q.y, q.z))
        tw = Quaternion((q.w, *(fa * swing_axis.dot(fa)))).normalized()
        tw_ang = tw.angle
        if SHORTEST_TWIST and tw_ang > math.pi:   # p1-p10 took the long way round (residual wrist twist > 100 deg)
            tw_ang -= 2 * math.pi
        part = Quaternion(fa, tw_ang * twist_share * (1 if Vector((tw.x, tw.y, tw.z)).dot(fa) >= 0 else -1))
        rotate_world(lower, part.to_matrix(), h[lower])
        M = W @ pb[end].matrix
        newM = end_rot.to_4x4(); newM.translation = M.translation
        pb[end].matrix = W.inverted() @ newM
        bpy.context.view_layer.update()
    return E


hrel = json.loads((A / 'dig_r17' / 'pose.json').read_text())['locked_grip']['hand_rel_tool']
cal = json.loads((A / 'dig_grip_r14' / 'surface_calibration.json').read_text())
targets = {}
# Grip from intent (author 2026-10-06): both thumbs (radial side) toward the blade; left palm UP under the
# shaft (forearm turned up), right palm DOWN on top. The fist's calibrated channel (R14 surface calibration)
# is aligned with the shaft; the four sign choices of channel axis / palm side are tried and the one meeting
# the intent is kept; an optional extra roll about the shaft fine-tunes it.
zt = (W @ T).to_3x3() @ Vector((0, 0, 1))                      # top -> blade
upp = (Vector((0, 0, 1)) - zt * zt.z).normalized()             # up, perpendicular to the shaft
STATION = {'r': P.get('station_r', 0.18), 'l': P.get('station_l', 0.54)}


def make_grip(s_, roll):
    C = Matrix(cal[s_]['channel_hand_local'])
    nrm = Vector(cal[s_]['normal_hand_local']).normalized()
    hb = rig.data.bones['hand_' + s_].matrix_local.inverted()
    radial = (hb @ rig.data.bones['index_01_' + s_].head_local) - (hb @ rig.data.bones['pinky_01_' + s_].head_local)
    best = None
    for s1 in (1, -1):
        for s2 in (1, -1):
            zc = zt * s1; xc = upp * s2; yc = zc.cross(xc)
            Cw = Matrix((xc, yc, zc)).transposed().to_4x4()
            Cw.translation = (W @ T) @ Vector((0, 0, STATION[s_]))
            if roll:
                Cw = Matrix.Translation(Cw.translation) @ Matrix.Rotation(math.radians(roll), 4, zt) @ Matrix.Translation(-Cw.translation) @ Cw
            Mh = Cw @ C.inverted()
            R3 = Mh.to_3x3()
            thumb = (R3 @ radial).normalized().dot(zt)
            palm_up = (R3 @ nrm).normalized().dot(Vector((0, 0, 1)))
            ok = thumb > 0 and (palm_up > 0 if s_ == 'l' else palm_up < 0)
            score = (1 if ok else 0, abs(palm_up))
            if best is None or score > best[0]:
                best = (score, Mh, thumb, palm_up)
    return best[1] @ Matrix.Translation(-nrm * P.get('palm_offset_m', 0.0)), best[2], best[3], best[0][0]


REST3 = {n: rig.data.bones[n].matrix_local.to_3x3() for n in ('lowerarm_l', 'hand_l', 'lowerarm_r', 'hand_r')}


def wrist_twist(s_):
    h = heads(['lowerarm_' + s_, 'hand_' + s_])
    lo = (W @ pb['lowerarm_' + s_].matrix).to_3x3(); ha = (W @ pb['hand_' + s_].matrix).to_3x3()
    dq = ((REST3['lowerarm_' + s_].inverted() @ REST3['hand_' + s_]).inverted() @ (lo.inverted() @ ha)).to_quaternion()
    fa = (lo.inverted() @ (h['hand_' + s_] - h['lowerarm_' + s_])).normalized()
    v = Vector((dq.x, dq.y, dq.z))
    tw = Quaternion((dq.w, *(fa * v.dot(fa)))).normalized()
    a = math.degrees(tw.angle)
    return a if a <= 180 else 360 - a


# legs first (feet planted flat: the foot's REST world orientation plus yaw, knees forward), then arms
for s_ in 'lr':
    foot_rot = (W @ rig.data.bones['foot_' + s_].matrix_local).to_3x3()
    two_bone('thigh_' + s_, 'calf_' + s_, 'foot_' + s_, Vector(P['ankle_' + s_]), Vector(P['knee_pole_' + s_]),
             end_rot=Matrix.Rotation(math.radians(P.get('foot_yaw_' + s_, 0)), 3, 'Z') @ foot_rot, twist_share=0.0)
targets = {}
WRIST = {}


def place_arm(s_, Mh, E, share):
    """Upper arm aimed at the elbow and rolled so its rest hinge (vertical in the T-pose) is the hinge of the
    shoulder-elbow-wrist plane; forearm swung in that plane; hand set to the grip; part of the forearm rotation
    moved into the forearm bone (shortest way)."""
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
    ang = math.atan2(c1.cross(c2).dot(ax), c1.dot(c2))
    rotate_world(up, Matrix.Rotation(ang, 3, ax), S)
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


def cuirass_tree():
    dg = bpy.context.evaluated_depsgraph_get()
    eo = bpy.data.objects['Byzantine_Quilted_Cuirass'].evaluated_get(dg)
    me = eo.to_mesh()
    t = BVHTree.FromPolygons([eo.matrix_world @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons], all_triangles=False)
    eo.to_mesh_clear()
    return t


if P.get('wrist_solver'):
    CT = cuirass_tree()
    _probe = heads(['spine_02'])['spine_02']
    _l, _n, _i, _d = CT.find_nearest(_probe)
    FLIP = -1 if (_probe - _l).dot(_n) > 0 else 1        # outward normals: the spine point must read inside

    def clearance(p):
        l_, n_, i_, d_ = CT.find_nearest(p)
        return 1.0 if l_ is None else (d_ if FLIP * (p - l_).dot(n_) >= 0 else -d_)

    body_up = ((W @ pb['neck_01'].matrix).translation - (W @ pb['pelvis'].matrix).translation).normalized()
    body_side = Matrix.Rotation(math.radians(P.get('turn_deg', 0)), 3, 'Z') @ Vector((1, 0, 0))
    for s_ in P.get('arm_order', 'lr'):
        if s_ == 'r' and RIGHT_FIX and P.get('use_joint_right', False):
            E, Mh = RIGHT_FIX
            targets['r'] = Mh
            place_arm('r', Mh, E, P.get('twist_share', 0.5))
            hh = heads(['upperarm_r', 'lowerarm_r', 'hand_r'])
            dc_rig = wrist_decomp('r', hh['upperarm_r'], hh['lowerarm_r'], hh['hand_r'], (W @ pb['hand_r'].matrix).to_3x3())
            WRIST['r'] = {'joint_shaft': True, 'rig': dc_rig, 'elbow_minus_shoulder': list(E - hh['upperarm_r'])}
            print('ARM r joint rig', {k: round(v, 2) for k, v in dc_rig.items()}, 'elbow-shoulder', [round(v, 3) for v in E - hh['upperarm_r']], flush=True)
            continue
        if s_ == 'l' and LEFT_FK:
            E, Mh = LEFT_FK[9], LEFT_FK[10]
            targets['l'] = Mh
            place_arm('l', Mh, E, P.get('twist_share', 0.5))
            hh = heads(['upperarm_l', 'lowerarm_l', 'hand_l'])
            dc_rig = wrist_decomp('l', hh['upperarm_l'], hh['lowerarm_l'], hh['hand_l'], (W @ pb['hand_l'].matrix).to_3x3())
            WRIST['l'] = {'left_fk': True, 'rig': dc_rig, 'elbow_minus_shoulder': list(E - hh['upperarm_l'])}
            print('ARM l FK rig', {k: round(v, 2) for k, v in dc_rig.items()}, flush=True)
            continue
        WP = {**{'l': dict(sup=70, ext=30, dev=-12, palm_up_min=0.45), 'r': dict(sup=-10, ext=15, dev=-5, palm_up_max=-0.1)}[s_],
              **P.get('wrist_' + s_, {})}
        up, lo, en = 'upperarm_' + s_, 'lowerarm_' + s_, 'hand_' + s_
        for n in (up, lo, en):
            pb[n].matrix_basis = Matrix()
        h0 = heads([up, lo, en])
        S = h0[up]; La = (h0[lo] - S).length; Lb = (h0[en] - h0[lo]).length
        outward = body_side if s_ == 'l' else -body_side
        best = None
        n_valid = 0
        REJ = {}
        near = None
        NEAR = {}
        for roll in range(-180, 180, 5):
            Mh, thumb, palm_up, ok = make_grip(s_, roll)
            Rh = Mh.to_3x3()
            Wr = Mh.translation
            d = (Wr - S).length
            if d > La + Lb - 0.005 or d < abs(La - Lb) + 0.02:
                REJ['reach %.2f/%.2f' % (d, La + Lb)] = REJ.get('reach %.2f/%.2f' % (d, La + Lb), 0) + 1
                continue
            u = (Wr - S) / d
            ca = (La * La + d * d - Lb * Lb) / (2 * La * d)
            C = S + u * La * ca; rho = La * math.sqrt(max(0, 1 - ca * ca))
            v1 = Vector((0, 0, -1)); v1 = (v1 - u * v1.dot(u)).normalized(); v2 = u.cross(v1)
            for phi in range(0, 360, 5):
                E = C + rho * (math.cos(math.radians(phi)) * v1 + math.sin(math.radians(phi)) * v2)
                dc = wrist_decomp(s_, S, E, Wr, Rh)
                why = None
                if dc is None or dc['thumb_to_blade'] < 0.2:
                    why = 'thumb'
                elif not WP.get('sup_min', -80) <= dc['supination'] <= WP.get('sup_max', 95):
                    why = 'forearm_rotation'
                elif not WP.get('ext_min', -55) <= dc['extension'] <= 65:
                    why = 'wrist_flex_ext'
                elif not WP.get('dev_min', -32) <= dc['deviation_radial'] <= 20:
                    why = 'wrist_deviation'
                elif s_ == 'l' and dc['palm_up'] < WP['palm_up_min']:
                    why = 'palm_not_up'
                elif s_ == 'l' and (E.z > S.z - 0.03 or E.z > Wr.z + WP.get('elbow_above_wrist_max', 1.0)):
                    why = 'elbow_high'
                elif s_ == 'r' and dc['palm_up'] > WP['palm_up_max']:
                    why = 'palm_not_down'
                elif s_ == 'r' and (E.z - S.z < WP.get('elbow_min_rise', -1.0) or (E - S).dot(outward) < WP.get('elbow_min_out', -1.0)):
                    why = 'elbow_low'
                elif WP.get('shield_clearance_m') and shield_clear([S.lerp(E, t) for t in (0.5, 0.75, 1.0)] + [E.lerp(Wr, t) for t in (0.25, 0.5)]) < WP['shield_clearance_m']:
                    why = 'shield'
                clr = min(clearance(p) for p in [S.lerp(E, t) for t in (0.6, 0.8, 1.0)] + [E.lerp(Wr, t) for t in (0.25, 0.5, 0.75)])
                if not why and clr < WP.get('clearance_m', P.get('arm_clearance_m', 0.03)):
                    why = 'torso'
                if why:
                    REJ[why] = REJ.get(why, 0) + 1
                    if s_ == 'r' and dc is not None and dc['thumb_to_blade'] >= 0.2 and (E - S).dot(outward) > 0.12 and E.z > S.z - 0.06:
                        NEAR.setdefault('r_elbow_up_out:' + why, []).append((round(E.z - S.z, 3), roll, phi, {k: round(v, 1) for k, v in dc.items()}, [round(c, 2) for c in E - S]))
                    if dc is not None and dc['thumb_to_blade'] >= 0.2:
                        viol = max(0, -80 - dc['supination'], dc['supination'] - WP.get('sup_max', 95)) + max(0, -55 - dc['extension'], dc['extension'] - 65)                             + max(0, WP.get('dev_min', -32) - dc['deviation_radial'], dc['deviation_radial'] - 20)
                        if why in ('torso', 'elbow_high', 'palm_not_up'):
                            NEAR.setdefault(why, []).append((round(clr, 3), roll, phi, {k: round(v, 1) for k, v in dc.items()}, [round(c, 2) for c in E - S], [round(c, 2) for c in Wr - S]))
                        if near is None or viol < near[0]:
                            near = (viol, roll, phi, why, {k: round(v, 2) for k, v in dc.items()}, [round(c, 2) for c in E - S])
                    continue
                n_valid += 1
                cost = ((dc['supination'] - WP['sup']) / 15) ** 2 + ((dc['extension'] - WP['ext']) / 15) ** 2 + ((dc['deviation_radial'] - WP['dev']) / 10) ** 2
                if s_ == 'l':
                    tuck = S - body_up * 0.26 + outward * 0.06
                    cost += WP.get('tuck_w', 0.5) * ((E - tuck).length / 0.10) ** 2 + ((max(0, 0.75 - dc['palm_up'])) / 0.2) ** 2
                else:
                    cost += WP.get('elbow_w', 1.0) * (((max(0, WP.get('elbow_rise', 0.0) - (E.z - S.z))) / 0.05) ** 2
                                                       + ((max(0, WP.get('elbow_out', 0.15) - (E - S).dot(outward))) / 0.05) ** 2)
                if best is None or cost < best[0]:
                    best = (cost, roll, phi, Mh, E, dc)
        print('REJECT', s_, json.dumps(REJ), 'nearest', near, flush=True)
        for k_, v_ in NEAR.items():
            print('NEAR', s_, k_, sorted(v_, key=lambda t: -t[0])[:3], flush=True)
        if P.get('scan_only') and s_ == P.get('arm_order', 'lr')[0]:
            print('SCAN', json.dumps({'best': None if not best else [round(best[0], 2), best[1], best[2], {k: round(v, 1) for k, v in best[5].items()}, [round(c, 2) for c in best[4] - S]],
                                      'n_valid': n_valid, 'torso_near': sorted(NEAR.get('torso', []), key=lambda t: -t[0])[:2]}), flush=True)
            import os; os._exit(0)
        assert best, 'no anatomical arm pose for ' + s_
        cost, roll, phi, Mh, E, dc = best
        targets[s_] = Mh
        place_arm(s_, Mh, E, P.get('twist_share', 0.5))
        hh = heads([up, lo, en])
        dc_rig = wrist_decomp(s_, hh[up], hh[lo], hh[en], (W @ pb[en].matrix).to_3x3())
        WRIST[s_] = {'grip_roll': roll, 'swivel_deg': phi, 'valid_poses': n_valid, 'cost': cost,
                     'search': dc, 'rig': dc_rig, 'elbow_minus_shoulder': list(E - S)}
        print('ARM', s_, json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in WRIST[s_].items() if k not in ('search', 'rig')}),
              'rig', {k: round(v, 2) for k, v in dc_rig.items()}, flush=True)
else:
    for s_ in 'lr':
        rolls = range(-180, 180, 10) if P.get('auto_roll_' + s_) else [P.get('grip_roll_' + s_, 0.0)]
        best = None
        for roll in rolls:
            Mh, thumb, palm_up, ok = make_grip(s_, roll)
            if (s_ == 'r' and palm_up > P.get('right_palm_up_max', -0.15)) or (s_ == 'l' and palm_up < 0.15):
                continue
            two_bone('upperarm_' + s_, 'lowerarm_' + s_, 'hand_' + s_, Mh.translation, Vector(P['pole_' + s_]),
                     end_rot=Mh.to_3x3(), twist_share=P.get('twist_share', 0.5))
            tw = wrist_twist(s_)
            if best is None or tw < best[0]:
                best = (tw, roll, Mh, thumb, palm_up)
        assert best, 'no grip roll meets the intent for ' + s_
        tw, roll, Mh, thumb, palm_up = best
        targets[s_] = Mh
        two_bone('upperarm_' + s_, 'lowerarm_' + s_, 'hand_' + s_, Mh.translation, Vector(P['pole_' + s_]),
                 end_rot=Mh.to_3x3(), twist_share=P.get('twist_share', 0.5))
        print('GRIP', s_, 'roll %d twist %.0f thumb_to_blade %.2f palm_up %.2f' % (roll, tw, thumb, palm_up), flush=True)
empties = {}
for s_ in 'lr':
    e = bpy.data.objects.new('grip_' + s_, None); scene.collection.objects.link(e); e.matrix_world = targets[s_]; empties[s_] = e

# --- shield on the back (R13 spine_02 mount used by every dig scene), not on the forearm.
shield = bpy.data.objects['Byzantine_Left_Forearm_Shield']
mount = Matrix(json.loads((A / 'dig_complete_r13' / 'out' / 'cycle_checks.json').read_text())['equipment']['shield_mount'])
mw = shield.matrix_world.copy()
shield.parent = None
shield.matrix_world = W @ pb['spine_02'].matrix @ mount
bpy.context.view_layer.update()
_hh = heads(['upperarm_r', 'lowerarm_r', 'hand_r'])
print('SHIELD_CLEAR r %.3f' % shield_clear([_hh['upperarm_r'].lerp(_hh['lowerarm_r'], t) for t in (0.5, 0.75, 1.0)] + [_hh['lowerarm_r'].lerp(_hh['hand_r'], t) for t in (0.25, 0.5)]), flush=True)

# --- measurements.
def ang(a, b):
    return math.degrees(a.angle(b))


report = {'tag': tag, 'params': P, 'wrist': WRIST}
for s_ in 'lr':
    print('REST_PALM', s_, [round(c, 2) for c in ((W @ rig.data.bones['hand_' + s_].matrix_local).to_3x3().normalized() @ HAX[s_][2])], flush=True)
REST = {n: rig.data.bones[n].matrix_local.to_3x3() for n in ('lowerarm_l', 'hand_l', 'lowerarm_r', 'hand_r')}
for s_ in 'lr':
    h = heads(['upperarm_' + s_, 'lowerarm_' + s_, 'hand_' + s_])
    S, E, Wr = h['upperarm_' + s_], h['lowerarm_' + s_], h['hand_' + s_]
    lo = (W @ pb['lowerarm_' + s_].matrix).to_3x3(); ha = (W @ pb['hand_' + s_].matrix).to_3x3()
    rel_now = lo.inverted() @ ha
    rel_rest = REST['lowerarm_' + s_].inverted() @ REST['hand_' + s_]
    dq = (rel_rest.inverted() @ rel_now).to_quaternion()
    fa_local = (lo.inverted() @ (Wr - E)).normalized()       # forearm axis in the forearm bone frame
    vec = Vector((dq.x, dq.y, dq.z))
    twist = Quaternion((dq.w, *(fa_local * vec.dot(fa_local)))).normalized()
    swing = dq @ twist.inverted()
    tw_deg = math.degrees(twist.angle); tw_deg = tw_deg if tw_deg <= 180 else 360 - tw_deg
    sw_deg = math.degrees(swing.angle); sw_deg = sw_deg if sw_deg <= 180 else 360 - sw_deg
    report[s_] = {'elbow_inner_angle_deg': math.degrees((S - E).angle(Wr - E)),
                  'wrist_bend_vs_rest_deg': sw_deg, 'hand_twist_vs_forearm_deg': tw_deg,
                  'hand_reach_error_m': (Wr - targets[s_].translation).length,
                  'elbow_above_shoulder_m': (E - S).z, 'elbow': list(E), 'shoulder': list(S)}


def mesh_tree(names, filt=None):
    dg = bpy.context.evaluated_depsgraph_get()
    V, F = [], []
    for n in names:
        o = bpy.data.objects[n]
        eo = o.evaluated_get(dg)
        me = eo.to_mesh()
        base = len(V)
        V += [eo.matrix_world @ v.co for v in me.vertices]
        grp = None
        if filt:
            idx = {g.name: g.index for g in o.vertex_groups}
            ids = filt(o, me, idx)
        for p in me.polygons:
            if filt and not all(i in ids for i in p.vertices):
                continue
            F.append([base + i for i in p.vertices])
        eo.to_mesh_clear()
    return BVHTree.FromPolygons(V, F, all_triangles=False) if F else None


def arm_only(side_):
    def f(o, me, idx):
        keep = set()
        names = {'upperarm_' + side_, 'lowerarm_' + side_, 'hand_' + side_}
        gi = {idx[n] for n in names if n in idx}
        for v in me.vertices:
            w = sum(g.weight for g in v.groups if g.group in gi)
            if w > .8:
                keep.add(v.index)
        return keep
    return f


torso = mesh_tree(['Byzantine_Quilted_Cuirass'])
for s_ in 'lr':
    arm = mesh_tree(['Male_Peasant_Arms', 'Byzantine_Padded_Sleeve_' + s_.upper()], arm_only(s_))
    report[s_]['arm_vs_cuirass_crossings'] = len(arm.overlap(torso)) if arm and torso else None
# torso posture
up_t = ((W @ pb['neck_01'].matrix).translation - (W @ pb['pelvis'].matrix).translation).normalized()
report['lean_forward_deg'] = math.degrees(math.atan2(-up_t.y, up_t.z))
report['side_bend_deg'] = math.degrees(math.atan2(up_t.x, up_t.z))
for s_ in 'lr':
    hh = heads(['thigh_' + s_, 'calf_' + s_, 'foot_' + s_])
    report['knee_bend_' + s_] = ang(hh['calf_' + s_] - hh['thigh_' + s_], hh['foot_' + s_] - hh['calf_' + s_])
(out / f'{tag}_report.json').write_text(json.dumps(report, indent=1))
print('IK_KEY', json.dumps({k: v for k, v in report.items() if k != 'params'}), flush=True)

# --- renders.
cam = scene.camera
if cam is None:
    cd = bpy.data.cameras.new('ReviewCam'); cam = bpy.data.objects.new('ReviewCam', cd); scene.collection.objects.link(cam); scene.camera = cam
cam.data.type = 'ORTHO'
scene.render.engine = 'CYCLES'
scene.render.resolution_x = scene.render.resolution_y = 560
scene.render.film_transparent = False
scene.cycles.samples = 20
scene.render.threads_mode = 'FIXED'; scene.render.threads = 2
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == 'OPTIX'
scene.cycles.device = 'GPU'
focus = W @ Vector(P.get('focus', (0, -0.15, 0.65)))
for name, off in [('front', (0, -4, .8)), ('right', (-4, 0, .5)), ('left', (4, 0, .5)), ('front34', (-2.8, -4, 1.5)), ('game', (-2.4, -2.4, 3.0))]:
    o = Vector(off)
    cam.location = focus + o
    cam.rotation_euler = (-o).to_track_quat('-Z', 'Y').to_euler()
    cam.data.ortho_scale = 2.0
    scene.render.filepath = str(out / f'{tag}_{name}.png')
    bpy.ops.render.render(write_still=True)
for s_ in 'lr':
    fc = targets[s_].translation
    for name, off in [('front', (0, -2, .3)), ('side', (-2 if s_ == 'r' else 2, 0, .3)), ('top', (0, -.6, 2))]:
        o = Vector(off); cam.location = fc + o
        cam.rotation_euler = (-o).to_track_quat('-Z', 'Y').to_euler(); cam.data.ortho_scale = .45
        scene.render.filepath = str(out / f'{tag}_hand_{s_}_{name}.png'); bpy.ops.render.render(write_still=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(out / f'{tag}.blend'), compress=True)
print('IK_KEY_DONE', flush=True)
