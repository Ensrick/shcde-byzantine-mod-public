"""Verify all exact scalar laws on complete paths/random bounds and profile."""
import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['OMP_NUM_THREADS'] = '1'
os.environ['MKL_NUM_THREADS'] = '1'
import hashlib
import json
import time
from pathlib import Path

import numpy as np
from arm_model import ArmModel
from batched_fk import BatchedArmModel

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[4]
WORK = Path('D:/CodexArtWork/Lord_Remaining_Actions_R39')


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


inventory = WORK / 'inventory/INVENTORY.json'
reset = Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json')
r28 = REPO / 'art/lord/varangian_base/carry_skirt_r28/PROPOSED_REVIEW.json'
model = ArmModel(load(inventory), load(reset), load(r28))
batch = BatchedArmModel(model)
paths = {}
overhead = WORK / 'mapping_review/reachable_overhead_v7/PLAN.json'
paths['overhead_v7_all181'] = np.array([row['controls'][:-1] for row in load(overhead)['rows']])
coarse = load(WORK / 'existing_actions/COUPLED_COARSE_V1.json')
worlds = []
for action in ('rest', 'overhead', 'sweep', 'right_diagonal', 'death'):
    directory = 'samples_v1' if action == 'rest' else 'samples_v2'
    meta = load(WORK / ('existing_actions/' + directory + '/' + action + '.json'))
    with np.load(meta['samples_file']) as samples:
        worlds.extend(samples['chest'] @ model.attachment)
        if action in ('sweep', 'right_diagonal'):
            seed = next(entry for entry in coarse['actions'] if entry['action'] == action)
            phases = np.array([row['source_phase'] for row in seed['rows']])
            controls = np.array([row['controls'][:-1] for row in seed['rows']])
            paths[action + '_all_source_phases'] = np.column_stack([
                np.interp(samples['phases'], phases, controls[:, index])
                for index in range(len(model.controls))])
worlds = np.array(worlds)
rng = np.random.default_rng(390713)
paths['bounded_random1024'] = rng.uniform(model.lo, model.hi, size=(1024, len(model.controls)))
records = []
for name, values in paths.items():
    assert np.all(values >= model.lo - 1e-7) and np.all(values <= model.hi + 1e-7)
    predicted = batch.fk_many(values, full=True)
    maximum = 0.
    palm_max_mm = 0.
    scalar_started = time.perf_counter()
    for index, row in enumerate(values):
        actual = model.fk(row, full=True)
        assert set(actual) == set(predicted)
        maximum = max(maximum, max(float(np.abs(actual[bone] - predicted[bone][index]).max()) for bone in actual))
        world = worlds[index % len(worlds)]
        for side in ('l', 'r'):
            old = world @ actual['hand_' + side] @ model.palms[side]
            new = world @ predicted['hand_' + side][index] @ model.palms[side]
            palm_max_mm = max(palm_max_mm, float(np.linalg.norm(old[:3, 3] - new[:3, 3]) * 1000))
    scalar_seconds = time.perf_counter() - scalar_started
    assert maximum < 1e-12 and palm_max_mm < .02, (name, maximum, palm_max_mm)
    records.append(dict(case=name, samples=len(values), every_rig_bone=len(predicted),
                        maximum_matrix_error=maximum, maximum_world_palm_error_mm=palm_max_mm,
                        full_scalar_comparison_seconds=scalar_seconds))

values = paths['sweep_all_source_phases']
pruned = model.fk(values[0], full=False)
full = model.fk(values[0], full=True)
repeat = 12
start = time.perf_counter()
for _ in range(repeat):
    for row in values:
        model.fk(row, full=False)
scalar_seconds = time.perf_counter() - start
start = time.perf_counter()
for _ in range(repeat):
    batch.fk_many(values, full=False)
batched_seconds = time.perf_counter() - start
result = dict(status='PASS exact mathematical phase batching only; native Blender guards/geometry still final',
              dependencies={str(path): sha(path) for path in (inventory, reset, r28, OWN / 'arm_model.py',
                                                            OWN / 'batched_fk.py', overhead)},
              numerical_threads=1, cases=records,
              scalar_pruned_hand_ancestors=len(pruned), full_rig_bones=len(full),
              statement='Original V1 already calls fk(...,False): it prunes to hand ancestors, not all73 bones. This batching removes repeated Python-per-phase reconstruction without changing any FK equation.',
              benchmark=dict(phases_per_call=len(values), repetitions=repeat,
                             scalar_seconds=scalar_seconds, batched_seconds=batched_seconds,
                             speedup=scalar_seconds / batched_seconds),
              native_original_palm_calibration_mm=model.palm_calibration_mm,
              limitations='Not an approximate retarget, optimizer convergence proof, native pose/contact check, actual source-path reproduction, pixels or author approval. All old scalar/source models and native guards remain untouched.')
output = WORK / 'existing_actions/BATCHED_FK_PROOF.json'
assert not output.exists()
output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
print(json.dumps(result, indent=2))
