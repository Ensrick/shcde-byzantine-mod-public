"""Compare retained native cloth relative to its identical chest-driven pins.

Python args: R12_ROOT R13_ROOT. Diagnostics, not a naturalness acceptance gate.
"""
import hashlib, json, sys
from pathlib import Path
import numpy as np

baseline, current = map(Path, sys.argv[-2:])
folders = {'R12': baseline / 'native_v1',
           'drag': current / 'native_drag_v1', 'soft': current / 'native_soft_v1'}
rows = {}
pins_reference = None
for name, folder in folders.items():
    r = json.loads((folder / 'report.json').read_text())
    data = np.load(folder / 'raw_cloth.npz')
    assert r['raw_sha256'] == hashlib.sha256((folder / 'raw_cloth.npz').read_bytes()).hexdigest()
    points, pins = data['positions'][659:840], data['pins']
    assert points.shape == (181, 1089, 3)
    fixed = points[0, pins]
    fixed_mean = fixed.mean(0)
    assert np.linalg.matrix_rank(fixed-fixed_mean) >= 2, 'Cannot infer chest frame from collinear pins.'
    relative = []
    for frame in points:
        target = frame[pins]
        centre = target.mean(0)
        u, s, vt = np.linalg.svd((fixed-fixed_mean).T @ (target-centre))
        rotation = u @ vt
        if np.linalg.det(rotation) < 0:
            u[:, -1] *= -1
            rotation = u @ vt
        relative.append((frame-centre) @ rotation.T + fixed_mean)
    relative = np.asarray(relative)
    hem = relative[:, -33:]
    deviation = hem - hem.mean(0)
    if pins_reference is None:
        pins_reference = points[:, pins].copy()
    observations = dict(
        raw_sha256=r['raw_sha256'],
        pin_difference_vs_R12_m=float(np.linalg.norm(points[:, pins]-pins_reference, axis=2).max()),
        chest_relative_hem_rms_m=float(np.sqrt(np.mean(deviation**2))),
        chest_relative_hem_excursion_m=float(np.linalg.norm(np.ptp(hem, axis=0), axis=1).max()),
        world_maximum_step_m=float(np.linalg.norm(np.diff(points, axis=0), axis=2).max()),
        raw_loop_position_gap_m=float(np.linalg.norm(points[0]-points[-1], axis=1).max()),
    )
    rows[name] = observations
record = dict(trials=rows, recipe_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              scope='Original native data, rigid chest-relative hem diagnostics; no art edits, movement threshold or naturalness acceptance claim.')
(current / 'native_comparison.json').write_text(json.dumps(record, indent=2))
print(json.dumps(record, indent=2))
