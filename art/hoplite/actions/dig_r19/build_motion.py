"""R18 dig stroke (game phases 2-13): wind up, shove the blade in, pry, lift the mud. Numerical samples only.

Author, 2026-10-05: "lean forward and bend knees, shove the shovel in and lift up the mud".
Body-driven, as a person digs: the pelvis pitches (about the shovel's horizontal axis, so the shovel never
rolls on its shaft), shifts along the shaft and rises; the knees take the drive and the right (back) heel
lifts, pivoting on its toe tip. The shovel rides rigidly with the chest, so both hands stay exactly on
their accepted grasp (arms, clavicles and fists unchanged from the ready pose; the grasp-locked left arm
has no slack for the shovel to move relative to the chest). Legs re-solved every sample by the native leg
solver within sealed limits; linear timing inside each phase, and every sample is checked against the
guard's joint-speed limit before Blender. Writes motion.json (40 fps, 4 samples per 10 fps game phase);
refuses on any invalid sample. Phase 1 (recover) and 14-15 (throw) are not authored.
Usage: python build_motion.py READY.json [OUT.json]
"""
import sys, json, math, copy
from pathlib import Path

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent / 'dig_r17'))
import fit_pose as fp
sys.path.insert(0, str(H))
from clearance import blade_clear

np = fp.np
s = fp.s
legs = fp.legs
ready = json.loads((H / sys.argv[1]).read_text())
v0 = ready['body']
tool0 = np.array(ready['tool'])
m0 = s.fk(v0)
feet = {sd: m0['foot_' + sd][:3, 3].tolist() for sd in 'lr'}
foot_rot = {sd: m0['foot_' + sd][:3, :3].tolist() for sd in 'lr'}
P0 = m0['pelvis']
PBASE = m0['root'] @ s.RI['root'] @ s.R['pelvis']
up_t, side_t, cc = fp.chest(m0)
# Pitch axis: horizontal, perpendicular to the shovel heading; sign chosen so + pitch lowers the neck.
lateral = tool0[:3, 0] / np.linalg.norm(tool0[:3, 0])
_neck = m0['neck_01'][:3, 3] - m0['pelvis'][:3, 3]
shaft = tool0[:3, 2]                    # top -> blade
BLADE0 = tool0[:3, 3] + 1.3 * shaft

# Keys per game phase (2..13): pelvis pitch (deg, + = torso down/forward), translation along the
# shaft (m, + = drive the blade in), vertical lift (m), spine pitch per bone (deg), soil on blade.
KEYS = {
    # phase: (pelvis pitch deg (+ torso down), drive along shaft m, rise m, spine pitch/bone deg, soil on blade)
    # Spine pitch stays 0: all torso pitch is about the shovel's horizontal axis, so the shovel never rolls
    # about its shaft (the accepted left underhand grasp has only 1.3 mm support margin against world up).
    2: (0.0, 0.000, 0.000, 0.0, False),     # ready, blade resting on the ground
    3: (-1.9, -0.012, 0.000, 0.0, False),  # small wind-up: blade eases up and back
    4: (-3.0, -0.025, 0.000, 0.0, False),
    5: (-0.8, 0.005, 0.000, 0.0, False),   # drive starts
    6: (2.0, 0.035, 0.000, 0.0, False),     # blade enters (dig sound as phase 6 starts)
    7: (3.5, 0.065, 0.000, 0.0, False),
    8: (5.0, 0.090, 0.000, 0.0, False),     # full depth (R19: hips bend forward, knees less)
    9: (3.0, 0.085, 0.030, 0.0, False),   # pry: torso starts back
    10: (0.0, 0.078, 0.060, 0.0, True),   # load breaks free
    11: (-3.5, 0.062, 0.090, 0.0, True),   # lift (R19: legs rise, less pitch)
    12: (-8.0, 0.058, 0.120, 0.0, True),
    13: (-12.0, 0.055, 0.145, 0.0, True),  # load held up
}
# Right (back) heel lift in degrees, pivoting the whole foot on its toe tip (ball bones are protected).
HEEL = {2: 0, 3: 0, 4: 0, 5: 0, 6: 5, 7: 10, 8: 14, 9: 12, 10: 8, 11: 4, 12: 1, 13: 0}
# R19: during the lift the hips also slide away from the left foot (m), so the torso can straighten and
# raise the blade without swinging it into the boot.
SIDE = {2: 0, 3: 0, 4: 0, 5: 0, 6: 0, 7: 0, 8: 0, 9: .015, 10: .035, 11: .055, 12: .070, 13: .080}
# R19: the hips/torso turn about the vertical during the lift (deg), swinging the shovel in toward the
# middle of the stance; a vertical turn keeps the shovel's cross axis horizontal (no roll on the shaft).
YAW = {2: 0, 3: 0, 4: 0, 5: 0, 6: 0, 7: 0, 8: 0, 9: 1.5, 10: 4.0, 11: 7.0, 12: 10.0, 13: 12.0}
PHASES = sorted(KEYS)
_bl = tool0[:3, 3] + 1.3 * tool0[:3, 2] - m0['foot_l'][:3, 3]
AWAY = np.array([_bl[0], _bl[1], 0.0]) / np.linalg.norm(_bl[:2])
TOE_R = m0['ball_leaf_r'][:3, 3].copy()
_f = m0['foot_r'][:3, 3] - TOE_R
HEEL_AXIS = np.cross(np.array([0, 0, 1.0]), np.array([_f[0], _f[1], 0]))
HEEL_AXIS /= np.linalg.norm(HEEL_AXIS)
SUB = 4


