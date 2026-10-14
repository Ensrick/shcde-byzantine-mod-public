"""Read-only source-transform/current-surface windup diagnostic, not acceptance.

Applies the captured original source mace matrices to the actual current mace
mesh. This does not assert that an uncaptured old mesh was identical.
"""
import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['OMP_NUM_THREADS'] = '1'
import hashlib
import json
import sys
import time
from pathlib import Path
import numpy as np

REPO = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
WORK = Path('D:/CodexArtWork/Lord_Remaining_Actions_R39')
sys.path.insert(0, str(REPO / 'art/lord/varangian_base/remaining_actions_r39/mapping_review'))
from strict_surface_contacts import contacts


def load(path):
    return json.loads(Path(path).read_text())


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def points(matrix, values):
    return (np.c_[values, np.ones(len(values))] @ np.asarray(matrix).T)[:, :3]


geometry_path = WORK / 'existing_actions/current_geometry_v1/RESULT.json'
geometry = load(geometry_path)
arrays = np.load(geometry['surfaces_npz'])
meta_path = WORK / 'existing_actions/samples_v2/right_diagonal.json'
meta = load(meta_path)
source = np.load(meta['samples_file'])
previous_path = WORK / 'existing_actions/DIAGONAL_TARGET_DIAGNOSTIC.json'
previous = load(previous_path)
assert sha(geometry['surfaces_npz']) == geometry['surfaces_sha256']
assert sha(meta['samples_file']) == meta['samples_sha256']
assert len(previous['rows']) == 61
parts = []
for obj in geometry['objects']:
    if not (obj['name'].startswith('Lord_Helmet') or obj['name'] == 'Lord_R17_Neck_and_Upper_Chest_Guard'):
        continue
    bone = obj['parent_bone']
    assert obj['parent_type'] == 'BONE' and bone in geometry['head_neck_chest']
    parts.append(dict(name=obj['name'], index=meta['bones'].index(bone),
                      points=points(np.linalg.inv(geometry['head_neck_chest'][bone]['matrix_world']),
                                    arrays[obj['array_prefix'] + '_world']),
                      triangles=arrays[obj['array_prefix'] + '_triangles']))
assert len(parts) == 9
raw = arrays['mace_raw_local_points']
mace = next(obj for obj in geometry['objects'] if obj['name'] == 'Lord_Mace')
triangles = arrays[mace['array_prefix'] + '_triangles']
dependencies = {str(path): sha(path) for path in [geometry_path, Path(geometry['surfaces_npz']),
                meta_path, Path(meta['samples_file']), previous_path, Path(__file__),
                Path(__import__('strict_surface_contacts').__file__)]}
started = time.monotonic()
rows = []
for index in range(61):
    original_tool = points(source['mace'][index], raw)
    observations = []
    for part in parts:
        surface = points(source['world'][index] @ source['pose'][index, part['index']], part['points'])
        result = contacts(original_tool, triangles, surface, part['triangles'])
        observations.append(dict(name=part['name'], original_transform_crossing_pairs=result['noncoplanar_crossing_pairs']))
    rows.append(dict(source_phase=float(source['phases'][index]), original_source_weapon_world=source['mace'][index].tolist(),
                     observations=observations))
    if index % 15 == 0:
        print('ORIGINAL_DIAGONAL', source['phases'][index],
              sum(row['original_transform_crossing_pairs'] for row in observations), flush=True)
assert all(sha(path) == before for path, before in dependencies.items())
out = WORK / 'existing_actions/DIAGONAL_ORIGINAL_TRANSFORM_DIAGNOSTIC.json'
assert not out.exists()
result = dict(status='COMPLETE read-only windup subset diagnostic; no accepted path or native actor',
              source_phase_range=[0, 30], sample_count=len(rows),
              source_transform_bad_phases=[row['source_phase'] for row in rows
                                          if any(obj['original_transform_crossing_pairs'] for obj in row['observations'])],
              adapted_goal_bad_phases=previous['desired_bad_phases'], fitted_bad_phases=previous['fitted_bad_phases'],
              current_geometry_source_sha256=geometry['source_sha256'], original_body_source_sha256=meta['sha256'],
              dependencies=dependencies, rows=rows, elapsed_seconds=time.monotonic() - started,
              limitations='Captured original source mace transforms applied to current actual raw mace mesh and current fitted rigid helmet/collar transported by exact source Head/spine03 poses. Does not certify the old raw mesh, full action, skinned surfaces, containment, continuous collision, native rig, pixels, or author acceptance.')
out.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
print(json.dumps({key: result[key] for key in ['source_transform_bad_phases', 'adapted_goal_bad_phases', 'elapsed_seconds']}), flush=True)
