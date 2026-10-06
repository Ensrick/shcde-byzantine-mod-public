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

# --- shovel: blade tip at the dig spot, shaft toward the right grip point.
tip = Vector(P['blade_tip'])
rgrip = Vector(P['right_grip'])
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
soil.matrix_world = W @ T @ Matrix.Translation((0, -.032, 1.17)) @ Matrix.Diagonal((1, .6, .75, 1))

# --- analytic two-bone IK on joint positions (this rig's bone tails do not point at child joints).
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
        part = Quaternion(fa, tw.angle * twist_share * (1 if Vector((tw.x, tw.y, tw.z)).dot(fa) >= 0 else -1))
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

# --- measurements.
def ang(a, b):
    return math.degrees(a.angle(b))


report = {'tag': tag, 'params': P}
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
