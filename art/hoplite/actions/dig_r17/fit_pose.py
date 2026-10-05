"""R17 starting-pose fit: both grips locked to the shovel, body/arms/stance retuned.

Author, 2026-10-05 (on R16): "The right arm's elbow needs to point up higher, the left arm's elbow is
pointing in toward the chest too much. The hand's grip is correctly oriented on the shovel for both
hands, but the body, arms, and stance will need tweaking."

Locked: each hand's full matrix RELATIVE TO THE SHOVEL (R16 = R14 grasp, position along the shaft and
roll around it), original fists, frozen R13 profile/limits and R14 contact calibration.
Free: shovel placement (blade kept on the ground), pelvis, spine, clavicles, neck/head, legs/feet.
Arms use the R11 native solver with the hand rotation fixed to shovel @ HREL; its anatomical validity
mask is unchanged (plus the R16 canonical proximal branch and R14 head clearance).
Writes pose.json, expected_fk.json and a byte copy of the R14 surface calibration.
"""
import sys, json, math, inspect, copy, time
from pathlib import Path

H = Path(__file__).resolve().parent
A = H.parent
R13 = A / 'dig_complete_r13'
R14 = A / 'dig_grip_r14'
R16 = A / 'dig_elbow_r16'
sys.path.insert(0, str(A / 'dig_rebuild_r11'))
import solve as s, legs

np = s.np
s.P = json.loads((R13 / 'profile.json').read_text())
s.REF = {n: np.array(m) for n, m in s.P['reference_basis'].items()}
cal = json.loads((R14 / 'surface_calibration.json').read_text())
s.SOCKET = {a: np.array(c['channel_hand_local']) for a, c in cal.items()}
s.LENGTH = 1.3
s.angles = np.arange(-180, 180, .5) * s.rad
s.ca = np.cos(s.angles)
s.sa = np.sin(s.angles)
rad = s.rad

p16 = json.loads((R16 / 'pose.json').read_text())
base = p16['body']
tool16 = np.array(p16['tool'])
m16 = s.fk(base)
HREL = {sd: np.linalg.inv(tool16) @ m16['hand_' + sd] for sd in 'lr'}
FEET16 = {sd: m16['foot_' + sd][:3, 3].copy() for sd in 'lr'}
HEAD16 = m16['Head'].copy()
ROLL16 = float(np.degrees(np.arcsin(np.clip(HEAD16[2, 0], -1, 1))))
BLADE16 = tool16[:3, 3] + 1.3 * tool16[:3, 2]

# Patched arm: hand rotation fixed relative to the tool, one branch, author objective as cost.
code = inspect.getsource(s.arm)
code = code.replace('for sign in (-1,1):', 'for sign in (1,):')
code = code.replace('hr=tool[:3,:3]@np.diag([1,sign,sign])@rz@palm[:3,:3].T', 'hr=(tool[:3,:3]@HREL[s][:3,:3])[None,:,:]')
code = code.replace('valid &= (elbows', "valid &= (np.abs(prox[...,0])<89*rad)&(np.abs(prox[...,2])<89*rad)&(np.linalg.norm(elbows-mats['Head'][:3,3],axis=-1)>.20)\n  valid &= (elbows")
code = code.replace("goal=shoulder+np.array([.06 if s=='l' else -.06,-.17,-.14])", "cc=(mats['upperarm_l'][:3,3]+mats['upperarm_r'][:3,3])/2")
code = code.replace('cost=200*np.sum((elbows-goal)**2,axis=-1)+2*(flex-80*rad)**2+2*tw**2+12*(wx*wx+wz*wz)+2*hum**2+4*(1-facing[:,None])',
                    "cost=(-40*(elbows[...,2]-shoulder[2]) if s=='r' else -40*((elbows-cc)@side))+.5*tw**2+2*(wx*wx/4+wz*wz)+.5*hum**2")
assert code.count('HREL[s]') == 1 and code.count('cc=(mats') == 1 and code.count("if s=='r' else -40") == 1, 'Solver patch failed'
env = s.__dict__.copy()
env['HREL'] = HREL
exec(code, env)
arm = env['arm']


def apply_arm(values, sd, a):
    setup = s.P['arm_setups'][sd]
    nm = setup['controls']
    q = a['q']
    values.update({nm['Proximal']: {'euler': q[:3]}, nm['Hinge']: {'euler': [q[3] - setup['rest_flex_deg'], 0, 0]},
                   nm['Twist']: {'euler': [0, q[4], 0]}, nm['End']: {'euler': [q[5], 0, q[6]]}})


def within(name, e):
    lo, hi = s.P['core'][name]
    return all(lo[i] - 1e-6 <= e[i] <= hi[i] + 1e-6 for i in range(3))


