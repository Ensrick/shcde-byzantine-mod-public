"""Copy the fully checked exact waist pose to fresh v4; metadata only.

The concrete replay is replay_initial_v4_basis.py, which initializes the frozen
guard on untouched p14 and replays all recorded native bases on pinned v3.
The waist derivation retains native spine01/02 lengths and exact spine03 world.
No d.body-only reconstruction, fitting, source changes or active publication.
"""
import hashlib, json, shutil
from pathlib import Path

H = Path(__file__).resolve().parent.parent
REPO = H.parents[3]

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def rec(p):
    return {'path': p.relative_to(REPO).as_posix(), 'sha256': sha(p)}

scene = H / 'out/waist_compensated_reach_near10.blend'
waist_path = H / 'out/waist_compensated_reach_near10.json'
pre_path = H / 'out/v4_pre_save_params.json'
check_path = H / 'out/v4_pre_save_full_gates.json'
replay_path = H / 'out/v4_basis_replay_check.json'
out_scene = H / 'out/initial_pose_v4.blend'
out_params = H / 'out/initial_pose_v4.json'
out_summary = H / 'out/fit_summary_v4.json'
for p in (out_scene, out_params, out_summary):
    if p.exists() or not p.resolve().is_relative_to((H / 'out').resolve()):
        raise ValueError('Fresh owned v4 only')
pins = {
    scene: '0bcf7641edf896d322979ee51e22fd09832b3d34effb694ab7e87169c8acff8e',
    waist_path: '1fbc556661c72c0e7f3bf99d84ed3f929580f03ff35ca2d9e64d09e6392d1697',
    pre_path: 'e2ea20f8cbc75521d6b96b766572816213ef55de1aa96c553e385b15c64c2ce6',
    check_path: '1fe514454da539fa23e2009bd829ccd3b02b0fba04110751d15bed106b6f1bc9',
    replay_path: '18696b1e3c61e2cf1bb3de1a136f1be7f7c6bc71043cefb8ef83ab99f229625f',
    H / 'case.json': '012f90637656a687fc0cf2eadfdac867fd4e0ce31fdbe974e166c2dfd2985d61',
    H.parent / 'dig_r20/out/key/p14.blend': '98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4',
}
for p, digest in pins.items():
    if sha(p) != digest:
        raise ValueError('Frozen v4 input changed: ' + p.name)
waist = json.loads(waist_path.read_bytes())
native = waist['native_geometry_checks']
checked = json.loads(check_path.read_bytes())
replay = json.loads(replay_path.read_bytes())
if not checked['one_initial_native_checks_passed'] or not checked['new_stricter_guard_passed'] or checked['additional_geometry_failures'] or not replay['passed']:
    raise ValueError('Full frozen candidate/replay gate refused')
data = json.loads(pre_path.read_bytes())
data.update(status='PROPOSED_ONE_INITIAL_POSE_PENDING_FINAL_REOPEN_AND_AUTHOR_REVIEW',
            scope='ONE initial static stance. Exact v3 arms/head/tool plus native-length two-link waist compensation. Complete pre-save source/physical/geometry checks pass. LH cloth interfaces remain reported for pixel review. No motion, active registry, author acceptance or install.',
            scene=out_scene.relative_to(REPO).as_posix(), sha256=sha(scene),
            guard=checked['initial_new_strict_guard'],
            complete_hand_errors={s: [q['derived_full_contact_error'][n] for n in ('position_m', 'rotation_deg', 'maximum_matrix_element')]
                                  for s, q in checked['independent_declared_complete_contact_rule']['contacts'].items()},
            actual_shaft_body_geometry=checked['actual_wooden_shaft_geometry'],
            target_geometry=checked['actual_blade_target'],
            blade_boot_leg=checked['actual_blade_left_boot_leg_geometry'],
            forearm_cuirass_closed_hull_geometry=checked['source_identity_forearm_body_clearance'],
            combined_skin_sleeve_pairs={n: q['narrow_phase'] for n, q in checked['initial_original_source_checks']['actual_mesh_pairs'].items()})
data['params']['waist_compensation_world_m'] = waist['delta_pelvis_world_m']
data['params']['waist_compensation_method'] = 'native spine01+spine02 fixed-length two-link; exact v3 spine03 global matrix held'
data['params']['native_basis_override_required'] = True
data['reproduction_recipe'].update(replay_script=rec(H / 'out/replay_initial_v4_basis.py'),
                                    replay_check=rec(replay_path), finalization_script=rec(Path(__file__)),
                                    replayed_bone_count=replay['replayed_bone_count'],
                                    maximum_replay_world_matrix_error=replay['maximum_bone_world_matrix_element_error'])
data['pre_save_full_gate_report'] = rec(check_path)
data['head_gaze_relation_preserved_from_v3'] = True
data['review_preferences'].update(near_body_haft_preference_met=checked['review_preferences']['near_body_haft_preference_met'],
                                  measured_minimum_working_haft_gap_m=checked['actual_wooden_shaft_geometry']['minimum_working_octagon_surface_gap_m'])
data['limitations'] = ['ONE static proposal only; author approval and final named-file independent reopening remain separate.',
                       'Near-body criterion uses the minimum actual sampled working-haft gap9.91cm; it does not claim the whole haft nearly touches the outfit.',
                       'LH cloth-only81 garment crossings remain reported/pixel-reviewed; other three combined pairs and all added skin/forearm nesting are zero.',
                       'LH transported-humerus roll reserve is about0.0235 degrees and RH source-relative clavicle delta is near8 degrees; no continuity or future motion is inferred.',
                       'Scalar body params are the pinned v3 seed. V4 requires its explicit waist compensation or exact all-basis replay; d.body alone is insufficient.']
shutil.copyfile(scene, out_scene)
if sha(out_scene) != pins[scene]:
    raise ValueError('Exact native copy mismatch')
out_params.write_text(json.dumps(data, indent=2) + '\n')
summary = {'schema': 'hoplite_r34_initial_fit_summary/2', 'passed': True,
           'scope': 'Selected static v4 exact native copy after full source-initialized pre-save inspection and zero-error65-bone replay. Not active, author approved or installed.',
           'scene': rec(out_scene), 'params': rec(out_params), 'case': rec(H / 'case.json'),
           'source': rec(H.parent / 'dig_r20/out/key/p14.blend'),
           'source_v3': waist['v3_baseline'], 'waist_compensation': data['reproduction_recipe'],
           'builder': rec(Path(__file__)), 'pre_save_full_checks': rec(check_path),
           'native_replay_check': rec(replay_path), 'physical_guard_passed': checked['new_stricter_guard_passed'],
           'source_and_contact_rules_passed': checked['unchanged_original_checks_passed_with_explicit_declared_grip_and_prospective_task_rules'],
           'geometry_failures': checked['additional_geometry_failures'],
           'review_preferences': data['review_preferences'], 'knees_deg': data['knees_deg'],
           'limits': data['limitations'], 'author_approved': False, 'installed': False, 'active_registry_changed': False}
out_summary.write_text(json.dumps(summary, indent=2) + '\n')
for p, digest in pins.items():
    if sha(p) != digest:
        raise ValueError('Frozen input changed during v4 finalization')
print(json.dumps({'scene': rec(out_scene), 'params': rec(out_params), 'summary': rec(out_summary)}))
