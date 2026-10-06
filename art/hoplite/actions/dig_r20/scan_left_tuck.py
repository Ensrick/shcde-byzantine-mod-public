"""Feasibility scan: can the accepted left underhand grasp be held with the elbow tucked at the left side?

For forward-leaning bodies, place the left grip point in front of the left thigh/knee and sweep shaft pitch
and heading; solve the left arm with arm_r20 (all limits incl. upper-arm/forearm torso tests) and report the
best tuck distance found. Read-only numerical study.
"""
import sys, json, math, copy
from pathlib import Path

H = Path(__file__).resolve().parent
sys.path[:0] = [str(H), str(H.parent / 'dig_r17'), str(H.parent / 'dig_r19')]
import fit_pose as fp
import arm_r20
import fit_key as fk

np, s = fp.np, fp.s
BASE = json.loads((H.parent / 'dig_r17' / 'pose.json').read_text())['body']
st = fp.cal['l']['station_m']
results = []
for pel_x in (10, 20, 28):
    for sp_x in (5, 12, 19):
        v = copy.deepcopy(BASE)
        v['pelvis'] = {'euler': [pel_x, 0, 0], 'location': BASE['pelvis']['location']}
        for n in ('spine_01', 'spine_02', 'spine_03'):
            v[n] = {'euler': [sp_x, 0, 0]}
        v['clavicle_l'] = {'euler': [0, 0, 0]}
        m = s.fk(v)
        side, fwd = fk.hips_frame(m)
        sh = m['upperarm_l'][:3, 3]
        upd = s.unit(m['neck_01'][:3, 3] - m['pelvis'][:3, 3])
        lean = math.degrees(math.atan2(upd @ fwd, upd[2]))
        best = None
        n_ok = 0
        for drop in (.50, .60, .70, .80):                    # grip point below the shoulder along torso-down
            for ahead in (.05, .15, .25):               # in front of the torso
                for out in (-.05, .05):
                    grip = sh - upd * drop + fwd * ahead + side * out
                    for pitch in (25, 32, 40, 50):
                        for head in range(-90, 91, 15):   # shaft heading relative to the hips' forward
                            hd = math.radians(head)
                            hdir = fwd * math.cos(hd) + side * math.sin(hd)
                            z = hdir * math.cos(math.radians(pitch)) - np.array([0, 0, 1.0]) * math.sin(math.radians(pitch))
                            azim = math.degrees(math.atan2(z[0], -z[1]))
                            tool = s.toolframe(pitch, azim, [0, 0, 0])
                            tool[:3, 3] = grip - st * tool[:3, 2]
                            a = arm_r20.arm(m, tool, 'l', st)
                            if not a:
                                continue
                            n_ok += 1
                            el = np.array(a['elbow'])
                            tuck = float(np.linalg.norm(el - (sh - upd * .24 + side * .045)))
                            if best is None or tuck < best[0]:
                                best = (tuck, drop, ahead, out, pitch, head, [round(q, 1) for q in a['q']])
        results.append({'pelvis_x': pel_x, 'spine_x': sp_x, 'lean_forward_deg': round(lean, 1), 'valid': n_ok, 'best': best})
        print('BODY pelvis %d spine %d lean %.0f valid %d best %s' % (pel_x, sp_x, lean, n_ok, best), flush=True)
(H / 'out' / 'scan_left_tuck.json').write_text(json.dumps(results, indent=1))
