"""R20 key pose: blade fully shoved in beside the inside of the left foot, the author's arm pose.

Author, 2026-10-05: "He needs to lean forward instead of bending to the side." "He also needs to use his
arms to shove the shovel in the ground with less body movement than the arms. At the fully extended portion
of the animation he should have his right elbow pointed out and up in the air with his forearm and bicep at
a very small angle. Left arm gripping from under with his elbow close to his left side." "His arm is in his
chest." "His arms just don't even really move."
Grasps locked relative to the shovel (R14/R16). Arms by arm_r20 (author arm cost, upper-arm torso test).
Lean is measured FORWARD in the hips' own frame, separately from sideways bend.
Usage: python fit_key.py SEED ITERS [START.json]
"""
import sys, json, math, copy, time
from pathlib import Path

H = Path(__file__).resolve().parent
sys.path[:0] = [str(H), str(H.parent / 'dig_r17'), str(H.parent / 'dig_r19')]
import fit_pose as fp
import arm_r20
from clearance import blade_clear

np, s, legs = fp.np, fp.s, fp.legs
DEPTH = 0.12


def hips_frame(m):
    side = m['thigh_l'][:3, 3] - m['thigh_r'][:3, 3]
    side = np.array([side[0], side[1], 0.0]); side /= np.linalg.norm(side)
    fwd = np.cross(side, [0, 0, 1.0])          # character faces -Y at rest: cross(+X, +Z) = -Y
    return side, fwd


def posture(m):
    side, fwd = hips_frame(m)
    up = s.unit(m['neck_01'][:3, 3] - m['pelvis'][:3, 3])
    out = {'lean_forward_deg': math.degrees(math.atan2(up @ fwd, up[2])), 'side_bend_deg': math.degrees(math.atan2(up @ side, up[2]))}
    cc = (m['upperarm_l'][:3, 3] + m['upperarm_r'][:3, 3]) / 2
    sh_side = s.unit(m['upperarm_l'][:3, 3] - m['upperarm_r'][:3, 3])
    upd = s.unit(m['neck_01'][:3, 3] - m['pelvis'][:3, 3])
    for sd, sign in (('l', 1), ('r', -1)):
        sh, el, ha = m['upperarm_' + sd][:3, 3], m['lowerarm_' + sd][:3, 3], m['hand_' + sd][:3, 3]
        a, b = sh - el, ha - el
        out[sd] = {'elbow_inner_angle_deg': math.degrees(math.acos(np.clip(a @ b / np.linalg.norm(a) / np.linalg.norm(b), -1, 1))),
                   'elbow_above_shoulder_m': float(el[2] - sh[2]),
                   'elbow_out_of_shoulder_m': float(((el - sh) @ sh_side) * sign),
                   'elbow_tuck_m': float(np.linalg.norm(el - (sh - upd * .24 + sh_side * sign * .045)))}
    for sd in 'lr':
        a = m['calf_' + sd][:3, 3] - m['thigh_' + sd][:3, 3]
        b = m['foot_' + sd][:3, 3] - m['calf_' + sd][:3, 3]
        out['knee_' + sd] = math.degrees(math.acos(np.clip(a @ b / np.linalg.norm(a) / np.linalg.norm(b), -1, 1)))
    fl, fr = m['foot_l'][:3, 3], m['foot_r'][:3, 3]
    out['stagger_m'] = float((fr - fl) @ -fwd)
    out['width_m'] = float((fl - fr) @ side)
    return out


