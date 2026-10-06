"""Shovel blade vs legs/feet clearance (R19: blade beside the left foot must not cut the boot).

The blade face is sampled on a grid over its measured extent in the tool frame (blade_points.json:
x +-0.11 m, z 0.98-1.30 m, from the scene's B3_Shovel iron faces). Each leg is three capsules along the
actual bones: thigh->calf (r 0.085), calf->ankle (boot shin, r 0.07) and ankle->toe tip (foot, r 0.055).
A blade sample closer than radius + MARGIN to a capsule axis fails. Coarse proxy, not mesh collision.
"""
import json
from pathlib import Path
import numpy as np

H = Path(__file__).resolve().parent
_B = json.loads((H / 'blade_points.json').read_text())
_P = np.array(_B['points'])
_xs = np.linspace(_P[:, 0].min(), _P[:, 0].max(), 7)
_zs = np.linspace(_P[:, 2].min(), _P[:, 2].max(), 7)
GRID = np.array([[x, 0.0, z, 1.0] for x in _xs for z in _zs])
MARGIN = .02
CAPSULES = [('thigh_{}', 'calf_{}', .085), ('calf_{}', 'foot_{}', .07), ('foot_{}', 'ball_leaf_{}', .055)]


def blade_clear(m, tool):
    pts = (tool @ GRID.T).T[:, :3]
    worst = 9.0
    where = None
    for sd in 'lr':
        for a_, b_, r in CAPSULES:
            A = m[a_.format(sd)][:3, 3]
            B = m[b_.format(sd)][:3, 3]
            ab = B - A
            u = np.clip((pts - A) @ ab / (ab @ ab), 0, 1)
            d = np.linalg.norm(pts - (A + u[:, None] * ab), axis=1) - r
            k = float(d.min())
            if k < worst:
                worst, where = k, a_.format(sd)
    return worst >= MARGIN, worst, where
