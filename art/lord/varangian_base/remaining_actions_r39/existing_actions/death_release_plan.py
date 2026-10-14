"""Read-only original death release chronology and calibrated shaft evidence.

This is source diagnosis, not an accepted current-model fall or contact test.
No Blender scene is opened or changed here.
"""
import hashlib
import json
from pathlib import Path

import numpy as np

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[4]
OLD = REPO / 'art/varangian/review/danish_forward_death_r4'
META = Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v2/death.json')
BASE = Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/calm_walk/native_probe_v2/BASELINE.json')
OUT = Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/DEATH_RELEASE_SOURCE.json')


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


meta = json.loads(META.read_text(encoding='utf-8-sig'))
base = json.loads(BASE.read_text(encoding='utf-8-sig'))
release = json.loads((OLD / 'grip_release.json').read_text(encoding='utf-8-sig'))
physics = json.loads((OLD / 'physics_trajectory.json').read_text(encoding='utf-8-sig'))
assert sha(meta['source']) == meta['sha256'] == meta['source_after_sha256']
assert sha(meta['samples_file']) == meta['samples_sha256']
hand = physics['release_frame'] - 1
blend_end = release['frame']
blend_start = max(hand, blend_end - 6)
assert (hand, blend_start, blend_end) == (18, 24, 30)
butt = np.asarray(base['actual_mace_local_butt'], dtype=float)
head = np.asarray(base['actual_mace_local_head'], dtype=float)
axis = (head - butt) / np.linalg.norm(head - butt)
points = np.stack([np.r_[butt, 1], np.r_[head, 1]])
rows = []
with np.load(meta['samples_file']) as samples:
    # Current imported mace endpoint calibration applies to the original
    # source's same raw imported mace, as independently checked by the mapper.
    # These are whole-mesh PCA endpoints, not a material-specific haft surface.
    initial_relative = [np.linalg.inv(palm) @ samples['mace'][0]
                        for palm in samples['palms'][0]]
    for phase, mace, palms in zip(samples['phases'], samples['mace'], samples['palms']):
        endpoints = (mace @ points.T).T[:, :3]
        length = float(np.linalg.norm(endpoints[1] - endpoints[0]))
        shaft = (endpoints[1] - endpoints[0]) / length
        cups = []
        for index, (side, palm) in enumerate(zip(('left', 'right'), palms)):
            delta = palm[:3, 3] - endpoints[0]
            axial = float(delta @ shaft)
            radial = float(np.linalg.norm(delta - axial * shaft))
            relative = np.linalg.inv(palm) @ mace
            cups.append(dict(side=side, axial_from_butt_m=axial, radial_to_PCA_axis_m=radial,
                             inside_whole_mace_endpoint_interval=0 <= axial <= length,
                             relative_mace_translation_delta_m=float(np.max(np.abs(relative[:3, 3] - initial_relative[index][:3, 3])))))
        rel = np.linalg.inv(palms[1]) @ mace
        rows.append(dict(source_phase=float(phase), source_seconds=float(phase) / 30,
                         mace_world_length_m=length, cups=cups,
                         right_hand_relative_mace_translation_delta_m=float(np.max(np.abs(rel[:3, 3] - initial_relative[1][:3, 3]))),
                         release_state='HELD' if phase <= blend_start else 'TRANSITION' if phase < blend_end else 'RELEASED'))

first_delta = next((row['source_phase'] for row in rows
                    if row['right_hand_relative_mace_translation_delta_m'] > .005), None)
first_left_delta = next((row['source_phase'] for row in rows
                         if row['cups'][0]['relative_mace_translation_delta_m'] > .005), None)
selected = [row for row in rows if row['source_phase'] in (0, 18, 19, 20, 21, 21.5, 22, 22.5, 23, 24, 24.5, 25, 26, 28, 29, 29.5, 30, 31, 36, 132, 162)]
result = dict(
    status='READ-ONLY approved original death chronology; current-model death not built',
    original_native_source=meta['source'], original_native_source_sha256=meta['sha256'],
    samples=str(Path(meta['samples_file'])), samples_sha256=meta['samples_sha256'],
    input_files={str(path): sha(path) for path in (META, BASE, OLD / 'grip_release.json',
                OLD / 'grip_release.py', OLD / 'physics_trajectory.json', OLD / 'build.py')},
    source_rate_hz=30, physics_release_frame=physics['release_frame'],
    actual_build_held_through_source_frame=blend_start,
    actual_build_blend_to_drop_source_frames=[blend_start, blend_end],
    actual_build_fully_released_source_frame=blend_end,
    source_body_final_hold_from=132,
    first_sample_right_hand_relative_translation_delta_gt5mm=first_delta,
    first_sample_left_hand_relative_translation_delta_gt5mm=first_left_delta,
    sample_count=len(rows), sample_step_original_frames=.5,
    minimum_world_mace_length_m=min(row['mace_world_length_m'] for row in rows),
    maximum_world_mace_length_m=max(row['mace_world_length_m'] for row in rows),
    selected_samples=selected,
    source_recipe_equation='held for t <= max(HAND, grip-6); physical(t, axe) for t >= grip; blend_matrix(held, physical, (t-(grip-6))/6) otherwise, with HAND=18 and grip=30',
    required_current_contract='Keep both protected original neutral fists. Right actual haft grasp is maintained through source frame24, then explicitly adapted through release transition24–30; after30 right grasp is not_required_released. The source left hand begins independently separating earlier; its5mm chronology is diagnostic and must inform a distinct deliberate left release plan, not a forced two-hand hold through24. After an explicitly declared hand release, its contact is not_required_released, never labeled passing. Preserve current Lord_Mace hand_r parent and original binding, key local transform to reproduce declared world fall after release. Check actual dropped mace/ground and frozen body/weapon at inclusive_end+1,+30,+120.',
    limitations='PCA cup-to-axis and endpoint values diagnose source chronology; they are not actual mesh grip/contact/shaft-versus-metal-head or current-model acceptance. Physics release19 differs from the built visual transition24–30. The older receipt counting31 held frames is not a release timestamp. Native2.1s traversal and4.725s corpse hold require their own explicit retiming and review.')
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
print(json.dumps(dict(output=str(OUT), sha256=sha(OUT), first_delta=first_delta,
                      first_left_delta=first_left_delta, held_through=blend_start,
                      fully_released=blend_end), indent=2))
