"""Verify complete V6 residual law against unchanged scalar phase equations."""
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
from attack_batch import AttackBatch

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[4]
WORK = Path('D:/CodexArtWork/Lord_Remaining_Actions_R39')


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def unit(value):
    return value / np.linalg.norm(value)


def rotation(value):
    left, singular, right = np.linalg.svd(value)
    result = left @ right
    assert np.linalg.det(result) > 0
    return result


def turn(first, last):
    first, last = unit(first), unit(last)
    vector = np.cross(first, last)
    cosine = float(first @ last)
    assert cosine > -.99
    skew = np.array([[0, -vector[2], vector[1]], [vector[2], 0, -vector[0]], [-vector[1], vector[0], 0]])
    return np.eye(3) + skew + skew @ skew / (1 + cosine)


inventory = load(WORK / 'inventory/INVENTORY.json')
model = ArmModel(inventory,
                 load('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json'),
                 load(REPO / 'art/lord/varangian_base/carry_skirt_r28/PROPOSED_REVIEW.json'))
carry = model.cups(model.start, model.armworld)
grasp = np.linalg.inv(carry['r']) @ carry['l']
spacing = float(np.linalg.norm(carry['r'][:3, 3] - carry['l'][:3, 3]))
initial = np.r_[model.start, spacing]
base = load(WORK / 'calm_walk/native_probe_v2/BASELINE.json')
headlocal = np.r_[base['actual_mace_local_head'], 1.]
buttlocal = np.r_[base['actual_mace_local_butt'], 1.]
native_weapon = np.array(next(o for o in inventory['objects'] if o['name'] == 'Lord_Mace')['matrix_world'])
mount = np.linalg.inv(model.armworld @ model.fk(model.start)['hand_r']) @ native_weapon
native_head = (native_weapon @ headlocal)[:3]
native_butt = (native_weapon @ buttlocal)[:3]
native_length = float(np.linalg.norm(native_head - native_butt))
coarse = load(WORK / 'existing_actions/COUPLED_COARSE_V1.json')


def context(action):
    meta = load(WORK / ('existing_actions/samples_v2/' + action + '.json'))
    assert sha(meta['samples_file']) == meta['samples_sha256']
    data = np.load(meta['samples_file'])
    oldheads = (data['mace'] @ headlocal)[:, :3]
    oldbutts = (data['mace'] @ buttlocal)[:, :3]
    oldlength = np.linalg.norm(oldheads - oldbutts, axis=1)
    oldaxes = (oldheads - oldbutts) / oldlength[:, None]
    fraction = np.einsum('ni,ni->n', oldheads - data['palms'][:, 1, :3, 3], oldaxes) / oldlength
    slide = (fraction - fraction[0]) * native_length
    assert np.max(np.abs(slide[[0, -1]])) < 1e-6
    slide[[0, -1]] = 0.
    local = (np.linalg.inv(data['chest']) @ np.column_stack([oldheads, np.ones(len(oldheads))])[:, :, None])[:, :3, 0]
    current_local = (np.linalg.inv(model.chestworld) @ np.r_[native_head, 1])[:3]
    change = turn(np.linalg.inv(data['chest'][0])[:3, :3] @ oldaxes[0],
                  np.linalg.inv(model.chestworld)[:3, :3] @ unit(native_head - native_butt))
    entry = rotation(np.linalg.inv(model.chestworld)[:3, :3] @ native_weapon[:3, :3])
    first_rotation = rotation(np.linalg.inv(data['chest'][0])[:3, :3] @ data['mace'][0, :3, :3])
    roll = np.linalg.inv(change @ first_rotation) @ entry
    source_spacing = float(np.linalg.norm(data['palms'][0, 1, :3, 3] - data['palms'][0, 0, :3, 3]))
    goals = []
    rotations = []
    spaces = []
    for index, chest in enumerate(data['chest']):
        goals.append((chest @ np.r_[current_local + change @ (local[index] - local[0]), 1])[:3])
        rotations.append(rotation(chest[:3, :3] @ change @ rotation(np.linalg.inv(chest)[:3, :3] @ data['mace'][index, :3, :3]) @ roll))
        spaces.append(float(np.clip(spacing * np.linalg.norm(data['palms'][index, 1, :3, 3] - data['palms'][index, 0, :3, 3]) / source_spacing, .095, .40)))
    worlds = data['chest'] @ model.attachment
    if action == 'overhead':
        values = np.array([row['controls'] for row in load(WORK / 'mapping_review/reachable_overhead_v7/PLAN.json')['rows']])
    else:
        seed = next(entry for entry in coarse['actions'] if entry['action'] == action)
        phases = np.array([row['source_phase'] for row in seed['rows']])
        controls = np.array([row['controls'] for row in seed['rows']])
        values = np.column_stack([np.interp(data['phases'], phases, controls[:, index]) for index in range(len(initial))])
    return AttackBatch(model, worlds, grasp, spacing, mount, headlocal, buttlocal, slide), np.array(goals), np.array(rotations), np.array(spaces), values