def chest(m):
    up = s.unit(m['neck_01'][:3, 3] - m['pelvis'][:3, 3])
    side = s.unit(m['upperarm_l'][:3, 3] - m['upperarm_r'][:3, 3])
    cc = (m['upperarm_l'][:3, 3] + m['upperarm_r'][:3, 3]) / 2
    return up, side, cc


def metrics(m):
    up, side, cc = chest(m)
    out = {}
    for sd in 'lr':
        e = m['lowerarm_' + sd][:3, 3]
        sh = m['upperarm_' + sd][:3, 3]
        out[sd] = {'elbow_minus_shoulder_z': float(e[2] - sh[2]), 'elbow_lateral': float((e - cc) @ side), 'shoulder_lateral': float((sh - cc) @ side)}
    out['torso_lean_deg'] = float(np.degrees(np.arccos(np.clip(up[2], -1, 1))))
    return out


def shaft_clear(m, tool):
    """Straight shaft must stay outside a torso ellipse and thigh/calf capsules."""
    up, side, cc = chest(m)
    fwd = np.cross(side, up)
    pel = m['pelvis'][:3, 3]
    top = np.linalg.norm(m['neck_01'][:3, 3] - pel)
    worst = 9
    for t in np.linspace(.0, 1.15, 24):
        p = tool[:3, 3] + t * tool[:3, 2]
        h = (p - pel) @ up
        if -.05 < h < top:
            rel = p - (pel + h * up)
            e = (rel @ side / .20) ** 2 + (rel @ fwd / .16) ** 2
            worst = min(worst, e)
            if e < 1:
                return False, 'shaft_in_torso'
        for sd in 'lr':
            for a_, b_ in (('thigh_' + sd, 'calf_' + sd), ('calf_' + sd, 'foot_' + sd)):
                A_, B_ = m[a_][:3, 3], m[b_][:3, 3]
                ab = B_ - A_
                u = np.clip((p - A_) @ ab / (ab @ ab), 0, 1)
                if np.linalg.norm(p - (A_ + u * ab)) < .075:
                    return False, 'shaft_in_leg'
    return True, worst


HEAD_LO, HEAD_HI = s.P['core']['Head']
NECK_LO, NECK_HI = s.P['core']['neck_01']


def _grid(lo, hi, steps):
    axes = [np.arange(lo[i] + .5, hi[i] - .4, steps[i]) for i in range(3)]
    return np.stack(np.meshgrid(*axes, indexing='ij'), -1).reshape(-1, 3)


def _rots(e):
    a, b, c = (e * rad).T
    ca, sa, cb, sb, cc, sc = np.cos(a), np.sin(a), np.cos(b), np.sin(b), np.cos(c), np.sin(c)
    return np.stack([np.stack([cc * cb, cc * sb * sa - sc * ca, cc * sb * ca + sc * sa], -1), np.stack([sc * cb, sc * sb * sa + cc * ca, sc * sb * ca - cc * sa], -1), np.stack([-sb, cb * sa, cb * ca], -1)], -2)


_HE = _grid(HEAD_LO, HEAD_HI, (5, 5, 5))
_NE = _grid(NECK_LO, NECK_HI, (8, 6, 7))
_HR = _rots(_HE)
_NR = _rots(_NE)


def aim_head(v, m, target):
    """Neck + head: keep R16's world face direction (Head +Z) and roll (Head +X), inside sealed bounds/envelope.

    The author did not ask for a head change; aiming at the blade made him stare at his feet."""
    base_n = m['spine_03'] @ s.RI['spine_03'] @ s.R['neck_01']
    neck_rot = base_n[:3, :3][None] @ _NR                      # N,3,3
    neck_pos = base_n[:3, 3]
    hrest = s.RI['neck_01'] @ s.R['Head']
    head_pos = neck_pos[None] + neck_rot @ hrest[:3, 3]        # N,3
    head_parent = neck_rot @ hrest[:3, :3][None]               # N,3,3
    rot = head_parent[:, None] @ _HR[None]                     # N,M,3,3
    face = rot[..., :, 2]
    lateral = rot[..., :, 0]
    want = np.broadcast_to(HEAD16[:3, 2], (len(_NE), 3))
    up_t = s.unit(m['neck_01'][:3, 3] - m['pelvis'][:3, 3])
    hvt = np.degrees(np.arccos(np.clip(rot[..., :, 1] @ up_t, -1, 1)))
    aim = np.degrees(np.arccos(np.clip(np.einsum('nmk,nk->nm', face, want), -1, 1)))
    roll = np.degrees(np.arcsin(np.clip(lateral[..., 2], -1, 1))) - ROLL16
    cost = aim ** 2 + 2 * roll ** 2 + .02 * np.sum(_NE ** 2, -1)[:, None]
    cost[hvt > s.P['policy']['head_vs_torso_deg'] - 1] = np.inf
    i, j = np.unravel_index(int(np.argmin(cost)), cost.shape)
    v['neck_01'] = {'euler': _NE[i].tolist()}
    v['Head'] = {'euler': _HE[j].tolist()}
    return {'aim_error_deg': float(aim[i, j]), 'roll_deg': float(roll[i, j]), 'head_vs_torso_deg': float(hvt[i, j])}


