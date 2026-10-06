"""R20 key pose, left arm first.

Every earlier start (R16-R19) fails the new upper-arm-vs-torso test: the left arm passed into the chest.
So build the left arm as the author describes it (elbow tucked at the left side, underhand grip), take the
shovel from the left hand through the locked grasp, solve the right arm (out, up, sharply bent), lower the
body until the blade is DEPTH in the ground, and place the feet around the blade spot (blade beside the
inside of the left foot, right foot back). Same scoring as fit_key.py.
Usage: python fit_key_leftfirst.py SEED ITERS
"""
import sys, json, math, copy, time
from pathlib import Path

H = Path(__file__).resolve().parent
sys.path[:0] = [str(H), str(H.parent / 'dig_r17'), str(H.parent / 'dig_r19')]
import fit_pose as fp
import arm_r20
import fit_key as fk
from clearance import blade_clear

np, s, legs = fp.np, fp.s, fp.legs
SETUP = s.P['arm_setups']['l']
LIM = SETUP['limits_deg']
BASE = json.loads((H.parent / 'dig_r17' / 'pose.json').read_text())['body']
HREL_L_INV = np.linalg.inv(fp.HREL['l'])


def build(x):
    v = copy.deepcopy(BASE)
    v['pelvis'] = {'euler': list(x['pelvis']), 'location': list(BASE['pelvis']['location'])}
    for n in ('spine_01', 'spine_02', 'spine_03'):
        v[n] = {'euler': list(x['spine'])}
    v['clavicle_l'] = {'euler': list(x['clav_l'])}
    v['clavicle_r'] = {'euler': list(x['clav_r'])}
    for n in ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'clavicle_l', 'clavicle_r'):
        lo, hi = s.P['core'][n]
        v[n]['euler'] = [float(np.clip(v[n]['euler'][i], lo[i] + .01, hi[i] - .01)) for i in range(3)]
    q = list(x['q_l'])
    q[4] = float(np.clip(q[4], -74, 74))
    fp.apply_arm(v, 'l', {'q': q})
    m = s.fk(v)
    tool = m['hand_l'] @ HREL_L_INV
    # Lower/raise the whole body (pelvis translation) so the blade tip sits DEPTH below ground.
    blade = tool[:3, 3] + 1.3 * tool[:3, 2]
    dz = -fk.DEPTH - blade[2]
    pel_rest = m['root'] @ s.RI['root'] @ s.R['pelvis']
    loc = np.array(v['pelvis']['location']) + np.linalg.inv(pel_rest[:3, :3]) @ np.array([0, 0, dz])   # basis translation is not rotated by the basis
    v['pelvis']['location'] = [float(np.clip(c, -.249, .249)) for c in loc]   # depth shortfall is scored
    m = s.fk(v)
    tool = m['hand_l'] @ HREL_L_INV
    if abs(tool[2, 2]) < .45 or tool[2, 2] > 0:   # shaft must point down toward the ground, 27-90 deg
        return None, 'shaft_angle'
    arms = {}
    for sd in 'lr':
        a = arm_r20.arm(m, tool, sd, fp.cal[sd]['station_m'])
        if not a:
            return None, 'arm_' + sd
        arms[sd] = a
        fp.apply_arm(v, sd, a)
    blade = tool[:3, 3] + 1.3 * tool[:3, 2]
    side, fwd = fk.hips_frame(m)
    fl = blade[:2] + (side * x['foot_l'][0] - fwd * x['foot_l'][1])[:2]      # outside / behind the blade
    fr = fl + (-side * x['foot_r'][0] - fwd * x['foot_r'][1])[:2]           # right foot: inward and back
    try:
        legs.plant(v, targets={'l': fl.tolist() + [fp.FEET16['l'][2]], 'r': fr.tolist() + [fp.FEET16['r'][2]]}, locked=True)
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