def scalar_rows(adapter, values, goals, rotations, spaces):
    rows = []
    for index, value in enumerate(values):
        frames = model.fk(value[:-1], full=False)
        right = adapter.worlds[index] @ frames['hand_r'] @ model.palms['r']
        left = adapter.worlds[index] @ frames['hand_l'] @ model.palms['l']
        offset = grasp[:3, 3].copy()
        offset[2] *= value[-1] / spacing
        goal = right[:3, 3] + right[:3, :3] @ offset
        axis_goal = unit(right[:3, :3] @ grasp[:3, 2])
        weapon = adapter.worlds[index] @ frames['hand_r'] @ mount
        tool_axis = unit((weapon @ headlocal)[:3] - (weapon @ buttlocal)[:3])
        weapon[:3, 3] += tool_axis * adapter.slide[index]
        head = (weapon @ headlocal)[:3]
        butt = (weapon @ buttlocal)[:3]
        projections = [float((cup[:3, 3] - butt) @ tool_axis) for cup in (right, left)]
        rows.append(np.r_[6000 * (left[:3, 3] - goal), 600 * (unit(left[:3, 2]) - axis_goal),
                          260 * (head - goals[index]), 35 * (rotation(weapon[:3, :3]) - rotations[index]).reshape(-1),
                          40 * (value[-1] - spaces[index]), [1500 * max(0, .035 - q) for q in projections],
                          [1500 * max(0, q - native_length + .09) for q in projections],
                          200 * max(0, .045 - butt[2]), 5 * (value - initial)])
    return np.array(rows)


records = []
contexts = {}
for action in ('overhead', 'sweep', 'right_diagonal'):
    adapter, goals, rotations, spaces, values = context(action)
    contexts[action] = (adapter, goals, rotations, spaces, values)
    old = scalar_rows(adapter, values, goals, rotations, spaces)
    new = adapter.residual_rows(values, goals, rotations, spaces, native_length, initial)
    maximum = float(np.abs(old - new).max())
    assert maximum < 1e-9 and old.shape == new.shape == (len(values), 37)
    records.append(dict(action=action, phases=len(values), channels=37, max_residual_component_error=maximum))

rng = np.random.default_rng(3937)
adapter, goals, rotations, spaces, values = contexts['overhead']
for trial in range(4):
    random_values = np.column_stack([rng.uniform(model.lo, model.hi, size=(len(values), len(model.controls))),
                                     rng.uniform(.095, .40, size=len(values))])
    old = scalar_rows(adapter, random_values, goals, rotations, spaces)
    new = adapter.residual_rows(random_values, goals, rotations, spaces, native_length, initial)
    maximum = float(np.abs(old - new).max())
    assert maximum < 1e-9
    records.append(dict(case='bounded_random' + str(trial), phases=len(values), channels=37, max_residual_component_error=maximum))

adapter, goals, rotations, spaces, values = contexts['sweep']
repeat = 12
started = time.perf_counter()
for _ in range(repeat):
    scalar_rows(adapter, values, goals, rotations, spaces)
scalar_seconds = time.perf_counter() - started
started = time.perf_counter()
for _ in range(repeat):
    adapter.residual_rows(values, goals, rotations, spaces, native_length, initial)
batched_seconds = time.perf_counter() - started
result = dict(status='PASS full37-channel scalar/batched residual equivalence; no optimizer/native acceptance',
              comparison_tolerance=1e-9, cases=records,
              dependencies={str(path): sha(path) for path in (OWN / 'arm_model.py', OWN / 'batched_fk.py', OWN / 'attack_batch.py', OWN / 'profile_attack_batch.py')},
              benchmark=dict(phases=177, repetitions=repeat, scalar_seconds=scalar_seconds,
                             batched_seconds=batched_seconds, speedup=scalar_seconds / batched_seconds),
              preservation='Same parent/rest/basis FK, coherent source targets, full actual current relative grasp, source axial mace slide, every residual channel/weight and native limits. No Blender/model/source change. Original scalar/native complete guards remain final.',
              limitations='Floating-point reductions may differ at tiny rounding level; measured complete residual differences retained. Mathematical equivalence does not certify optimizer branch/convergence, actual surfaces, native playback, cloth, pixels or author approval.')
out = WORK / 'existing_actions/BATCHED_RESIDUAL_PROOF.json'
assert not out.exists()
out.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
print(json.dumps(result, indent=2))
