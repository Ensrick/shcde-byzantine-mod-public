"""Continue a flushed read-only desired-target scan into a new output receipt."""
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
WORK = Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions')
sys.path.insert(0, str(REPO / 'art/lord/varangian_base/remaining_actions_r39/mapping_review'))
from strict_surface_contacts import contacts


def load(path):
    return json.loads(Path(path).read_text())


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def points(matrix, values):
    return (np.c_[values, np.ones(len(values))] @ np.asarray(matrix).T)[:, :3]


targets_path = WORK / 'diagonal_source_world_targets_v5/TARGETS.json'
partial_path = targets_path.with_name('DESIRED_PHASES.jsonl')
targets = load(targets_path)
prior = [json.loads(line) for line in partial_path.read_text().splitlines()]
assert 0 < len(prior) < 181 and not any(part['noncoplanar_crossing_pairs'] for row in prior for part in row['parts'])
geometry_path = WORK / 'current_geometry_v1/RESULT.json'
geometry = load(geometry_path)
arrays = np.load(geometry['surfaces_npz'])
meta_path = WORK / 'samples_v2/right_diagonal.json'
meta = load(meta_path)
source = np.load(meta['samples_file'])
assert sha(geometry['surfaces_npz']) == geometry['surfaces_sha256']
assert sha(meta['samples_file']) == meta['samples_sha256']
assert len(targets['rows']) == targets['sample_count'] == len(source['phases']) == 181
assert all(row['source_phase'] == source['phases'][index] for index, row in enumerate(prior))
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
assert all([part['name'] for part in row['parts']] == [part['name'] for part in parts] for row in prior)
mace = next(obj for obj in geometry['objects'] if obj['name'] == 'Lord_Mace')
raw = arrays['mace_raw_local_points']
triangles = arrays[mace['array_prefix'] + '_triangles']
dependencies = {str(path): sha(path) for path in [targets_path, partial_path, geometry_path, Path(geometry['surfaces_npz']),
                meta_path, Path(meta['samples_file']), Path(__file__), Path(__import__('strict_surface_contacts').__file__)]}
out = WORK / 'diagonal_source_world_targets_v5_remaining'
out.mkdir(exist_ok=False)
started = time.monotonic()
rows = []
with (out / 'REMAINING_PHASES.jsonl').open('x', encoding='utf-8') as stream:
    for index in range(len(prior), 181):
        target = targets['rows'][index]
        desired = points(target['desired_weapon_world'], raw)
        part_rows = []
        for part in parts:
            actual = points(source['world'][index] @ source['pose'][index, part['index']], part['points'])
            found = contacts(desired, triangles, actual, part['triangles'])
            part_rows.append(dict(name=part['name'], noncoplanar_crossing_pairs=found['noncoplanar_crossing_pairs']))
        row = dict(source_phase=float(source['phases'][index]), parts=part_rows)
        rows.append(row)
        stream.write(json.dumps(row) + '\n')
        stream.flush()
        (out / 'CHECKPOINT.json').write_text(json.dumps(dict(status='INCOMPLETE remaining desired scan',
              retained_original_samples=len(prior), completed_remaining=len(rows), last_phase=row['source_phase'])) + '\n', encoding='utf-8')
        if len(rows) % 15 == 0:
            print('REMAINING_DESIRED', row['source_phase'], len(prior) + len(rows), flush=True)
        if any(part['noncoplanar_crossing_pairs'] for part in part_rows):
            break
assert all(sha(path) == before for path, before in dependencies.items())
complete = prior + rows
bad = [row['source_phase'] for row in complete if any(part['noncoplanar_crossing_pairs'] for part in row['parts'])]
result = dict(status='REJECTED known unsafe desired pose; no complete clearance' if bad else 'COMPLETE actual-current rigid desired-guide observations; arm solve/native pending',
              targets_sha256=sha(targets_path), expected_samples=181, samples=len(complete), retained_partial_samples=len(prior),
              bad_phases=bad, actual_equipment_names=[part['name'] for part in parts], rows=complete,
              dependencies=dependencies, elapsed_seconds=time.monotonic() - started,
              limits='Complete desired guide if181 samples, not a reachable arm path. Reuses exact immutable flushed prior phases; never modifies prior receipts. Actual current mace and eight helmet surfaces plus collar transported by approved source body. Noncoplanar samples only; no native/skinned/continuous/containment/cloth/pixel or author pass.')
(out / 'RESULT.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
print(json.dumps(dict(status=result['status'], samples=result['samples'], bad=result['bad_phases'], elapsed=result['elapsed_seconds'])), flush=True)