def rot_axis(axis, deg):
    a = math.radians(deg)
    axis = axis / np.linalg.norm(axis)
    K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


def _pitch_sign():
    a = math.radians(5)
    K = np.array([[0, -lateral[2], lateral[1]], [lateral[2], 0, -lateral[0]], [-lateral[1], lateral[0], 0]])
    Rt = np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
    return 1.0 if (Rt @ _neck)[2] < _neck[2] else -1.0


PITCH_SIGN = _pitch_sign()


def interp(t):
    """t in phase units (2..13); smoothstep between keys."""
    lo = max(p for p in PHASES if p <= t)
    hi = min(p for p in PHASES if p >= t)
    a, b = KEYS[lo], KEYS[hi]
    w = 0 if hi == lo else (t - lo) / (hi - lo)   # linear: constant joint speed inside each phase
    vals = [a[i] + w * (b[i] - a[i]) for i in range(4)]
    return vals, (a[4] if w < .5 else b[4])


def heel_at(t):
    lo = max(p for p in PHASES if p <= t)
    hi = min(p for p in PHASES if p >= t)
    w = 0 if hi == lo else (t - lo) / (hi - lo)
    return HEEL[lo] + w * (HEEL[hi] - HEEL[lo])


def _yaw_sign():
    b = tool0[:3, 3] + 1.3 * tool0[:3, 2] - P0[:3, 3]
    moved = rot_axis(np.array([0, 0, 1.0]), 5.0) @ b - b
    return 1.0 if moved @ AWAY > 0 else -1.0


def yaw_at(t):
    lo = max(p for p in PHASES if p <= t)
    hi = min(p for p in PHASES if p >= t)
    w = 0 if hi == lo else (t - lo) / (hi - lo)
    return YAW[lo] + w * (YAW[hi] - YAW[lo])


YAW_SIGN = _yaw_sign()


def side_at(t):
    lo = max(p for p in PHASES if p <= t)
    hi = min(p for p in PHASES if p >= t)
    w = 0 if hi == lo else (t - lo) / (hi - lo)
    return SIDE[lo] + w * (SIDE[hi] - SIDE[lo])


def back_foot(deg):
    R = rot_axis(HEEL_AXIS, deg)
    if (R @ _f)[2] < _f[2]:
        R = rot_axis(HEEL_AXIS, -deg)
    ankle = TOE_R + R @ _f
    return ankle.tolist(), (R @ np.array(foot_rot['r'])).tolist()


