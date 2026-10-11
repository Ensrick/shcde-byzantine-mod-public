"""Bounded source-derived addition fixtures; no Blender, native saves, or fit claim."""
import argparse
import copy
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import elbow_guard as eg
import addition_guard as ag

BASE = Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/baseline_v1')
RECEIPT = 'c1f240bd626f9bcb54376beb595bab3b25640e3723dda451fdacdbbc1a95bda5'
DONOR = Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/donor_fit/patch_plan_v2/patch_plan.json')
EXTERNAL = Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/audit_preservation/ADDITION_GUARD_PROBES.json')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--donor', type=Path, default=DONOR)
    parser.add_argument('--report', type=Path, default=Path(__file__).with_name('ADDITION_GUARD_PROBES.json'))
    parser.add_argument('--mirror', type=Path, default=EXTERNAL)
    args = parser.parse_args()
    baseline = eg.load_baseline(BASE, RECEIPT)
    donor = json.loads(args.donor.read_text())
    plan = ag.make_plan(donor, str(args.donor) + ' SHA256 ' + eg.file_sha(args.donor), baseline)
    plan_digest = eg.digest(plan)
    results = []

    def probe(name, reject, function):
        try:
            function()
        except eg.PreservationViolation as error:
            observed, detail = 'REJECTED', str(error)
        except Exception as error:
            observed, detail = 'UNEXPECTED_ERROR', type(error).__name__ + ': ' + str(error)
        else:
            observed, detail = 'ACCEPTED', None
        expected = 'REJECTED' if reject else 'ACCEPTED'
        passed = observed == expected
        results.append({'name': name, 'expected': expected, 'observed': observed,
                        'passed': passed, 'detail': detail})
        print(('PASS ' if passed else 'FAIL ') + name + ': ' + observed, flush=True)

    sig = copy.deepcopy(baseline['signature'])
    objects = copy.deepcopy(baseline['capture']['objects'])
    supplement = copy.deepcopy(baseline['supplemental'])
    for name, row in plan['objects'].items():
        sig['meshes'][name] = ag.derive_signature(row, baseline)
        sig['bindings'][name] = ag.derive_binding(row, baseline)
        objects[name] = ag._expected_object(name, row, baseline)
        supplement['surface_layout'][row['mesh_name']] = ag.derive_surface_layout(row, baseline)
    first = sorted(ag.ADDITIONS)[0]
    first_mesh = plan['objects'][first]['mesh_name']
    probe('source_weight_hash_reproduced_with_native_entry_order', False,
          lambda: eg.require(ag._weights_hash(baseline['capture']['objects'][ag.SOURCE_OBJECT]['state'])
                             == baseline['signature']['meshes'][ag.SOURCE_OBJECT]['weights'],
                             'Independent source weights hash mismatch'))
    probe('independently_derived_two_patch_plan', False, lambda: ag.check_plan(plan, plan_digest, baseline))
    probe('fake_source_derived_signature_and_raw_additions', False, lambda: (
        ag.check_signature(sig, plan, baseline), ag.check_objects(objects, plan, baseline)))
    probe('source_controlled_two_new_mesh_layouts', False, lambda: ag.check_supplemental(
        supplement, baseline['rig_rest'], plan, baseline))

    def object_fault(change):
        fixture = copy.deepcopy(objects)
        change(fixture)
        return ag.check_objects(fixture, plan, baseline)

    def signature_fault(change):
        fixture = copy.deepcopy(sig)
        change(fixture)
        return ag.check_signature(fixture, plan, baseline)

    def plan_fault(change):
        fixture = copy.deepcopy(plan)
        change(fixture)
        # Matching fixture digest tests source derivation, not merely freshness.
        return ag.check_plan(fixture, eg.digest(fixture), baseline)

    def move(x, name):
        x[name]['state']['co'][0][0] += .003

    probe('new_patch_coordinate_deform', True, lambda: object_fault(lambda x: move(x, first)))
    probe('new_patch_skin_change', True, lambda: object_fault(
        lambda x: x[first]['state']['weights'][0].__setitem__(next(iter(x[first]['state']['weights'][0])), .5)))
    probe('new_patch_UV_change', True, lambda: object_fault(
        lambda x: x[first]['state']['uv'][0][0].__setitem__(0, .123)))
    probe('new_patch_vertex_source_ID_change', True, lambda: object_fault(
        lambda x: x[first]['source_id_attributes'][ag.VERTEX_ATTRIBUTE].__setitem__(0, 1)))
    probe('new_patch_face_source_ID_change', True, lambda: object_fault(
        lambda x: x[first]['source_id_attributes'][ag.FACE_ATTRIBUTE].__setitem__(0, 1)))
    probe('new_patch_face_mapping_winding_change', True, lambda: object_fault(
        lambda x: x[first]['state']['faces'][0].reverse()))
    probe('new_patch_material_change', True, lambda: object_fault(
        lambda x: x[first]['state']['materials'].__setitem__(0, 'MI_Peasant')))
    probe('new_patch_material_face_slot_change', True, lambda: object_fault(
        lambda x: x[first]['face_material_indices'].__setitem__(0, 1)))
    probe('new_patch_visibility_flag_change', True, lambda: signature_fault(
        lambda x: x['bindings'][first].__setitem__('hidden', True)))
    probe('third_object_addition', True, lambda: signature_fault(
        lambda x: x['meshes'].__setitem__('Unauthorized_Third_Patch', copy.deepcopy(x['meshes'][first]))))
    probe('new_patch_detached_binding', True, lambda: signature_fault(
        lambda x: x['bindings'][first].__setitem__('parent', None)))
    probe('new_patch_DQS_disabled', True, lambda: signature_fault(
        lambda x: x['bindings'][first]['modifiers'][0].__setitem__('preserve_volume', False)))
    probe('new_patch_boolean_numeric_one', True, lambda: signature_fault(
        lambda x: x['bindings'][first]['modifiers'][0].__setitem__('preserve_volume', 1)))
    probe('original_waist_changed', True, lambda: object_fault(lambda x: move(x, 'Lord_R14_Belt')))
    probe('original_closed_hand_changed', True, lambda: object_fault(lambda x: move(x, 'Lord_R30_Original_Closed_Hands')))
    action = next(iter(sig['actions']))
    probe('original_rig_action_curve_changed', True, lambda: signature_fault(
        lambda x: x['actions'].__setitem__(action, 'CONTROLLED_CHANGED_SOURCE_CURVE')))
    probe('candidate_desired_coordinate_not_source_authority', True, lambda: plan_fault(
        lambda x: x['objects'][first]['expected_state']['co'][0].__setitem__(0, .123)))
    probe('candidate_desired_mesh_hash_not_source_authority', True, lambda: plan_fault(
        lambda x: x['objects'][first]['expected_signature'].__setitem__('co', 'fake_hash')))

    def supplemental_fault(change):
        fixture = copy.deepcopy(supplement)
        change(fixture)
        return ag.check_supplemental(fixture, baseline['rig_rest'], plan, baseline)
    probe('new_surface_UV_layer_name_changed', True, lambda: supplemental_fault(
        lambda x: x['surface_layout'][first_mesh]['uv_names'].__setitem__(0, 'wrong_layer')))
    probe('new_surface_extra_edge_or_edge_hash_changed', True, lambda: supplemental_fault(
        lambda x: x['surface_layout'][first_mesh].__setitem__('edge_indices', 'wrong_edge_hash')))

    # Pure RNA fixture exercises addition policy; root's source-first serializer
    # and native Armature.vertex_group probe remain the actual metadata evidence.
    source_modifiers = {name: copy.deepcopy(row['modifiers']) for name, row in baseline['signature']['bindings'].items()}
    new_modifiers = copy.deepcopy(source_modifiers)
    for name in ag.ADDITIONS:
        new_modifiers[name] = copy.deepcopy(source_modifiers[ag.SOURCE_OBJECT])
    probe('fake_modifier_source_clone_policy', False, lambda: ag.check_modifiers(new_modifiers, source_modifiers, plan))
    def modifier_fault():
        fixture = copy.deepcopy(new_modifiers)
        fixture[first][0]['preserve_volume'] = False
        return ag.check_modifiers(fixture, source_modifiers, plan)
    probe('new_patch_modifier_controls_differ_from_source', True, modifier_fault)

    with np.load(BASE/'motion.npz') as source:
        arrays = {name: source[name] for name in source.files}
    arm = arrays['world_' + str(baseline['capture']['objects'][ag.SOURCE_OBJECT]['index'])]
    additions = {name: arm[:, row['source_vertex_ids'], :].copy() for name, row in plan['objects'].items()}
    probe('full241_phase_source_subset_fixture_motion', False, lambda: ag.check_motion(arrays, plan, baseline, additions))
    def patch_motion_fault():
        fixture = dict(additions)
        fixture[first] = additions[first].copy()
        fixture[first][121, 0, 0] += .003
        return ag.check_motion(arrays, plan, baseline, fixture)
    probe('new_patch_native_trajectory_swelling_at300_5', True, patch_motion_fault)
    def hidden_motion_fault():
        key = 'world_' + str(baseline['capture']['objects'][ag.SOURCE_OBJECT]['index'])
        fixture = dict(arrays)
        fixture[key] = arrays[key].copy()
        fixture[key][121, 0, 0] += .003
        return ag.check_motion(fixture, plan, baseline, additions)
    probe('existing_hidden_arm_motion_is_not_exempt', True, hidden_motion_fault)
    probe('sparse_phase_coverage', True, lambda: ag.check_motion(dict(arrays, frames=arrays['frames'][::2]), plan, baseline, additions))
    failures = [row['name'] for row in results if not row['passed']]
    unchanged = all(eg.file_sha(BASE/name) == expected for name, expected in baseline['receipt']['files'].items())
    eg.require(unchanged, 'Immutable baseline bytes changed during pure probes')
    report = {'status': 'PASS CONTROLLED ADDITION PROBES' if not failures else 'FAIL CONTROLLED ADDITION PROBES',
              'baseline_receipt_sha256': RECEIPT, 'baseline_files_unchanged': unchanged,
              'source_sha256': ag.SOURCE_SHA, 'donor_plan': str(args.donor),
              'donor_plan_sha256': eg.file_sha(args.donor), 'controlled_plan_digest': plan_digest,
              'guard_sha256': eg.file_sha(Path(__file__).with_name('addition_guard.py')),
              'test_recipe_sha256': eg.file_sha(__file__),
              'runtime': {'python': sys.version.split()[0], 'numpy': np.__version__},
              'probe_count': len(results), 'passed': sum(r['passed'] for r in results),
              'failed_probe_names': failures, 'results': results,
              'patches': {name: {'vertices': len(row['source_vertex_ids']), 'faces': len(row['source_face_ids']),
                                 'edges': len(ag.derive_edges(row, baseline))} for name, row in plan['objects'].items()},
              'native_saves': 0, 'Blender_processes_started': 0,
              'limits': ['All positives are controlled source-derived JSON/NumPy fixtures, not actual new-patch native or appearance passes.',
                         'No existing R31 edit mask is used; hidden source arm is compared at all241 phases.',
                         'Patch arrays are baseline source-vertex subsets; native DQS equivalence must pass the saved candidate audit.',
                         'Full writable modifier RNA source-first capture/negative probe remains separate native evidence.',
                         'No seam/contact/naturalness/author acceptance claim; injected3mm faults are not new acceptance tolerances.']}
    text = json.dumps(report, indent=2, allow_nan=False) + '\n'
    args.report.write_text(text, encoding='utf-8')
    args.mirror.parent.mkdir(parents=True, exist_ok=True)
    args.mirror.write_text(text, encoding='utf-8')
    print(json.dumps({'status': report['status'], 'probes': len(results), 'failed': failures}), flush=True)
    return int(bool(failures))


if __name__ == '__main__':
    raise SystemExit(main())