def build(x):
    """x: dict of parameter offsets relative to R16."""
    v = copy.deepcopy(base)
    pe = np.array(base['pelvis']['euler']) + x['pelvis']
    v['pelvis'] = {'euler': pe.tolist(), 'location': (np.array(base['pelvis']['location']) + x['pelvis_loc']).tolist()}
    for n in ('spine_01', 'spine_02', 'spine_03'):
        v[n] = {'euler': (np.array(base[n]['euler']) + x['spine']).tolist()}
    v['clavicle_l'] = {'euler': list(x['clav_l'])}
    v['clavicle_r'] = {'euler': list(x['clav_r'])}
    v['neck_01'] = {'euler': (np.array(base['neck_01']['euler']) + x['neck']).tolist()}
    v['Head'] = {'euler': (np.array(base['Head']['euler']) + x['head']).tolist()}
    # Clamp requests into the sealed core bounds (never widen them).
    for n in ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'clavicle_l', 'clavicle_r', 'neck_01', 'Head'):
        lo, hi = s.P['core'][n]
        v[n]['euler'] = [float(np.clip(v[n]['euler'][i], lo[i] + .01, hi[i] - .01)) for i in range(3)]
        assert within(n, v[n]['euler'])
    v['pelvis']['location'] = [float(np.clip(c, -.249, .249)) for c in v['pelvis']['location']]
    pitch = x['pitch']
    azim = x['azim']
    z = np.array([math.sin(azim * rad) * math.cos(pitch * rad), -math.cos(azim * rad) * math.cos(pitch * rad), -math.sin(pitch * rad)])
    blade = BLADE16 + np.array([x['blade'][0], x['blade'][1], 0])
    tool = s.toolframe(pitch, azim, (blade - 1.3 * z).tolist())
    m = s.fk(v)
    res = {}
    for sd in 'lr':
        a = arm(m, tool, sd, cal[sd]['station_m'])
        if not a:
            return None, 'arm_' + sd
        res[sd] = a
        apply_arm(v, sd, a)
    feet = {sd: (FEET16[sd] + np.array([x['feet'][sd][0], x['feet'][sd][1], 0])).tolist() for sd in 'lr'}
    try:
        legs.plant(v, targets=feet, locked=True)
    except ValueError:
        return None, 'legs'
    head = aim_head(v, s.fk(v), blade)
    m = s.fk(v)
    for sd in 'lr':
        err = np.max(np.abs(m['hand_' + sd] - tool @ HREL[sd]))
        if err > 1e-5:
            return None, 'hand_lock_' + sd
        if np.linalg.norm(m['lowerarm_' + sd][:3, 3] - m['Head'][:3, 3]) <= .20:
            return None, 'head_clearance_' + sd
    ok, clear = shaft_clear(m, tool)
    if not ok:
        return None, clear
    return {'values': v, 'tool': tool, 'arms': res, 'm': m, 'feet': feet, 'head': head}, None


def score(r, x):
    met = metrics(r['m'])
    up_r = met['r']['elbow_minus_shoulder_z']
    out_l = met['l']['elbow_lateral'] - met['l']['shoulder_lateral']
    gain = 1.0 * min(up_r + .127, .14) + 1.0 * min(out_l + .056, .10)
    reg = (np.sum((x['pelvis'] / 12) ** 2) + np.sum((x['pelvis_loc'] / .08) ** 2) + np.sum((x['spine'] / 4) ** 2) + np.sum((x['neck'] / 10) ** 2)
           + ((x['pitch'] - P0) / 5) ** 2 + ((x['azim'] - Z0) / 15) ** 2 + np.sum((np.array(x['blade']) / .12) ** 2)
           + sum(np.sum((np.array(x['feet'][sd]) / .12) ** 2) for sd in 'lr'))
    lean_pen = max(0, met['torso_lean_deg'] - 48) ** 2 * .004
    return gain - .006 * reg - lean_pen, met


zc = tool16[:3, 2]
P0 = math.degrees(math.asin(-zc[2]))
Z0 = math.degrees(math.atan2(zc[0], -zc[1]))
X16 = {'pelvis': np.zeros(3), 'pelvis_loc': np.zeros(3), 'spine': np.zeros(3), 'clav_l': np.array(base['clavicle_l']['euler'], float), 'clav_r': np.array(base['clavicle_r']['euler'], float),
       'neck': np.zeros(3), 'head': np.zeros(3), 'pitch': P0, 'azim': Z0, 'blade': [0., 0.], 'feet': {'l': [0., 0.], 'r': [0., 0.]}}


