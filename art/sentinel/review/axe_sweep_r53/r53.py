"""Sentinel R53 horizontal axe swing: the Vanguard's accepted R69 horizontal cut on the Sentinel.

Author, 2026-10-05: "now a horizontal swing, we have done this too for the vanguard".
Motion source: Vanguard_Longer_Accelerating_Cut_R69 (passing step, accelerating
horizontal cut, 2.2 s), read by extract.py into source_motion.json from the evaluated
pose (R69's arm is constraint-driven). The 65 deforming bones share the Sentinel's
rest exactly, so the local poses are applied 1:1. Pipeline cloned from R51 (the
approved chop); the axe is the author's smaller size (belt_axe_r52/axe_scale.py).

Sentinel-specific fitting, nothing else:
  * fingers: the scene's stored original fists (a.MOUNT['basis']), never R53's;
  * axe: the existing right grip socket (identical to R53's sword line in the hand),
    rolled about the haft so the bit leads the measured downstroke;
  * round shield: on the left forearm, facing where R53's kite shield faces,
    seated off the measured padded sleeve.

Infrastructure (current dressed appearance, renderer, contact checks, native
builder) is Codex's R48/R50 chain, imported unchanged from axe_swing_r50/r50.py.

Commands (headless, no scene argument; setup opens the frozen R48 checkpoint):
  blender -b -t 2 --python-exit-code 1 --python r53.py -- fit
  blender -b -t 2 --python-exit-code 1 --python r53.py -- build
  blender -b -t 2 --python-exit-code 1 --python r53.py -- fresh
  blender -b -t 2 --python-exit-code 1 --python r53.py -- audit
  blender -b -t 2 --python-exit-code 1 --python r53.py -- clips
"""
import importlib.util, json, math, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector, Quaternion
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location('r53_r50', HERE.parent / 'axe_swing_r50/r50.py')
r = importlib.util.module_from_spec(sp)
sp.loader.exec_module(r)
a, n, root, pose = r.a, r.n, r.root, r.pose

MEDIA = Path('D:/CodexArtReviews/sentinel_axe_sweep_r53')
OUT = MEDIA / 'out'
OUT.mkdir(parents=True, exist_ok=True)
CANDIDATE = MEDIA / 'Sentinel_Axe_Sweep_R53.blend'
ACTION = 'Sentinel_Axe_Sweep_R53'
R53 = json.loads((HERE / 'source_motion.json').read_text())
_sp = importlib.util.spec_from_file_location('r53_axe_scale', HERE.parent / 'belt_axe_r52/axe_scale.py')
axe_scale = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(axe_scale)
DURATION = (R53['frame_range'][1] - R53['frame_range'][0]) / R53['fps']  # 2.2 s, as in R69
SHIELD_GAP = 0.010   # metres between padded sleeve and the shield's back surface
SHIELD_ALONG = 0.17  # metres from elbow along the forearm to the shield centre
FLOOR_MARGIN = 0.001  # lowest boot sole over the whole cut, metres above the floor
KEY_SAMPLES = (0, 12, 20, 26, 30, 34, 38, 44, 52, 64)
VIEWS = (('front', 0), ('right', 90), ('left', -90), ('rear', 180), ('quarter', 45))

# Point the R50 chain at this round. The R50 module keeps its own globals.
n.HERE = HERE
a.CANDIDATE = CANDIDATE
a.MEDIA = MEDIA
a.OUT = OUT
a.ACTIONS = {'swing': ACTION}
a.DURATIONS = {'swing': DURATION}
a.CLIPS = {'swing': 'Vanguard R69 horizontal passing cut (UAL2 Melee_Hook coordination, retimed accelerating cut)'}
r.CANDIDATE = CANDIDATE
r.OUT = OUT


def write(name, data):
    (HERE / name).write_text(json.dumps(a.c.shot.plain(data), indent=2) + '\n', encoding='utf-8', newline='\n')


def read(name):
    return json.loads((HERE / name).read_text())


a.write = write


def m4(rows):
    return Matrix([list(x) for x in rows])


def setup(candidate=False):
    sen = r.setup(candidate)
    axe_scale.apply(sen.axe)
    if (HERE / 'fitted.json').is_file():
        d = read('fitted.json')
        sen.axe_mount = m4(d['axe_mount'])
        sen.held_mount = m4(d['held_mount'])
    return sen


