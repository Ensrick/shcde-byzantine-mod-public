"""Scan: left underhand grip re-oriented around the shaft (free roll, palm up) with the blade to the LEFT-front,
right hand keeping the accepted R14 grasp. Reports tucked-elbow feasibility. Read-only."""
import sys, json, math, copy
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path[:0] = [str(H), str(H.parent / 'dig_r17'), str(H.parent / 'dig_r19')]
import fit_pose as fp, arm_r20, fit_key as fk
np, s = fp.np, fp.s
BASE = json.loads((H.parent / 'dig_r17' / 'pose.json').read_text())['body']
res = []
for pel_x in (15, 25):
    for sp_x in (10, 17):
        v = copy.deepcopy(BASE)
        v['pelvis'] = {'euler': [pel_x, 0, 0], 'location': BASE['pelvis']['location']}
        for n in ('spine_01', 'spine_02', 'spine_03'): v[n] = {'euler': [sp_x, 0, 0]}
        v['clavicle_l'] = {'euler': [0, 0, 0]}; v['clavicle_r'] = {'euler': [0, 0, 0]}
        m = s.fk(v); side, fwd = fk.hips_frame(m)
        sh = m['upperarm_l'][:3, 3]; upd = s.unit(m['neck_01'][:3, 3] - m['pelvis'][:3, 3])
        best = None; nl = nb = 0
        for drop in (.5, .6, .7):
            for ahead in (.1, .2, .3):
                grip = sh - upd * drop + fwd * ahead + side * .02
                for pitch in (30, 40, 50, 60):
                    for head in range(0, 91, 15):          # blade toward the LEFT-front
                        hd = math.radians(head); hdir = fwd * math.cos(hd) + side * math.sin(hd)
                        z = hdir * math.cos(math.radians(pitch)) - np.array([0, 0, 1.0]) * math.sin(math.radians(pitch))
                        tool = s.toolframe(pitch, math.degrees(math.atan2(z[0], -z[1])), [0, 0, 0])
                        tool[:3, 3] = grip - fp.cal['l']['station_m'] * tool[:3, 2]
                        al = arm_r20.arm_free(m, tool, 'l', fp.cal['l']['station_m'])
                        if not al: continue
                        nl += 1
                        ar = arm_r20.arm(m, tool, 'r', fp.cal['r']['station_m'])
                        if not ar: continue
                        nb += 1
                        el = np.array(al['elbow']); tuck = float(np.linalg.norm(el - (sh - upd * .24 + side * .045)))
                        er = np.array(ar['elbow']); shr = m['upperarm_r'][:3, 3]
                        cand = (round(tuck, 3), drop, ahead, pitch, head, 'R up %.2f out %.2f flex %.0f' % (er[2] - shr[2], (er - shr) @ -side, ar['q'][3]), 'L roll %.0f' % al['handroll_deg'])
                        if best is None or tuck < best[0]: best = cand
        res.append((pel_x, sp_x, nl, nb, best)); print('BODY', pel_x, sp_x, 'left_ok', nl, 'both_ok', nb, 'best', best, flush=True)