def sample(t, previous):
    (pitch, drive, lift, spine_pitch), soil = interp(t)
    heel = heel_at(t)
    ankle_r, rot_r = back_foot(heel)
    tg = {'l': feet['l'], 'r': ankle_r}
    fr = {'l': foot_rot['l'], 'r': rot_r}
    v = copy.deepcopy(v0)
    R = np.eye(4)
    R[:3, :3] = rot_axis(np.array([0, 0, 1.0]), YAW_SIGN * yaw_at(t)) @ rot_axis(lateral, PITCH_SIGN * pitch)
    T = np.eye(4)
    T[:3, 3] = drive * shaft + np.array([0, 0, lift]) + side_at(t) * AWAY
    piv = np.eye(4); piv[:3, 3] = P0[:3, 3]
    pivi = np.eye(4); pivi[:3, 3] = -P0[:3, 3]
    P = T @ piv @ R @ pivi @ P0
    basis = np.linalg.inv(PBASE) @ P
    v['pelvis'] = {'euler': (np.degrees(s.euler(basis[:3, :3]))).tolist(), 'location': basis[:3, 3].tolist()}
    for n in ('spine_01', 'spine_02', 'spine_03'):
        e = list(v0[n]['euler'])
        e[0] += spine_pitch
        v[n] = {'euler': e}
    for n in ('pelvis', 'spine_01', 'spine_02', 'spine_03'):
        lo, hi = s.P['core'][n]
        if not all(lo[i] <= v[n]['euler'][i] <= hi[i] for i in range(3)):
            raise ValueError(('core limit', n, t, v[n]['euler']))
    if max(abs(c) for c in v['pelvis']['location']) > .25:
        raise ValueError(('pelvis workspace', t, v['pelvis']['location']))
    legs.plant(v, targets=tg, locked=True, previous=previous, foot_rotation=fr)
    m = s.fk(v)
    tool = m['spine_03'] @ np.linalg.inv(m0['spine_03']) @ tool0
    for sd in 'lr':
        err = float(np.max(np.abs(m['hand_' + sd] - tool @ fp.HREL[sd])))
        if err > 1e-5:
            raise ValueError(('grasp moved', sd, err))
    ok, why = fp.shaft_clear(m, tool)
    if not ok:
        raise ValueError((why, t))
    ok_b, gap_b, where_b = blade_clear(m, tool)
    if not ok_b:
        raise ValueError(('blade hits leg', where_b, round(gap_b, 3), t))
    met = fp.metrics(m)
    if met['torso_lean_deg'] > s.P['policy']['torso_lean_deg']:
        raise ValueError(('lean', t, met['torso_lean_deg']))
    knees = {sd: fp_knee(m, sd) for sd in 'lr'}
    blade = tool[:3, 3] + 1.3 * tool[:3, 2]
    return v, tool, m, {'t_phase': t, 'soil': soil, 'heel_r_deg': heel, 'blade': blade.tolist(), 'blade_depth_m': float(-blade[2]),
                        'lean_deg': met['torso_lean_deg'], 'knee_deg': knees, 'pelvis_z': float(m['pelvis'][2, 3])}


def fp_knee(m, sd):
    a = m['calf_' + sd][:3, 3] - m['thigh_' + sd][:3, 3]
    b = m['foot_' + sd][:3, 3] - m['calf_' + sd][:3, 3]
    return float(np.degrees(np.arccos(np.clip(a @ b / np.linalg.norm(a) / np.linalg.norm(b), -1, 1))))


CONTROLLED = s.P['controlled']
STEP_DEG = s.P['policy']['step_deg_per_second'] / 40.0
STEP_M = s.P['policy']['translation_m_per_second'] / 40.0


