"""Compare exact native temporal and regional edge strain, without art edits.

Args: candidate_folder. H21 diagnosis supplies unchanged starting topology.
No derivative/strain threshold alone establishes physical or visual quality.
"""
from pathlib import Path
import json
import sys
import numpy as np

folder = Path(sys.argv[-1])
root = folder.parent
reference = json.loads((root / 'diagnosis/diagnosis.json').read_text())
report = json.loads((folder / 'report.json').read_text())
assert report['cloth_vertices'] == reference['vertices'] == 1003
rest = np.array(reference['rest'], dtype=float)
edges = set()
for face in reference['polygons_list']:
    for a, b in zip(face, face[1:] + face[:1]):
        edges.add(tuple(sorted((a, b))))
edges = np.array(sorted(edges), dtype=int)
lengths = np.linalg.norm(rest[edges[:, 1]] - rest[edges[:, 0]], axis=1)
raw = np.load(folder / 'raw_cloth.npz')['positions'][119:300]
assert raw.shape == (181, 1003, 3) and np.isfinite(raw).all()
regions = {}
for name, selection in [('shoulder', (edges < 459).all(axis=1)),
                        ('lower', (edges >= 459).all(axis=1)),
                        ('transition', (edges[:, 0] < 459) & (edges[:, 1] >= 459))]:
    selected = selection & (lengths > .005)
    assert selected.any()
    e = edges[selected]
    stretch = np.linalg.norm(raw[:, e[:, 1]] - raw[:, e[:, 0]], axis=2) / lengths[selected]
    index = np.unravel_index(np.argmax(stretch), stretch.shape)
    regions[name] = dict(maximum_stretch=float(stretch[index]),
        worst_native_frame=int(index[0] + 120), worst_edge=e[index[1]].tolist(),
        phase_maxima={str(f):float(stretch[f-120].max()) for f in [120,160,170,180,210,300]})
velocity = np.diff(raw, axis=0)
acceleration = np.diff(velocity, axis=0)
speed = np.linalg.norm(velocity, axis=2)
cosine = (velocity[1:] * velocity[:-1]).sum(axis=2) / np.maximum(speed[1:] * speed[:-1], 1e-14)
result = dict(candidate=str(folder), candidate_sha256=report['candidate_sha256'],
    regions=regions, maximum_native_step_m=float(speed.max()),
    maximum_second_difference_m=float(np.linalg.norm(acceleration, axis=2).max()),
    large_single_frame_reversals=int(((speed[1:] > .04) & (speed[:-1] > .04) & (cosine < -.5)).sum()),
    scope='Exact native mesh samples against unchanged H21 sewn rest edges over5mm. Derivative diagnostics, not universal anatomy/physics/visual acceptance.')
(folder / 'native_fabric_audit.json').write_text(json.dumps(result, indent=2))
print(json.dumps(result, indent=2))