SEEDS = [  # feasible tucked left arms from scan_left_tuck.py (normal-human limits)
    ([20, 0, 0], [19, 0, 0], [-37.4, -46.0, 0.9, 43.3, 14.3, -41.7, 9.3]),
    ([28, 0, 0], [12, 0, 0], [-32.3, -41.6, -5.4, 29.9, 11.2, -42.5, 8.1]),
    ([10, 0, 0], [19, 0, 0], [-35.0, -22.1, -8.0, 39.2, -22.7, -42.1, 8.6]),
    ([20, 0, 0], [12, 0, 0], [-35.0, -15.8, -16.6, 34.6, -28.8, -42.3, 8.4]),
]


def random_x(rng):
    pel, sp, q = SEEDS[rng.integers(len(SEEDS))]
    return {'pelvis': (np.array(pel) + rng.normal(0, [3, 6, 3])).tolist(), 'spine': (np.array(sp) + rng.normal(0, [2, 3, 2])).tolist(),
            'clav_l': rng.normal(0, 4, 3).tolist(), 'clav_r': rng.normal(0, 6, 3).tolist(),
            'q_l': (np.array(q) + rng.normal(0, 1, 7) * np.array([6, 6, 6, 8, 10, 4, 3])).tolist(),
            'foot_l': [float(rng.uniform(.15, .30)), float(rng.uniform(-.05, .15))], 'foot_r': [float(rng.uniform(.10, .30)), float(rng.uniform(.30, .50))]}


def perturb(x, rng, k):
    y = copy.deepcopy(x)
    for key, sd in (('pelvis', 3), ('spine', 2), ('clav_l', 3), ('clav_r', 3)):
        y[key] = (np.array(y[key]) + rng.normal(0, sd * k, 3)).tolist()
    y['q_l'] = (np.array(y['q_l']) + rng.normal(0, 1, 7) * np.array([6, 5, 6, 6, 6, 4, 2]) * k).tolist()
    y['foot_l'] = (np.array(y['foot_l']) + rng.normal(0, .02 * k, 2)).tolist()
    y['foot_r'] = (np.array(y['foot_r']) + rng.normal(0, .03 * k, 2)).tolist()
    return y


if __name__ == '__main__':
    seed, iters = int(sys.argv[1]), int(sys.argv[2])
    rng = np.random.default_rng(seed)
    best, fails = None, {}
    for i in range(iters):
        if best is None or (i < iters * .3 and rng.random() < .3):
            x = random_x(rng)
        else:
            x = perturb(best[1], rng, 1.0 if i < iters * .7 else .4)
        r, why = build(x)
        if not r:
            fails[why] = fails.get(why, 0) + 1
            continue
        sc, p = fk.score(r)
        if best is None or sc > best[0]:
            best = (sc, x, r, p)
            print('BEST', i, round(sc, 3), 'lean %.0f side %.0f' % (p['lean_forward_deg'], p['side_bend_deg']),
                  'R up %.2f out %.2f ang %.0f' % (p['r']['elbow_above_shoulder_m'], p['r']['elbow_out_of_shoulder_m'], p['r']['elbow_inner_angle_deg']),
                  'L tuck %.2f ang %.0f' % (p['l']['elbow_tuck_m'], p['l']['elbow_inner_angle_deg']), 'knees %.0f/%.0f' % (p['knee_l'], p['knee_r']),
                  'blade ahead %.2f in %.2f' % (p['blade_ahead_m'], p['blade_inside_m']), 'stagger %.2f' % p['stagger_m'], flush=True)
    assert best, ('No valid R20 key pose', fails)
    sc, x, r, p = best
    m = s.fk(r['values'])
    out = {'body': r['values'], 'tool': r['tool'].tolist(), 'arms': r['arms'], 'posture': p, 'score': sc, 'seed': seed, 'iterations': iters,
           'failures': fails, 'head_aim': r['head'], 'blade_leg_clearance_m': blade_clear(m, r['tool'])[1], 'params': x,
           'locked_grip': {'hand_rel_tool': {sd: fp.HREL[sd].tolist() for sd in 'lr'}}}
    (H / ('key_seed%d.json' % seed)).write_text(json.dumps(out, indent=2))
    (H / ('key_fk_seed%d.json' % seed)).write_text(json.dumps({n: b.tolist() for n, b in m.items()}))
    print('R20_KEY', seed, round(sc, 3), json.dumps(p), json.dumps(fails), flush=True)
