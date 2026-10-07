"""Plan the primed pose numerically before posing: body turn/lean, right hand, shovel heading/pitch.

Shoulders = rest master-rig shoulder joints relative to the pelvis, turned about Z and leaned about the turned
side axis. Requirements (author 2026-10-06): shovel out in front of him at about the v7 angle (pitch ~40-48),
blade between the legs nearer the left foot in the front view, top end in the right hand at his right side,
up and a bit away from the body (0.20-0.32 m from the right shoulder), left hand lower on the shaft (station
0.46) within reach (wrist <= 0.45 m from the left shoulder), fairly straight torso.
Prints the best candidates; read-only.
"""
import math, json, itertools
import numpy as np
SH = {'l': np.array([0.198, -0.018, 0.446]), 'r': np.array([-0.178, 0.015, 0.446])}
PEL = np.array([0.0, 0.043, 0.854])


def rot(axis, ang, v):
    axis = axis / np.linalg.norm(axis); c, s = math.cos(ang), math.sin(ang)
    return v * c + np.cross(axis, v) * s + axis * (axis @ v) * (1 - c)


res = []
for turn, lean, drop, az, pitch, a, b, c, st in itertools.product(
        (-10, -18, -25, -32), (18, 22, 26, 30), (0.08,), (5, 10, 15, 20), (40, 44, 48),
        (0.16, 0.20, 0.24, 0.28), (-0.04, 0.0, 0.05, 0.10), (-0.04, 0.0, 0.05), (0.46,)):
    tz = math.radians(turn)
    f = rot(np.array([0, 0, 1.0]), tz, np.array([0, -1.0, 0])); side = rot(np.array([0, 0, 1.0]), tz, np.array([1.0, 0, 0]))
    pel = PEL - np.array([0, 0, drop])
    S = {k: pel + rot(side, math.radians(lean), rot(np.array([0, 0, 1.0]), tz, v)) for k, v in SH.items()}
    up = rot(side, math.radians(lean), np.array([0, 0, 1.0]))
    R = S['r'] + f * a - up * b - side * c
    z = np.array([math.sin(math.radians(az)) * math.cos(math.radians(pitch)), -math.cos(math.radians(az)) * math.cos(math.radians(pitch)), -math.sin(math.radians(pitch))])
    L = R + (st - 0.06) * z
    tip = R + 1.24 * z
    dl = np.linalg.norm(L - S['l']); dr = np.linalg.norm(R - S['r'])
    heading_vs_chest = math.degrees(math.acos(np.clip((z[:2] / np.linalg.norm(z[:2])) @ (f[:2] / np.linalg.norm(f[:2])), -1, 1)))
    if dl > 0.50 or not (0.18 <= dr <= 0.34) or not (0.02 <= tip[0] <= 0.24) or not (0.22 <= tip[2] <= 0.48):
        continue
    if L[1] > S['l'][1] - 0.15:   # left hand must be out in front of the body
        continue
    cost = 3 * max(0, dl - 0.46) + 0.004 * (lean - 18) + 0.006 * heading_vs_chest + 0.4 * abs(tip[0] - 0.12) + 0.3 * abs(dr - 0.26)
    res.append((cost, dict(turn=turn, lean=lean, az=az, pitch=pitch, a=a, b=b, c=c, R=R.round(3).tolist(), L=L.round(3).tolist(),
                           tip=tip.round(3).tolist(), dl=round(dl, 3), dr=round(dr, 3), heading_vs_chest=round(heading_vs_chest),
                           Sl=S['l'].round(3).tolist(), Sr=S['r'].round(3).tolist())))
res.sort(key=lambda t: t[0])
print(len(res))
for cst, d in res[:8]:
    print(round(cst, 3), json.dumps(d))