def perturb(x, rng, k):
    y = copy.deepcopy(x)
    y['pelvis'] = y['pelvis'] + rng.normal(0, 4 * k, 3)
    y['pelvis_loc'] = y['pelvis_loc'] + rng.normal(0, .025 * k, 3)
    y['spine'] = y['spine'] + rng.normal(0, 2.5 * k, 3)
    y['clav_l'] = np.clip(y['clav_l'] + rng.normal(0, 4 * k, 3), -15, 15)
    y['clav_r'] = np.clip(y['clav_r'] + rng.normal(0, 4 * k, 3), -15, 15)
    y['neck'] = y['neck'] + rng.normal(0, 3 * k, 3)
    y['pitch'] = float(np.clip(y['pitch'] + rng.normal(0, 2 * k), P0 - 6, P0 + 6))
    y['azim'] = float(y['azim'] + rng.normal(0, 6 * k))
    y['blade'] = (np.array(y['blade']) + rng.normal(0, .04 * k, 2)).tolist()
    y['feet'] = {sd: (np.array(y['feet'][sd]) + rng.normal(0, .04 * k, 2)).tolist() for sd in 'lr'}
    return y


if __name__ == '__main__':
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1717
    iters = int(sys.argv[2]) if len(sys.argv) > 2 else 6000
    start = sys.argv[3] if len(sys.argv) > 3 else None
    rng = np.random.default_rng(seed)
    r0, why = build(X16)
    print('R16_REBUILD', why, None if not r0 else json.dumps(metrics(r0['m'])), flush=True)
    best = None
    if r0:
        sc, met = score(r0, X16)
        best = (sc, X16, r0, met)
    X0 = X16
    if start:
        off = json.loads((H / start).read_text())['search']['offsets']
        X0 = {k_: (np.array(v_, float) if k_ in ('pelvis', 'pelvis_loc', 'spine', 'clav_l', 'clav_r', 'neck', 'head') else v_) for k_, v_ in off.items()}
        rs, why = build(X0)
        assert rs, ('Start pose no longer valid', why)
        sc, met = score(rs, X0)
        best = (sc, X0, rs, met)
        print('START', start, round(sc, 4), json.dumps(met), json.dumps(rs['head']), flush=True)
    fails = {}
    t0 = time.time()
    # Phase 1: broad exploration from R16; Phase 2: local refinement around the best.
    for i in range(iters):
        if start:
            k = .9 if i < iters * .5 else .4
            src = best[1]
        else:
            k = 2.2 if i < iters * .55 else (1.0 if i < iters * .85 else .45)
            src = X16 if (best is None or (i < iters * .55 and rng.random() < .6)) else best[1]
        x = perturb(src, rng, k)
        r, why = build(x)
        if not r:
            fails[why] = fails.get(why, 0) + 1
            continue
        sc, met = score(r, x)
        if best is None or sc > best[0]:
            best = (sc, x, r, met)
            print('BEST', i, round(sc, 4), json.dumps({sd: {k_: round(v_, 3) for k_, v_ in met[sd].items()} for sd in 'lr'}), 'lean', round(met['torso_lean_deg'], 1), flush=True)
        if i % 1000 == 0:
            print('PROGRESS', i, round(time.time() - t0, 1), 's', json.dumps(fails), flush=True)
    assert best, 'No valid R17 pose; limits unchanged'
    sc, x, r, met = best
    tool = r['tool']
    v = r['values']
    m = s.fk(v)
    pose = {'body': v, 'tool': tool.tolist(), 'arms': r['arms'],
            'scope': 'R17 static starting pose: both R14/R16 grasps locked relative to shovel; body/arms/stance retuned for higher right elbow and outward left elbow',
            'locked_grip': {'hand_rel_tool': {sd: HREL[sd].tolist() for sd in 'lr'},
                            'matrix_error': {sd: float(np.max(np.abs(m['hand_' + sd] - tool @ HREL[sd]))) for sd in 'lr'}},
            'search': {'seed': seed, 'iterations': iters, 'score': sc, 'failures': fails,
                       'offsets': {k_: (v_.tolist() if hasattr(v_, 'tolist') else v_) for k_, v_ in x.items()}},
            'metrics_r16': metrics(m16), 'metrics_r17': met, 'feet': r['feet'], 'head_aim': r['head'], 'start': start,
            'blade_ground': (tool[:3, 3] + 1.3 * tool[:3, 2]).tolist()}
    out = H / ('pose_seed%d.json' % seed)
    out.write_text(json.dumps(pose, indent=2))
    (H / ('expected_fk_seed%d.json' % seed)).write_text(json.dumps({n: b.tolist() for n, b in m.items()}))
    print('R17_FIT', out.name, round(sc, 4), json.dumps(met), flush=True)
