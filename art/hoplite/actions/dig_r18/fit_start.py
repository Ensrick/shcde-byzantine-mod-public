"""R18 ready pose: digging stance (left foot forward, right foot back), knees bent, torso leaning in.

Author, 2026-10-05 (on R17): "I need his feet arranged so that the right foot is back, he must bend his
knees and torso to dig" and "lean forward and bend knees, shove the shovel in and lift up the mud".
Reuses dig_r17/fit_pose.py (grasps locked relative to the shovel, native arm solver, sealed limits,
head kept at the R16 world direction) with a stance objective added and the feet free.
Usage: python fit_start.py SEED ITERATIONS
"""
import sys, json, math, copy, time
from pathlib import Path

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent / 'dig_r17'))
import fit_pose as fp

np = fp.np
s = fp.s
R17 = json.loads((H.parent / 'dig_r17' / 'pose.json').read_text())


def knee_flex(m, sd):
    a = m['calf_' + sd][:3, 3] - m['thigh_' + sd][:3, 3]
    b = m['foot_' + sd][:3, 3] - m['calf_' + sd][:3, 3]
    return float(np.degrees(np.arccos(np.clip(a @ b / np.linalg.norm(a) / np.linalg.norm(b), -1, 1))))


def stance(m, tool):
    fl, fr = m['foot_l'][:3, 3], m['foot_r'][:3, 3]
    blade = tool[:3, 3] + 1.3 * tool[:3, 2]
    return {'stagger_m': float(fr[1] - fl[1]),               # +: right foot behind (character faces -Y)
            'width_m': float(fl[0] - fr[0]),
            'knee_l_deg': knee_flex(m, 'l'), 'knee_r_deg': knee_flex(m, 'r'),
            'blade_ahead_of_left_foot_m': float(fl[1] - blade[1]),
            'blade_side_of_left_foot_m': float(blade[0] - fl[0]),
            'pelvis_height_m': float(m['pelvis'][2, 3])}


def band(v, lo, hi, scale):
    return (max(0, lo - v) + max(0, v - hi)) / scale


def score(r, x):
    met = fp.metrics(r['m'])
    st = stance(r['m'], r['tool'])
    up_r = met['r']['elbow_minus_shoulder_z']
    out_l = met['l']['elbow_lateral'] - met['l']['shoulder_lateral']
    gain = min(up_r + .127, .12) + min(out_l + .056, .08)
    pen = (band(st['stagger_m'], .38, .55, .05) ** 2 + band(st['width_m'], .18, .34, .05) ** 2
           + band(st['knee_l_deg'], 55, 85, 8) ** 2 + band(st['knee_r_deg'], 40, 70, 8) ** 2
           + band(met['torso_lean_deg'], 48, 53, 2) ** 2
           + band(st['blade_ahead_of_left_foot_m'], .15, .45, .05) ** 2 + band(st['blade_side_of_left_foot_m'], -.15, .15, .05) ** 2)
    side_bend = abs(x['spine'][2]) / 6 + abs(x['pelvis'][2]) / 10
    # Leave room for the stroke: pelvis/spine at least 6 degrees inside their sealed bounds.
    margin = 0.0
    for n in ('pelvis', 'spine_01'):
        lo, hi = s.P['core'][n]
        e = r['values'][n]['euler']
        margin += sum(max(0, 6 - min(e[i] - lo[i], hi[i] - e[i])) ** 2 for i in range(3)) / 36
    loc = r['values']['pelvis']['location']
    margin += sum(max(0, abs(c) - .12) ** 2 for c in loc) / .0009    # pelvis travel room for the drive/lift
    return gain - .05 * pen - .01 * side_bend ** 2 - .05 * margin, met, st


def perturb(x, rng, k):
    y = fp.perturb(x, rng, k)
    y['feet'] = {sd: (np.array(x['feet'][sd]) + rng.normal(0, .05 * k, 2)).tolist() for sd in 'lr'}
    return y


if __name__ == '__main__':
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1801
    iters = int(sys.argv[2]) if len(sys.argv) > 2 else 8000
    rng = np.random.default_rng(seed)
    off = R17['search']['offsets']
    X0 = {k_: (np.array(v_, float) if k_ in ('pelvis', 'pelvis_loc', 'spine', 'clav_l', 'clav_r', 'neck', 'head') else copy.deepcopy(v_)) for k_, v_ in off.items()}
    # Start from the valid R17 pose; the stance objective walks the feet back/forward from there.
    r0, why = fp.build(X0)
    assert r0, ('R17 start no longer valid', why)
    sc0, met0, st0 = score(r0, X0)
    best = (sc0, X0, r0, met0, st0)
    fails = {}
    t0 = time.time()
    for i in range(iters):
        k = 1.6 if i < iters * .5 else (.8 if i < iters * .85 else .35)
        src = best[1]
        x = perturb(src, rng, k)
        r, why = fp.build(x)
        if not r:
            fails[why] = fails.get(why, 0) + 1
            continue
        sc, met, st = score(r, x)
        if best is None or sc > best[0]:
            best = (sc, x, r, met, st)
            print('BEST', i, round(sc, 4), json.dumps({k_: round(v_, 3) for k_, v_ in st.items()}), 'lean', round(met['torso_lean_deg'], 1),
                  'Rup', round(met['r']['elbow_minus_shoulder_z'], 3), 'Lout', round(met['l']['elbow_lateral'] - met['l']['shoulder_lateral'], 3), flush=True)
        if i % 2000 == 0:
            print('PROGRESS', i, round(time.time() - t0), json.dumps(fails), flush=True)
    assert best, ('No valid R18 ready pose; limits unchanged', fails)
    sc, x, r, met, st = best
    tool = r['tool']
    v = r['values']
    m = s.fk(v)
    pose = {'body': v, 'tool': tool.tolist(), 'arms': r['arms'],
            'scope': 'R18 ready pose: grasps locked relative to shovel; digging stance (left foot forward, right back), knees bent, torso leaning in',
            'locked_grip': {'hand_rel_tool': {sd: fp.HREL[sd].tolist() for sd in 'lr'},
                            'matrix_error': {sd: float(np.max(np.abs(m['hand_' + sd] - tool @ fp.HREL[sd]))) for sd in 'lr'}},
            'search': {'seed': seed, 'iterations': iters, 'score': sc, 'failures': fails,
                       'offsets': {k_: (v_.tolist() if hasattr(v_, 'tolist') else v_) for k_, v_ in x.items()}},
            'metrics': met, 'stance': st, 'feet': r['feet'], 'head_aim': r['head'],
            'blade_ground': (tool[:3, 3] + 1.3 * tool[:3, 2]).tolist()}
    (H / ('ready_seed%d.json' % seed)).write_text(json.dumps(pose, indent=2))
    (H / ('ready_fk_seed%d.json' % seed)).write_text(json.dumps({n: b.tolist() for n, b in m.items()}))
    print('R18_READY', seed, round(sc, 4), json.dumps(st), json.dumps(met), flush=True)