def fists(sen):
    """Original finger bases: the scene's stored mount record, else R39 frame 1."""
    stored = a.MOUNT.get('basis', {})
    out, source = {}, {}
    rig = sen.rig
    rig.animation_data.action = bpy.data.actions['Sentinel_Alert_Idle_R39']
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    for name in sen.digits:
        if name in stored:
            out[name], source[name] = m4(stored[name]), 'a.MOUNT.basis'
        else:
            out[name], source[name] = rig.pose.bones[name].matrix_basis.copy(), 'R39 frame 1'
    rig.animation_data.action = None
    return out, source


def transfer(sen, digits):
    rows = []
    for frame in R53['frames']:
        b = {name: m4(mat) for name, mat in frame.items() if name in sen.rig.pose.bones}
        b.update({name: mat.copy() for name, mat in digits.items()})
        rows.append({k: Matrix.LocRotScale(v.translation, v.to_quaternion().normalized(), Vector((1, 1, 1))) for k, v in b.items()})
    return rows


def floor(sen, rows):
    """One constant pelvis lift so the lowest boot sole over the whole cut sits
    FLOOR_MARGIN above the floor. R53's body motion is otherwise unchanged."""
    boot = a.boots(sen)
    lowest = []
    for b in rows:
        p = pose(sen, b)
        sen.apply(p)
        bpy.context.view_layer.update()
        lowest.append(min(a.sole(sen, boot).values()))
    lift = FLOOR_MARGIN - min(lowest)
    out = []
    for b in rows:
        p = pose(sen, b)
        p.apply('pelvis', Matrix.Translation(Vector((0, 0, lift))))
        out.append({k: Matrix.LocRotScale(v.translation, v.to_quaternion().normalized(), Vector((1, 1, 1))) for k, v in p.basis().items()})
    return out, {'lift_m': lift, 'lowest_before_m': lowest}