def build(x, base):
    v = copy.deepcopy(base)
    v['pelvis'] = {'euler': (np.array(base['pelvis']['euler']) + x['pelvis']).tolist(),
                   'location': (np.array(base['pelvis']['location']) + x['pelvis_loc']).tolist()}
    for n in ('spine_01', 'spine_02', 'spine_03'):
        v[n] = {'euler': (np.array(base[n]['euler']) + x['spine']).tolist()}
    v['clavicle_l'] = {'euler': list(x['clav_l'])}
    v['clavicle_r'] = {'euler': list(x['clav_r'])}
    for n in ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'clavicle_l', 'clavicle_r'):
        lo, hi = s.P['core'][n]
        v[n]['euler'] = [float(np.clip(v[n]['euler'][i], lo[i] + .01, hi[i] - .01)) for i in range(3)]
    v['pelvis']['location'] = [float(np.clip(c, -.249, .249)) for c in v['pelvis']['location']]
    pitch, azim = x['pitch'], x['azim']
    z = np.array([math.sin(azim * fp.rad) * math.cos(pitch * fp.rad), -math.cos(azim * fp.rad) * math.cos(pitch * fp.rad), -math.sin(pitch * fp.rad)])
    blade = np.array([x['blade'][0], x['blade'][1], -DEPTH])
    tool = s.toolframe(pitch, azim, (blade - 1.3 * z).tolist())
    m = s.fk(v)
    arms = {}
    for sd in 'lr':
        a = arm_r20.arm(m, tool, sd, fp.cal[sd]['station_m'])
        if not a:
            return None, 'arm_' + sd
        arms[sd] = a
        fp.apply_arm(v, sd, a)
    try:
        legs.plant(v, targets={sd: x['feet'][sd] + [fp.FEET16[sd][2]] for sd in 'lr'}, locked=True)
    except ValueError:
        return None, 'legs'
    head = fp.aim_head(v, s.fk(v), blade)
    m = s.fk(v)
    for sd in 'lr':
        if float(np.max(np.abs(m['hand_' + sd] - tool @ fp.HREL[sd]))) > 1e-5:
            return None, 'grasp'
        if np.linalg.norm(m['lowerarm_' + sd][:3, 3] - m['Head'][:3, 3]) <= .20:
            return None, 'head'
    ok, why = fp.shaft_clear(m, tool)
    if not ok:
        return None, why
    ok, gap, where = blade_clear(m, tool)
    if not ok:
        return None, 'blade_' + where
    return {'values': v, 'tool': tool, 'arms': arms, 'm': m, 'head': head}, None


def band(v, lo, hi, sc):
    return (max(0, lo - v) + max(0, v - hi)) / sc


def score(r):
    p = posture(r['m'])
    fl = r['m']['foot_l'][:3, 3]
    blade = r['tool'][:3, 3] + 1.3 * r['tool'][:3, 2]
    side, fwd = hips_frame(r['m'])
    ahead = float((blade - fl) @ fwd)
    inside = float((blade - fl) @ -side)
    p['blade_ahead_m'], p['blade_inside_m'] = ahead, inside
    R, L = p['r'], p['l']
    pen = (band(R['elbow_above_shoulder_m'], -.02, .12, .03) ** 2 + band(R['elbow_out_of_shoulder_m'], .10, .30, .03) ** 2
           + band(R['elbow_inner_angle_deg'], 55, 75, 8) ** 2 + band(L['elbow_tuck_m'], 0, .07, .03) ** 2
           + band(p['lean_forward_deg'], 30, 58, 4) ** 2 + 3 * band(abs(p['side_bend_deg']), 0, 6, 3) ** 2
           + band(p['stagger_m'], .30, .50, .05) ** 2 + band(p['width_m'], .22, .40, .05) ** 2
           + band(p['knee_l'], 30, 75, 8) ** 2 + band(p['knee_r'], 30, 75, 8) ** 2
           + 2 * band(ahead, -.05, .15, .04) ** 2 + 2 * band(inside, .15, .30, .04) ** 2
           + 3 * band(-float(blade[2]), DEPTH - .02, DEPTH + .03, .03) ** 2)
    return -pen, p


