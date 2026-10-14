"""Source-world diagonal guide with explicit carry reconciliation at the ends.

This is a new planning derivative. It replaces the rejected rigid entry-frame
mapping, which translated the windup about half a metre into the current helmet.
No joints, raw meshes, source body poses or original human limits are changed.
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
from scipy.spatial.transform import Rotation

REPO = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
WORK = Path('D:/CodexArtWork/Lord_Remaining_Actions_R39')
OWN = REPO / 'art/lord/varangian_base/remaining_actions_r39/existing_actions'
sys.path.insert(0, str(OWN))
sys.path.insert(0, str(OWN.parent / 'mapping_review'))
from arm_model import ArmModel
from strict_surface_contacts import contacts


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def points(matrix, values):
    return (np.c_[values, np.ones(len(values))] @ np.asarray(matrix).T)[:, :3]


def rotation(value):
    left, singular, right = np.linalg.svd(value)
    result = left @ right
    assert np.linalg.det(result) > 0
    return result


def smooth(value):
    value = np.clip(value, 0., 1.)
    return value**3 * (10. + value * (-15. + 6. * value))


inventory_path = WORK / 'inventory/INVENTORY.json'
reset_path = Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json')
r28_path = REPO / 'art/lord/varangian_base/carry_skirt_r28/PROPOSED_REVIEW.json'
baseline_path = WORK / 'calm_walk/native_probe_v2/BASELINE.json'
geometry_path = WORK / 'existing_actions/current_geometry_v1/RESULT.json'
meta_path = WORK / 'existing_actions/samples_v2/right_diagonal.json'
inventory = load(inventory_path)
model = ArmModel(inventory, load(reset_path), load(r28_path))
geometry = load(geometry_path)
arrays = np.load(geometry['surfaces_npz'])
meta = load(meta_path)
source = np.load(meta['samples_file'])
assert sha(geometry['surfaces_npz']) == geometry['surfaces_sha256']
assert sha(meta['samples_file']) == meta['samples_sha256']
assert len(source['phases']) == 181
baseline = load(baseline_path)
head_local = np.r_[baseline['actual_mace_local_head'], 1.]
butt_local = np.r_[baseline['actual_mace_local_butt'], 1.]
world_mount = np.asarray(geometry['mace_world'])
hand_mount = np.linalg.inv(model.armworld @ model.fk(model.start)['hand_r']) @ world_mount
carry = model.cups(model.start, model.armworld)
grasp = np.linalg.inv(carry['r']) @ carry['l']
spacing = float(np.linalg.norm(carry['r'][:3, 3] - carry['l'][:3, 3]))
native_head_local = (np.linalg.inv(model.chestworld) @ world_mount @ head_local)[:3]
native_rotation_local = rotation(np.linalg.inv(model.chestworld)[:3, :3] @ world_mount[:3, :3])
native_rotation_world = rotation(world_mount[:3, :3])
stretch = native_rotation_world.T @ world_mount[:3, :3]
native_length = float(np.linalg.norm((world_mount @ head_local)[:3] - (world_mount @ butt_local)[:3]))
original_head = (source['mace'] @ head_local)[:, :3]
original_butt = (source['mace'] @ butt_local)[:, :3]
original_lengths = np.linalg.norm(original_head - original_butt, axis=1)
original_axes = (original_head - original_butt) / original_lengths[:, None]
fractions = np.einsum('ni,ni->n', original_head - source['palms'][:, 1, :3, 3], original_axes) / original_lengths
slide = (fractions - fractions[0]) * native_length
assert max(abs(slide[[0, -1]])) < 1e-6
slide[[0, -1]] = 0.
first_spacing = float(np.linalg.norm(source['palms'][0, 1, :3, 3] - source['palms'][0, 0, :3, 3]))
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
mace = next(obj for obj in geometry['objects'] if obj['name'] == 'Lord_Mace')
raw = arrays['mace_raw_local_points']
triangles = arrays[mace['array_prefix'] + '_triangles']
dependencies = {str(path): sha(path) for path in [inventory_path, reset_path, r28_path, baseline_path,
                geometry_path, Path(geometry['surfaces_npz']), meta_path, Path(meta['samples_file']),
                Path(__file__), Path(__import__('arm_model').__file__), Path(__import__('strict_surface_contacts').__file__)]}
out = WORK / 'existing_actions/diagonal_source_world_targets_v5'
out.mkdir(exist_ok=False)
rows = []
observations = []
started = time.monotonic()
for index, phase in enumerate(source['phases']):
    chest = source['chest'][index]
    old_local_head = (np.linalg.inv(chest) @ np.r_[original_head[index], 1.])[:3]
    old_local_rotation = rotation(np.linalg.inv(chest)[:3, :3] @ source['mace'][index, :3, :3])
    # Reconcile carry only before source12 and after source72. Interior source
    # world path is exact as a planning guide, not claimed reachable or accepted.
    weight = float(1. - smooth(phase / 12.)) if phase < 12. else float(smooth((phase - 72.) / 18.)) if phase > 72. else 0.
    endpoint_index = 0 if phase <= 45. else -1
    endpoint_chest = source['chest'][endpoint_index]
    endpoint_old_head = (np.linalg.inv(endpoint_chest) @ np.r_[original_head[endpoint_index], 1.])[:3]
    endpoint_old_rotation = rotation(np.linalg.inv(endpoint_chest)[:3, :3] @ source['mace'][endpoint_index, :3, :3])
    correction = Rotation.from_matrix(native_rotation_local @ endpoint_old_rotation.T).as_rotvec()
    target_head = (chest @ np.r_[old_local_head + weight * (native_head_local - endpoint_old_head), 1.])[:3]
    target_rotation = rotation(chest[:3, :3] @ Rotation.from_rotvec(weight * correction).as_matrix() @ old_local_rotation)
    weapon = np.eye(4)
    weapon[:3, :3] = target_rotation @ stretch
    weapon[:3, 3] = target_head - weapon[:3, :3] @ head_local[:3]
    old_spacing = np.linalg.norm(source['palms'][index, 1, :3, 3] - source['palms'][index, 0, :3, 3])
    rows.append(dict(source_phase=float(phase), head_target=target_head.tolist(), roll_target=target_rotation.tolist(),
                     arm_world=(chest @ model.attachment).tolist(),
                     spacing_target=float(np.clip(spacing * old_spacing / first_spacing, .095, .40)),
                     axial_slide_m=float(slide[index]), carry_reconciliation_weight=weight,
                     desired_weapon_world=weapon.tolist(), source_world_head=original_head[index].tolist(),
                     declared_source_head_adaptation_mm=float(np.linalg.norm(target_head - original_head[index]) * 1000)))
assert all(sha(path) == before for path, before in dependencies.items())
targets = dict(status='OFFLINE desired guide only; protected arm reach/native/pixels unresolved',
               action='right_diagonal', sample_count=len(rows), current_source_sha256=inventory['source_sha256'],
               original_source_sha256=meta['sha256'], source_body_unchanged=True, native_limits_unchanged=True,
               current_native_grasp=grasp.tolist(), current_mace_mount=hand_mount.tolist(),
               native_mace_length_m=native_length, source_slide_fraction_range=[float(min(fractions - fractions[0])), float(max(fractions - fractions[0]))],
               entry_reconciliation_source_frames=[0, 12], recovery_reconciliation_source_frames=[72, 90],
               target_derivation='Original source mace head and rotation in exact source body frame; separate smooth fifth-order carry position/orientation reconciliation only at ends. No fixed entry rotation/displacement applied to interior motion.',
               dependencies=dependencies, rows=rows)
path = out / 'TARGETS.json'
path.write_text(json.dumps(targets, indent=2) + '\n', encoding='utf-8')
print('TARGETS_PUBLISHED_BEFORE_CONTACTS', path, flush=True)
with (out / 'DESIRED_PHASES.jsonl').open('x', encoding='utf-8') as stream:
    for index, target in enumerate(rows):
        phase = source['phases'][index]
        desired_points = points(target['desired_weapon_world'], raw)
        part_rows = []
        for part in parts:
            surface = points(source['world'][index] @ source['pose'][index, part['index']], part['points'])
            found = contacts(desired_points, triangles, surface, part['triangles'])
            part_rows.append(dict(name=part['name'], noncoplanar_crossing_pairs=found['noncoplanar_crossing_pairs']))
        observation = dict(source_phase=float(phase), parts=part_rows)
        observations.append(observation)
        stream.write(json.dumps(observation) + '\n')
        stream.flush()
        (out / 'CHECKPOINT.json').write_text(json.dumps(dict(status='INCOMPLETE desired-target scan', samples=len(observations), last_phase=float(phase), targets_sha256=sha(path))) + '\n', encoding='utf-8')
        print('SOURCE_WORLD_V5', phase, sum(part['noncoplanar_crossing_pairs'] for part in part_rows), flush=True)
        if any(part['noncoplanar_crossing_pairs'] for part in part_rows):
            break
assert all(sha(path) == before for path, before in dependencies.items())
bad = [row['source_phase'] for row in observations if any(part['noncoplanar_crossing_pairs'] for part in row['parts'])]
result = dict(status='REJECTED known unsafe desired pose; incomplete early-stop scan' if bad else 'COMPLETE exact-current rigid noncoplanar desired-target observations; no accepted arm path',
              targets_sha256=sha(path), samples=len(observations), expected_samples=181, actual_equipment_names=[part['name'] for part in parts],
              bad_phases=bad, rows=observations, elapsed_seconds=time.monotonic() - started,
              limits='Desired target only; not protected-arm reachable. First unsafe desired pose stops expensive scan; incomplete results cannot claim clearance. Actual current mace/rigid helmet/collar transported by exact approved source body. No skinned, containment, continuous, native, cloth or pixel pass.')
(out / 'DESIRED_RIGID_SURFACES.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
print(json.dumps(dict(status=result['status'], samples=result['samples'], bad_phases=result['bad_phases'], elapsed_seconds=result['elapsed_seconds'])), flush=True)