def step_violations(a, b):
    """Same test as guard_r13.check(previous, dt): per controlled bone rotation/translation per 1/40 s."""
    out = []
    for n in CONTROLLED:
        ea = np.radians(a.get(n, {'euler': [0, 0, 0]})['euler']) if n in a else np.zeros(3)
        eb = np.radians(b.get(n, {'euler': [0, 0, 0]})['euler']) if n in b else np.zeros(3)
        Ra, Rb = s.rot(ea), s.rot(eb)
        ang = math.degrees(math.acos(max(-1, min(1, (np.trace(Ra.T @ Rb) - 1) / 2))))
        la = np.array(a.get(n, {}).get('location', [0, 0, 0])) if n in a else np.zeros(3)
        lb = np.array(b.get(n, {}).get('location', [0, 0, 0])) if n in b else np.zeros(3)
        if ang > STEP_DEG + 1e-3 or np.linalg.norm(lb - la) > STEP_M + 1e-6:
            out.append((n, round(ang, 2), round(float(np.linalg.norm(lb - la)), 4)))
    return out


BASE_KEYS = {k: tuple(v) for k, v in KEYS.items()}
BASE_HEEL = dict(HEEL)
BASE_SIDE = dict(SIDE)
BASE_YAW = dict(YAW)


def scale_keys(wind, drive, lift):
    """R18 stroke shape with amplitudes scaled to fit a new ready pose (R19: steeper shaft by the foot)."""
    for ph, (pitch, dr, rise, sp, soil) in BASE_KEYS.items():
        if ph in (3, 4):
            pitch, dr = pitch * wind, dr * wind
        elif ph >= 5:
            dr = dr * drive
        if ph >= 9:
            pitch, rise = pitch * lift, rise * lift
        KEYS[ph] = (pitch, dr, rise, sp, soil)
    for ph, h in BASE_HEEL.items():
        HEEL[ph] = h * drive
    for ph, sd in BASE_SIDE.items():
        SIDE[ph] = sd * lift
    for ph, yw in BASE_YAW.items():
        YAW[ph] = yw * lift


def run():
    rows = []
    prev = None
    n = (PHASES[-1] - PHASES[0]) * SUB
    for i in range(n + 1):
        t = PHASES[0] + i / SUB
        v, tool, m, info = sample(t, prev)
        if prev is not None:
            bad = step_violations(prev, v)
            if bad:
                raise ValueError(('too fast for guard', t, bad))
        prev = v
        info['game_phase'] = int(round(t)) if abs(t - round(t)) < 1e-9 else None
        rows.append({'body': v, 'tool': tool.tolist(), 'info': info, 'expected_fk': {k: b.tolist() for k, b in m.items()}})
    return rows


if __name__ == '__main__':
    scales = (1.0, 1.0, 1.0)
    if len(sys.argv) > 3 and sys.argv[3] == 'fit':
        # Largest stroke that fits: depth first, then lift, then wind-up.
        found = None
        for d in (1.0, .9, .8, .7, .6, .5):
            for l in (1.0, .9, .8, .7, .6):
                for w in (1.0, .6, .3, 0.0):
                    scale_keys(w, d, l)
                    try:
                        rows = run()
                    except ValueError as e:
                        continue
                    found = (w, d, l)
                    break
                if found:
                    break
            if found:
                break
        assert found, 'No scaled stroke fits this ready pose inside the sealed limits'
        scales = found
    scale_keys(*scales)
    rows = run()
    for r in rows:
        info = r['info']
        if info['game_phase']:
            print('PHASE', info['game_phase'], 'blade', [round(x, 3) for x in info['blade']], 'lean %.1f' % info['lean_deg'],
                  'knees', {k: round(x) for k, x in info['knee_deg'].items()}, 'pelvis_z %.3f' % info['pelvis_z'], 'soil', info['soil'], flush=True)
    out = {'ready': sys.argv[1], 'fps': 40, 'samples_per_game_phase': SUB, 'game_phases': PHASES,
           'keys': {str(k): v_ for k, v_ in KEYS.items()}, 'heel': HEEL, 'scales_wind_drive_lift': scales,
           'feet': feet, 'hand_rel_tool': {sd: fp.HREL[sd].tolist() for sd in 'lr'}, 'samples': rows,
           'scope': 'Game phases 2-13 (dig in + lift); phase 1 recover and 14-15 throw not authored'}
    (H / (sys.argv[2] if len(sys.argv) > 2 else 'motion.json')).write_text(json.dumps(out))
    print('MOTION_SAMPLES', len(rows), 'scales', scales, flush=True)