def perturb(x, rng, k):
    y = copy.deepcopy(x)
    y['pelvis'] = y['pelvis'] + rng.normal(0, 3 * k, 3)
    y['pelvis_loc'] = y['pelvis_loc'] + rng.normal(0, .02 * k, 3)
    y['spine'] = y['spine'] + rng.normal(0, 2 * k, 3)
    y['clav_l'] = np.clip(y['clav_l'] + rng.normal(0, 3 * k, 3), -15, 15)
    y['clav_r'] = np.clip(y['clav_r'] + rng.normal(0, 3 * k, 3), -15, 15)
    y['pitch'] = float(np.clip(y['pitch'] + rng.normal(0, 3 * k), 40, 80))
    y['azim'] = float(y['azim'] + rng.normal(0, 5 * k))
    y['blade'] = (np.array(y['blade']) + rng.normal(0, .025 * k, 2)).tolist()
    y['feet'] = {sd: (np.array(y['feet'][sd]) + rng.normal(0, .03 * k, 2)).tolist() for sd in 'lr'}
    return y


if __name__ == '__main__':
    seed, iters = int(sys.argv[1]), int(sys.argv[2])
    start = json.loads((H / sys.argv[3]).read_text()) if len(sys.argv) > 3 else json.loads((H.parent / 'dig_r19' / 'ready.json').read_text())
    rng = np.random.default_rng(seed)
    base = start['body']
    t0 = np.array(start['tool'])
    zc = t0[:3, 2]
    blade0 = t0[:3, 3] + 1.3 * zc
    X0 = {'pelvis': np.zeros(3), 'pelvis_loc': np.zeros(3), 'spine': np.zeros(3),
          'clav_l': np.array(base['clavicle_l']['euler'], float), 'clav_r': np.array(base['clavicle_r']['euler'], float),
          'pitch': math.degrees(math.asin(-zc[2])), 'azim': math.degrees(math.atan2(zc[0], -zc[1])),
          'blade': [float(blade0[0]), float(blade0[1])],
          'feet': {sd: [float(a) for a in s.fk(base)['foot_' + sd][:3, 3][:2]] for sd in 'lr'}}
    best, fails, t = None, {}, time.time()
    for i in range(iters):
        k = 1.5 if best is None else (1.0 if i < iters * .6 else .4)
        x = perturb(X0 if best is None else best[1], rng, k)
        r, why = build(x, base)
        if not r:
            fails[why] = fails.get(why, 0) + 1
            continue
        sc, p = score(r)
        if best is None or sc > best[0]:
            best = (sc, x, r, p)
            print('BEST', i, round(sc, 3), 'lean %.0f side %.0f' % (p['lean_forward_deg'], p['side_bend_deg']),
                  'R up %.2f out %.2f ang %.0f' % (p['r']['elbow_above_shoulder_m'], p['r']['elbow_out_of_shoulder_m'], p['r']['elbow_inner_angle_deg']),
                  'L tuck %.2f' % p['l']['elbow_tuck_m'], 'knees %.0f/%.0f' % (p['knee_l'], p['knee_r']),
                  'blade ahead %.2f in %.2f' % (p['blade_ahead_m'], p['blade_inside_m']), flush=True)
    assert best, ('No valid R20 key pose', fails)
    sc, x, r, p = best
    m = s.fk(r['values'])
    out = {'body': r['values'], 'tool': r['tool'].tolist(), 'arms': r['arms'], 'posture': p, 'score': sc, 'seed': seed, 'iterations': iters,
           'failures': fails, 'head_aim': r['head'], 'blade_leg_clearance_m': blade_clear(m, r['tool'])[1],
           'offsets': {k_: (v_.tolist() if hasattr(v_, 'tolist') else v_) for k_, v_ in x.items()},
           'locked_grip': {'hand_rel_tool': {sd: fp.HREL[sd].tolist() for sd in 'lr'}}}
    (H / ('key_seed%d.json' % seed)).write_text(json.dumps(out, indent=2))
    (H / ('key_fk_seed%d.json' % seed)).write_text(json.dumps({n: b.tolist() for n, b in m.items()}))
    print('R20_KEY', seed, round(sc, 3), json.dumps(p), json.dumps(fails), flush=True)