def mesh_points(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ob.matrix_world
    pts = np.array([tuple(mw @ v.co) for v in me.vertices])
    ev.to_mesh_clear()
    return pts


def bit_point(sen):
    """Centroid of the axe bit (vertices well off the haft) in axe-local space."""
    me = sen.axe.data
    pts = np.array([tuple(v.co) for v in me.vertices])
    bit = pts[pts[:, 0] > 0.6 * pts[:, 0].max()]
    return Vector(bit.mean(0)), int(len(bit))


def choose_roll(sen, rows):
    """Roll the axe about its haft so the bit leads the measured downstroke."""
    head, count = bit_point(sen)
    poses = [pose(sen, b) for b in rows]
    hand = [p.m['hand_r'] for p in poses]
    dt = DURATION / 64

    def track(theta):
        mount = sen.sock_r @ Matrix.Rotation(theta, 4, 'Z')
        pos = [h @ mount @ head for h in hand]
        bit = [(h @ mount).to_3x3() @ Vector((1, 0, 0)) for h in hand]
        return pos, bit

    pos, _ = track(0.0)
    speed = [((pos[min(j + 1, 64)] - pos[max(j - 1, 0)]).length / (dt * (min(j + 1, 64) - max(j - 1, 0)))) for j in range(65)]
    peak = max(speed)
    # The downstroke only: the contiguous run around peak speed. The backswing
    # also moves fast, but there the bit should trail, not lead.
    top = speed.index(peak)
    lo = top
    while lo > 0 and speed[lo - 1] >= 0.5 * peak:
        lo -= 1
    hi = top
    while hi < 64 and speed[hi + 1] >= 0.5 * peak:
        hi += 1
    active = list(range(lo, hi + 1))
    best = None
    for deg in range(-180, 180):
        th = math.radians(deg)
        pos, bit = track(th)
        score = 0.0
        for j in active:
            v = pos[min(j + 1, 64)] - pos[max(j - 1, 0)]
            if v.length > 1e-6:
                score += v.length * bit[j].normalized().dot(v.normalized())
        if best is None or score > best[0]:
            best = (score, deg)
    th = math.radians(best[1])
    pos, bit = track(th)
    align, in_plane, along = {}, {}, {}
    for j in active:
        v = pos[min(j + 1, 64)] - pos[max(j - 1, 0)]
        haft = (hand[j] @ sen.sock_r).to_3x3() @ Vector((0, 0, 1))
        flat = v - haft * v.dot(haft)
        align[j] = math.degrees(bit[j].angle(v)) if v.length > 1e-6 else None
        # Roll can only steer the bit within the plane across the haft.
        in_plane[j] = math.degrees(bit[j].angle(flat)) if flat.length > 1e-6 else None
        along[j] = math.degrees(math.asin(min(1, abs(v.normalized().dot(haft))))) if v.length > 1e-6 else None
    return th, {'roll_deg': best[1], 'bit_vertices': count, 'bit_point_axe_local': head,
                'active_samples': active, 'peak_bit_speed_m_s': peak,
                'speed_m_s': speed, 'bit_vs_velocity_deg': align,
                'bit_vs_velocity_across_haft_deg': in_plane,
                'velocity_along_haft_deg': along}


def shield_frame(sen):
    """Mount-local centre, front normal, up axis and scale of the round shield."""
    sm = sen.shield_mount
    inv = sm.matrix_world.inverted()
    pts = np.vstack([np.array([tuple(inv @ (o.matrix_world @ v.co)) for v in o.data.vertices]) for o in sen.review_shield])
    c = pts.mean(0)
    w, v = np.linalg.eigh(np.cov((pts - c).T))
    normal = Vector(v[:, 0])
    d = (pts - c) @ v[:, 0]
    rad = np.linalg.norm((pts - c) - np.outer(d, v[:, 0]), axis=1)
    # The rim sits behind the dished centre: the front (boss side) is opposite the rim.
    rim = d[rad > np.percentile(rad, 90)].mean()
    front = -normal if rim > 0 else normal
    up = Vector((0, 0, 1)) - front * front.z
    scale = sm.matrix_world.to_scale()
    return Vector(c), front.normalized(), up.normalized(), scale, pts


def seat_shield(sen, rows):
    """Seat the round shield on the forearm where R53's kite faces; clear the arm.

    Every left-arm vertex (padded sleeve and skin, including the fist) that lies
    inside the shield's footprint must stay behind the board's back surface.
    The offset is the largest such reach over every fourth key plus SHIELD_GAP.
    """
    kite = R53['kite_shield_in_lowerarm_l']
    n_b = Vector(kite['normal_out']).normalized()
    u_b = Vector(kite['long_axis'])
    u_b = (u_b - n_b * u_b.dot(n_b)).normalized()
    c_l, front_l, up_l, scale, pts = shield_frame(sen)
    side_l = up_l.cross(front_l)
    side_b = u_b.cross(n_b)
    rot = Matrix((side_b, u_b, n_b)).transposed() @ Matrix((side_l, up_l, front_l))
    s = Matrix.Diagonal((scale.x, scale.y, scale.z, 1))
    rel = (pts - np.array(c_l)) * scale.x
    back = float((rel @ np.array(front_l)).min())   # negative: depth behind the centre plane
    radius = float(np.linalg.norm(rel - np.outer(rel @ np.array(front_l), np.array(front_l)), axis=1).max())
    arm = [bpy.data.objects[x] for x in ('Byzantine_Padded_Sleeve_L', 'Male_Peasant_Arms')]
    centre0 = np.array((0.0, SHIELD_ALONG, 0.0))
    nb = np.array(n_b)
    reach, where = -1.0, None
    for j in range(0, 65, 4):
        p = pose(sen, rows[j])
        sen.apply(p)
        bpy.context.view_layer.update()
        inv = (sen.rig.matrix_world @ p.m['lowerarm_l']).inverted()
        for ob in arm:
            q = np.array([tuple(inv @ Vector(x)) for x in mesh_points(ob)]) - centre0
            lateral = np.linalg.norm(q - np.outer(q @ nb, nb), axis=1)
            inside = lateral < radius
            if inside.any():
                k = float((q[inside] @ nb).max())
                if k > reach:
                    reach, where = k, {'key': j, 'object': ob.name}
    offset = reach + SHIELD_GAP - back
    centre = Vector((0, SHIELD_ALONG, 0)) + n_b * offset
    held = Matrix.Translation(centre) @ rot.to_4x4() @ s @ Matrix.Translation(-c_l)
    return held, {'offset_from_forearm_axis_m': offset, 'back_depth_m': back, 'radius_m': radius,
                  'gap_m': SHIELD_GAP, 'along_forearm_m': SHIELD_ALONG,
                  'largest_arm_reach_m': reach, 'reach_at': where,
                  'kite_reference': kite, 'shield_scale': scale}


def fit():
    import inspect
    sen = r.setup()
    axe_scale.apply(sen.axe)
    print('R53 RENDER', inspect.getsourcefile(root.render), inspect.getsource(root.render)[:1500], flush=True)
    print('R53 MOUNT keys', sorted(a.MOUNT), 'digits stored', sorted(k for k in a.MOUNT.get('basis', {}) if k in sen.digits)[:40], flush=True)
    print('R53 world', max(abs(x - y) for rr, qq in zip(sen.rig.matrix_world, sen.tt.matrix_world @ sen.H) for x, y in zip(rr, qq)), flush=True)
    sen.rig.animation_data.action = None
    digits, digit_source = fists(sen)
    rows = transfer(sen, digits)
    rows, lift = floor(sen, rows)
    theta, roll = choose_roll(sen, rows)
    sen.axe_mount = sen.sock_r @ Matrix.Rotation(theta, 4, 'Z')
    sen.held_mount, seat = seat_shield(sen, rows)
    # Floor: report the boots, do not alter R53's body unless it is clearly off.
    boot = a.boots(sen)
    soles = []
    for j in range(65):
        p = pose(sen, rows[j])
        sen.apply(p)
        bpy.context.view_layer.update()
        soles.append(a.sole(sen, boot))
    write('fitted.json', {'basis': {'swing': rows}, 'mount': a.MOUNT['bow_mount'], 'rest_nock': a.MOUNT['rest_nock'],
                          'axe_mount': sen.axe_mount, 'held_mount': sen.held_mount,
                          'source_sha256': a.c.shot.sha(r.SOURCE), 'r53_scene_sha256': R53['source_scene_sha256'],
                          'r53_action': R53['action'], 'duration_s': DURATION, 'keys': 65})
    write('fit_report.json', {'floor_lift': lift, 'digit_source': digit_source, 'axe_roll': roll, 'shield_seat': seat,
                              'sole_heights_by_key': soles,
                              'min_sole_m': min(min(s.values()) for s in soles),
                              'max_lowest_sole_m': max(min(s.values()) for s in soles)})
    print('R53 FIT roll', roll['roll_deg'], 'shield offset', seat['offset_from_forearm_axis_m'],
          'soles', min(min(s.values()) for s in soles), max(min(s.values()) for s in soles), flush=True)


def check(keys=range(65), renders=KEY_SAMPLES, label='key'):
    sen = setup()
    sen.rig.animation_data.action = None
    rows = read('fitted.json')['basis']['swing']
    rows = [{k: m4(v) for k, v in b.items()} for b in rows]
    boot = a.boots(sen)
    sel = a.v.c.regions(sen)
    allowed = a.v.seam_permissions(sen)
    root.OUT = OUT
    out = []
    for j in keys:
        p = pose(sen, rows[j])
        c = r.contacts(sen, p, j, sel, allowed, boot)
        c['key'] = j
        out.append(c)
        print('R53 CHECK', j, {k: c[k] for k in ('body_hits', 'axe', 'shield', 'quiver')}, flush=True)
        if j in renders:
            f = r.frame(sen, p, 'swing', j)
            f['phase'] = j
            for view, angle in VIEWS:
                root.render(sen, f, f'{label}_{view}', angle)
    write(f'{label}_contacts.json', {'rows': out, 'coverage': f'{len(out)} fitted keys of 65; recipe poses before native build'})


def swivel_pose(p, deg):
    """Swing the right elbow about the shoulder-to-wrist line. Shoulder, wrist and the
    hand's world orientation (so the axe) stay exactly; bend angle and lengths too."""
    q = p.clone()
    hand = q.m['hand_r'].copy()
    sh, wr = q.head('upperarm_r'), q.head('hand_r')
    q.rotate('upperarm_r', Quaternion((wr - sh).normalized(), math.radians(deg)), pivot=sh)
    q.set('hand_r', hand)
    return q


def arm_pose(sen, p, abduct, swivel_deg):
    """Abduct the right arm about the chest's forward axis through the shoulder, then
    swivel the elbow about shoulder-to-wrist. The hand keeps its world orientation,
    so the axe stays parallel to the approved path, displaced with the hand."""
    q = p.clone()
    hand = q.m['hand_r'].copy()
    sh = q.head('upperarm_r')
    if abduct:
        q.rotate('upperarm_r', Quaternion(sen.chest_front(q), math.radians(abduct)), pivot=sh)
    if swivel_deg:
        wr = q.head('hand_r')
        q.rotate('upperarm_r', Quaternion((wr - sh).normalized(), math.radians(swivel_deg)), pivot=sh)
    target = hand.copy()
    target.translation = q.head('hand_r')
    q.set('hand_r', target)
    return q


def right_hits(sen, q, sel, allowed):
    sen.apply(q)
    bpy.context.view_layer.update()
    hits, regions = a.a.totals(sen, sel, allowed)
    return hits, regions


SWIVEL_GRID = (-45, -35, -25, -15, -8, 0, 8, 15, 25, 35, 45)


def swivel():
    """Search the elbow swivel per key that clears the arm-body checker."""
    import time
    sen = setup()
    sen.rig.animation_data.action = None
    rows = [{k: m4(v) for k, v in b.items()} for b in read('fitted.json')['basis']['swing']]
    sel = a.v.c.regions(sen)
    allowed = a.v.seam_permissions(sen)
    keys = list(range(0, 65, 2))
    table = {}
    t0 = time.time()
    for j in keys:
        p = pose(sen, rows[j])
        out = {}
        for deg in SWIVEL_GRID:
            hits, _ = right_hits(sen, swivel_pose(p, deg), sel, allowed)
            out[deg] = hits
        table[j] = out
        print('R53 SWIVEL', j, out, round(time.time() - t0), flush=True)
    write('swivel_grid.json', {'grid_deg': SWIVEL_GRID, 'keys': keys, 'hits': table,
                               'scope': 'Arm/body checker totals (both arms) per swivel angle; hand world matrix held fixed.'})


ABDUCT_GRID = (-20, -14, -8, -4, 0, 4, 8, 14, 20)
SWIVEL_GRID2 = (0, -8, -16, -24, -32)


def grid2():
    """Abduction x swivel per even key; checker totals, hand displacement, wrist bend."""
    sen = setup()
    sen.rig.animation_data.action = None
    rows = [{k: m4(v) for k, v in b.items()} for b in read('fitted.json')['basis']['swing']]
    sel = a.v.c.regions(sen)
    allowed = a.v.seam_permissions(sen)
    table = {}
    for j in range(0, 65, 2):
        p = pose(sen, rows[j])
        base = p.head('hand_r')
        out = []
        for ab in ABDUCT_GRID:
            for sw in SWIVEL_GRID2:
                q = arm_pose(sen, p, ab, sw)
                hits, _ = right_hits(sen, q, sel, allowed)
                out.append({'abduct': ab, 'swivel': sw, 'hits': hits,
                            'hand_move_m': (q.head('hand_r') - base).length,
                            'wrist_r_deg': a.c.br.wrist_bend(q, 'r', sen.grip['r']['straight'])})
        table[j] = out
        best = min(out, key=lambda o: (o['hits'] > 0, o['hits'] if o['hits'] else o['hand_move_m'] + abs(o['swivel']) / 200))
        print('R53 GRID2', j, best, flush=True)
    write('grid2.json', {'abduct_deg': ABDUCT_GRID, 'swivel_deg': SWIVEL_GRID2, 'keys': table,
                         'scope': 'Arm/body checker totals per (abduction, swivel); hand world orientation held.'})


def profile():
    """Smooth looped (abduction, swivel) profile from grid2.json.

    Per even key: the grid choice minimising checker hits + 6 per cm of hand
    movement + 2 per degree of right-wrist bend over 30. Then a circular Gaussian
    (sigma 3 even keys) over the 32-key loop, interpolated to all 65 keys."""
    g = read('grid2.json')['keys']
    even = sorted(int(k) for k in g)
    pick = {}
    for j in even:
        def cost(o):
            return o['hits'] + 600 * o['hand_move_m'] + 2 * max(0.0, o['wrist_r_deg'] - 30)
        best = min(g[str(j)], key=cost)
        pick[j] = (best['abduct'], best['swivel'])
    loop = even[:-1]  # key 64 repeats key 0
    nloop = len(loop)
    smooth = {}
    for i, j in enumerate(loop):
        wsum = ab = sw = 0.0
        for k in range(-9, 10):
            w = math.exp(-0.5 * (k / 3.0) ** 2)
            src = loop[(i + k) % nloop]
            ab += w * pick[src][0]
            sw += w * pick[src][1]
            wsum += w
        smooth[j] = (ab / wsum, sw / wsum)
    smooth[64] = smooth[0]
    full = []
    for j in range(65):
        lo = j - (j % 2)
        hi = min(lo + 2, 64)
        t = (j - lo) / 2
        full.append(tuple((1 - t) * smooth[lo][i] + t * smooth[hi][i] for i in range(2)))
    return pick, full


def correct():
    """Apply the smoothed arm profile; keep the plain transfer as separate evidence."""
    sen = setup()
    sen.rig.animation_data.action = None
    data = read('fitted.json')
    if not (HERE / 'fitted_transfer.json').is_file():
        write('fitted_transfer.json', data)
    src = read('fitted_transfer.json')
    rows = [{k: m4(v) for k, v in b.items()} for b in src['basis']['swing']]
    pick, full = profile()
    out = []
    for j, b in enumerate(rows):
        q = arm_pose(sen, pose(sen, b), *full[j])
        out.append({k: Matrix.LocRotScale(v.translation, v.to_quaternion().normalized(), Vector((1, 1, 1)))
                    for k, v in q.basis().items()})
    data = dict(src)
    data['basis'] = {'swing': out}
    data['arm_profile'] = {'per_key_pick': pick, 'abduct_swivel_deg': full,
                           'rule': 'grid2 cost = hits + 600*hand_move_m + 2*max(0, wrist-30); circular Gaussian sigma 3 even keys'}
    write('fitted.json', data)
    print('R53 PROFILE', [tuple(round(x, 1) for x in f) for f in full[::4]], flush=True)


def build():
    """Save the R48 checkpoint plus one new action; every earlier action is preserved."""
    n.build()
    act = bpy.data.actions[ACTION]
    act['review'] = ('R53 horizontal axe swing: Vanguard R69 cut on the Sentinel, Sentinel fists, smaller axe '
                     'rolled to lead the cut, round shield on the forearm, right arm eased off the cuirass; '
                     'pending author review')
    act['human_reference'] = a.CLIPS['swing']
    act['r53_scene_sha256'] = R53['source_scene_sha256']
    bpy.context.scene.frame_end = 49
    bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE), compress=True, check_existing=False)
    q = read('preservation.json')
    q['candidate_sha256'] = a.c.shot.sha(CANDIDATE)
    write('preservation.json', q)
    print('R53 BUILD', q['candidate_sha256'], flush=True)


