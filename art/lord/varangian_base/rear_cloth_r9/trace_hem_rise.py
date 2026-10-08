"""Measure hem rise relative to actual hard attachments; no model changes.

Args candidate_folder. Requires the unchanged1003-vertex sewn cloak topology.
Kabsch fit is accepted only when all hard attachment points remain rigid
within1micrometer. This diagnoses movement, not its causal force.
"""
from pathlib import Path
import json
import sys
import numpy as np

folder = Path(sys.argv[-1])
data = np.load(folder / 'raw_cloth.npz')
q, pins = data['positions'], data['pins']
assert q.shape == (300, 1003, 3) and len(pins) == 46
A = q[119, pins]
am = A.mean(axis=0)
rows = []
for frame in range(120, 301):
    B = q[frame - 1, pins]
    bm = B.mean(axis=0)
    u, singular, v = np.linalg.svd((A - am).T @ (B - bm))
    assert singular[-1] > 1e-7
    if np.linalg.det(u @ v) < 0:
        u[:, -1] *= -1
    rot = u @ v
    error = np.linalg.norm((A - am) @ rot + bm - B, axis=1).max()
    assert error < 1e-6, (frame, error)
    relative = (q[frame - 1] - bm) @ rot.T + am
    difference = relative[986:1003, 2] - q[119, 986:1003, 2]
    rows.append(dict(frame=frame, hard_pin_rigid_fit_error_m=float(error),
        pin_mean_world_height_change_m=float(bm[2] - am[2]),
        hem_mean_height_change_relative_to_attachment_m=float(difference.mean()),
        hem_max_height_change_relative_to_attachment_m=float(difference.max())))
result = dict(candidate=str(folder), rows=rows,
    maximum_mean_hem_rise_m=max(x['hem_mean_height_change_relative_to_attachment_m'] for x in rows),
    maximum_individual_hem_rise_m=max(x['hem_max_height_change_relative_to_attachment_m'] for x in rows),
    scope='Read-only native hard-attachment rigid fit and exact hem movement. Not force attribution or visual acceptance.')
output = folder / 'hem_rise_audit.json'
assert not output.exists()
output.write_text(json.dumps(result, indent=2))
print(json.dumps({k:v for k,v in result.items() if k != 'rows'}, indent=2))