def audit():
    """129 samples of the SAVED action (keys and midpoints), dressed contacts."""
    sen = setup(True)
    boot = a.boots(sen)
    sel = a.v.c.regions(sen)
    allowed = a.v.seam_permissions(sen)
    rows = []
    for j in range(129):
        f = n.native(sen, 'swing', j / 128)
        c = r.contacts(sen, f['pose'], j / 2, sel, allowed, boot)
        c['sample'] = j
        rows.append(c)
        if j % 16 == 0:
            print('R53 AUDIT', j, c['body_hits'], c['axe'], c['shield'], flush=True)
    write('audit.json', {'candidate_sha256': a.c.shot.sha(CANDIDATE), 'samples': 129, 'rows': rows,
                         'coverage': 'Saved action at 65 keys and 64 midpoints: dressed arm/body checker with seam '
                                     'permissions, axe vs body/shield/quiver outside the 12 cm grasp exclusion, shield '
                                     'vs body/quiver with no exemption, weighted boot soles, elbow and wrist angles. '
                                     'Not continuous collision, cloth, every leg/skirt contact or game acceptance.'})


CLIP_SAMPLES = 44  # one loop: 44 distinct phases over 2.2 s, 50 ms each


def clips():
    sen = setup(True)
    root.OUT = OUT
    for j in range(CLIP_SAMPLES):
        f = n.native(sen, 'swing', j / CLIP_SAMPLES)
        f['phase'] = j + 1
        for view, angle in VIEWS:
            root.render(sen, f, 'swing_' + view, angle)
        root.render(sen, f, 'swing_game', 45, True)
        print('R53 CLIP', j, flush=True)
    write('review_inputs.json', {'candidate_sha256': a.c.shot.sha(CANDIDATE), 'source_sha256': a.c.shot.sha(r.SOURCE),
                                 'r53_scene_sha256': R53['source_scene_sha256'],
                                 'views': [v for v, _ in VIEWS] + ['game'], 'samples_per_view': CLIP_SAMPLES,
                                 'duration_s': DURATION, 'author_review': 'pending'})


if __name__ == '__main__':
    cmd = sys.argv[sys.argv.index('--') + 1]
    {'fit': fit, 'check': check, 'swivel': swivel, 'grid2': grid2, 'correct': correct, 'check_corr': lambda: check(label='corr'), 'build': build, 'fresh': n.fresh, 'audit': audit, 'clips': clips}[cmd]()
