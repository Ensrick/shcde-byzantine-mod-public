"""Controlled pure-data R32 preservation probes; no Blender/native mutation.

All fixtures derive from the one frozen R31 capture. A fake two-flag fixture
tests contract plumbing only; it does not simulate DQS or certify elbow fit.
"""
import argparse
import copy
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import elbow_guard as geometry
import modifier_guard as modifier

BASELINE = Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/baseline_v1')
RECEIPT_SHA = 'c1f240bd626f9bcb54376beb595bab3b25640e3723dda451fdacdbbc1a95bda5'
EXTERNAL_REPORT = Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/audit_preservation/PURE_GUARD_PROBES.json')
HANDS = 'Lord_R30_Original_Closed_Hands'
ARM_RIG = 'Lord_R26_Original_Quaternius_Arm_Rig'
LOWER_L = 'Lord_R30_Scale_lower_l'
HALF_PHASE = 121  # 300.5, an established between-integer sample.
FAULT_DELTA = .003  # Controlled injected defect, never an acceptance tolerance.


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--baseline', type=Path, default=BASELINE)
    parser.add_argument('--receipt-sha', default=RECEIPT_SHA)
    parser.add_argument('--report', type=Path, default=Path(__file__).with_name('PURE_GUARD_PROBES.json'))
    parser.add_argument('--mirror', type=Path, default=EXTERNAL_REPORT)
    args = parser.parse_args()
    baseline = geometry.load_baseline(args.baseline, args.receipt_sha)
    results = []

    def probe(name, expected, operation):
        try:
            detail = operation()
        except geometry.PreservationViolation as error:
            observed, detail = 'REJECTED', str(error)
        except Exception as error:
            observed, detail = 'UNEXPECTED_ERROR', type(error).__name__ + ': ' + str(error)
        else:
            observed = 'ACCEPTED'
        passed = observed == expected
        results.append({'name': name, 'expected': expected, 'observed': observed,
                        'passed': passed, 'detail': detail})
        print(('PASS' if passed else 'FAIL') + ' ' + name + ': ' + observed, flush=True)

    objects = baseline['capture']['objects']
    signature = baseline['signature']
    fake_modifier_plan = modifier.make_plan(baseline, 'CONTROLLED_FIXTURE_ONLY; not native fit evidence')
    modifier_digest = geometry.digest(fake_modifier_plan)
    fake_signature = copy.deepcopy(signature)
    fake_objects = copy.deepcopy(objects)
    masks = {}
    for name, row in fake_modifier_plan['objects'].items():
        index = row['modifier_index']
        fake_signature['bindings'][name]['modifiers'][index]['preserve_volume'] = True
        fake_objects[name]['modifiers'][index]['preserve_volume'] = True
        count = len(objects[name]['state']['co'])
        mixed = row['mixed_influence_vertex_ids']
        pure = [i for i in range(count) if i not in mixed]
        masks[name] = {'mixed_count': len(mixed), 'pure_count': len(pure),
                       'mixed_ids': mixed, 'pure_ids': pure}

    # A controlled narrow coordinate/skin plan with unchanged source values.
    # No aesthetic target or fitting operation is implied by this positive case.
    selected = masks[LOWER_L]['mixed_ids'][:2]
    state = objects[LOWER_L]['state']
    source_ids = objects[LOWER_L]['source_id_attributes']['R30_original_source_vertex']
    geometry_plan = {'source_sha256': geometry.SOURCE_SHA,
                     'baseline_receipt_sha256': args.receipt_sha,
                     'objects': {LOWER_L: {
                         'allowed_vertex_ids': selected, 'allowed_fields': ['co', 'weights'],
                         'source_vertex_ids': {str(i): source_ids[i]-1 for i in selected},
                         'anatomical_selection_receipt': 'CONTROLLED_SOURCE_ID_FIXTURE_ONLY',
                         'expected_co': {str(i): state['co'][i] for i in selected},
                         'expected_weights': {str(i): state['weights'][i] for i in selected}}}}
    geometry_digest = geometry.digest(geometry_plan)

    def check_geometry(sig=signature, objs=objects):
        plan = geometry.check_plan(geometry_plan, geometry_digest, baseline)
        return {'signature': geometry.check_signature(sig, plan, baseline),
                'objects': geometry.check_objects(objs, plan, baseline),
                'metadata': geometry.check_supplemental(baseline['supplemental'], baseline['rig_rest'], baseline)}

    def check_modifier(sig=fake_signature, objs=fake_objects):
        plan = modifier.check_plan(fake_modifier_plan, modifier_digest, baseline)
        return {'signature': modifier.check_signature(sig, plan, baseline),
                'objects': modifier.check_objects(objs, plan, baseline),
                'metadata': modifier.check_metadata(baseline['supplemental'], baseline['rig_rest'], baseline)}

    probe('source_unchanged_narrow_geometry_contract', 'ACCEPTED', check_geometry)
    probe('fake_exact_two_Boolean_modifier_flags', 'ACCEPTED', check_modifier)

    def changed_objects(operation, use_modifier=False):
        fixture = copy.deepcopy(fake_objects if use_modifier else objects)
        operation(fixture)
        plan = fake_modifier_plan if use_modifier else geometry_plan
        return (modifier.check_objects if use_modifier else geometry.check_objects)(fixture, plan, baseline)

    def changed_signature(operation, use_modifier=False):
        fixture = copy.deepcopy(fake_signature if use_modifier else signature)
        operation(fixture)
        return (modifier.check_signature if use_modifier else geometry.check_signature)(
            fixture, fake_modifier_plan if use_modifier else geometry_plan, baseline)

    def move_vertex(fixtures, name, index=0):
        fixtures[name]['state']['co'][index][0] += FAULT_DELTA

    def alter_skin(fixtures, name):
        row = next(w for w in fixtures[name]['state']['weights'] if w)
        owner = max(row, key=row.get)
        row[owner] *= .5

    probe('waist_raw_shrink', 'REJECTED', lambda: changed_objects(
        lambda x: x['Lord_R14_Belt']['state']['co'][0].__setitem__(2,
            x['Lord_R14_Belt']['state']['co'][0][2]*.9)))

    def global_thigh_cap(fixtures):
        for weights in fixtures['Lord_R12_Articulated_Lamellar_Skirt']['state']['weights']:
            removed = 0.
            for owner in ['thigh_l', 'thigh_r']:
                value = weights.get(owner, 0.)
                weights[owner] = value*.15 if owner in weights else value
                removed += value*.85
            weights['pelvis'] = weights.get('pelvis', 0.) + removed
    probe('waist_global_thigh_signal_cap', 'REJECTED', lambda: changed_objects(global_thigh_cap))
    probe('closed_hand_raw_deform_with_palms_unchanged', 'REJECTED', lambda: changed_objects(
        lambda x: move_vertex(x, HANDS)))
    probe('closed_hand_skin_change_with_original_arm_unchanged', 'REJECTED', lambda: changed_objects(
        lambda x: alter_skin(x, HANDS)))
    probe('source_ID_map_change', 'REJECTED', lambda: changed_objects(
        lambda x: x[LOWER_L]['source_id_attributes']['R30_original_source_vertex'].__setitem__(
            selected[0], x[LOWER_L]['source_id_attributes']['R30_original_source_vertex'][selected[0]]+1)))
    probe('declared_elbow_ID_still_requires_exact_coordinate_recipe', 'REJECTED', lambda: changed_objects(
        lambda x: move_vertex(x, LOWER_L, selected[0])))
    cuff = masks[LOWER_L]['pure_ids'][0]
    probe('off_mask_lower_cuff_raw_change', 'REJECTED', lambda: changed_objects(
        lambda x: move_vertex(x, LOWER_L, cuff)))
    probe('off_mask_lower_cuff_skin_change', 'REJECTED', lambda: changed_objects(
        lambda x: x[LOWER_L]['state']['weights'][cuff].__setitem__('upperarm_l', .2)))
    probe('modifier_contract_rejects_even_mixed_ID_raw_change', 'REJECTED', lambda: changed_objects(
        lambda x: move_vertex(x, LOWER_L, selected[0]), True))
    probe('extra_modifier', 'REJECTED', lambda: changed_signature(
        lambda x: x['bindings'][LOWER_L]['modifiers'].append(
            copy.deepcopy(x['bindings'][LOWER_L]['modifiers'][0])), True))
    probe('whole_arm_rig_binding_change', 'REJECTED', lambda: changed_signature(
        lambda x: x['bindings'][ARM_RIG].__setitem__('parent_bone', 'spine_01')))
    action = next(iter(signature['actions']))
    probe('source_action_curve_signature_change', 'REJECTED', lambda: changed_signature(
        lambda x: x['actions'].__setitem__(action, 'CONTROLLED_CHANGED_CURVE')))

    def rest_tail_probe():
        fixture = copy.deepcopy(baseline['rig_rest'])
        bone = fixture[ARM_RIG]['bones']['upperarm_l']
        head, tail = np.asarray(bone['head_local']), np.asarray(bone['tail_local'])
        bone['tail_local'] = (head + (tail-head)*1.05).tolist()
        bone['length'] *= 1.05
        return geometry.check_supplemental(baseline['supplemental'], fixture, baseline)
    probe('same_axis_rest_tail_arm_stretch', 'REJECTED', rest_tail_probe)

    def changed_modifier_plan(operation):
        fixture = copy.deepcopy(fake_modifier_plan)
        operation(fixture)
        # Fresh matching digest isolates intrinsic type/mask validation from the
        # separately tested after-freeze digest rejection.
        return modifier.check_plan(fixture, geometry.digest(fixture), baseline)
    probe('modifier_plan_numeric_one_is_not_Boolean', 'REJECTED', lambda: changed_modifier_plan(
        lambda x: x['objects'][LOWER_L].__setitem__('candidate_value', 1)))
    probe('modifier_plan_numeric_zero_is_not_Boolean', 'REJECTED', lambda: changed_modifier_plan(
        lambda x: x['objects'][LOWER_L].__setitem__('source_value', 0)))
    probe('modifier_mask_expansion_with_matching_fixture_digest', 'REJECTED', lambda: changed_modifier_plan(
        lambda x: x['objects'][LOWER_L]['mixed_influence_vertex_ids'].append(cuff)))
    probe('modifier_property_target_change', 'REJECTED', lambda: changed_modifier_plan(
        lambda x: x['objects'][LOWER_L].__setitem__('native_property', 'use_vertex_groups')))
    probe('captured_modifier_numeric_one_signature', 'REJECTED', lambda: changed_signature(
        lambda x: x['bindings'][LOWER_L]['modifiers'][0].__setitem__('preserve_volume', 1), True))
    probe('captured_modifier_numeric_one_object', 'REJECTED', lambda: changed_objects(
        lambda x: x[LOWER_L]['modifiers'][0].__setitem__('preserve_volume', 1), True))

    with np.load(baseline['folder']/'motion.npz') as source:
        arrays = {name: source[name] for name in source.files}
    probe('unchanged_source_full_241_phase_motion', 'ACCEPTED', lambda: geometry.check_motion(
        arrays, geometry_plan, baseline))
    probe('fake_modifier_flags_source_motion_is_control_fixture_only', 'ACCEPTED', lambda: modifier.check_native_motion(
        arrays, fake_modifier_plan, baseline))

    def changed_motion(key, coordinate, use_modifier=False):
        fixture = dict(arrays)
        fixture[key] = arrays[key].copy()
        fixture[key][coordinate] += FAULT_DELTA
        return (modifier.check_native_motion if use_modifier else geometry.check_motion)(
            fixture, fake_modifier_plan if use_modifier else geometry_plan, baseline)

    for name in sorted(geometry.WAIST):
        key = 'world_' + str(objects[name]['index'])
        probe('complete_R31_waist_half_phase_drift_' + name, 'REJECTED',
              lambda key=key: changed_motion(key, (HALF_PHASE, 0, 0), True))
    probe('closed_hand_half_phase_motion_change', 'REJECTED', lambda: changed_motion(
        'world_' + str(objects[HANDS]['index']), (HALF_PHASE, 0, 0), True))
    probe('pure_lower_cuff_half_phase_motion_change', 'REJECTED', lambda: changed_motion(
        'world_' + str(objects[LOWER_L]['index']), (HALF_PHASE, cuff, 0), True))
    probe('palm_half_phase_drift', 'REJECTED', lambda: changed_motion('palms', (HALF_PHASE, 0, 0, 3), True))
    probe('mace_half_phase_drift', 'REJECTED', lambda: changed_motion('mace', (HALF_PHASE, 0, 3), True))
    probe('evaluated_arm_chain_stretch', 'REJECTED', lambda: changed_motion(
        'chain_bone_tails', (HALF_PHASE, 0, 0, 0), True))
    probe('sparse_integer_phase_coverage', 'REJECTED', lambda: modifier.check_native_motion(
        dict(arrays, frames=arrays['frames'][::2]), fake_modifier_plan, baseline))

    required_modifier_fields = {'vertex_group', 'invert_vertex_group', 'use_vertex_groups',
                                'use_bone_envelopes', 'use_multi_modifier'}
    missing_fields = {name: sorted(required_modifier_fields - set(objects[name]['modifiers'][0]))
                      for name in sorted(modifier.LOWER)}
    missing_fields = {name: fields for name, fields in missing_fields.items() if fields}
    failures = [row['name'] for row in results if not row['passed']]
    report = {'status': 'PASS CONTROLLED PURE-DATA PROBES' if not failures else 'FAIL CONTROLLED PURE-DATA PROBES',
              'source_sha256': geometry.SOURCE_SHA, 'baseline_folder': str(baseline['folder']),
              'baseline_receipt_sha256': baseline['receipt_sha256'],
              'runtime': {'python': sys.version.split()[0], 'numpy': np.__version__},
              'guard_sha256': {name: geometry.file_sha(Path(__file__).with_name(name))
                               for name in ['elbow_guard.py', 'modifier_guard.py']},
              'test_recipe_sha256': geometry.file_sha(__file__),
              'baseline_file_hashes_after': {name: geometry.file_sha(baseline['folder']/name)
                                            for name in baseline['receipt']['files']},
              'baseline_files_unchanged': all(geometry.file_sha(baseline['folder']/name) == expected
                                             for name, expected in baseline['receipt']['files'].items()),
              'native_saves': 0, 'Blender_processes_started': 0,
              'fixture_scope': 'Copied actual frozen dictionaries/arrays; narrow unchanged source-ID geometry plan and fake exact two Boolean flags only.',
              'mixed_pure_masks': masks, 'half_phase_frame': float(arrays['frames'][HALF_PHASE]),
              'controlled_fault_delta_m_or_matrix': FAULT_DELTA,
              'probe_count': len(results), 'passed': sum(row['passed'] for row in results),
              'failed_probe_names': failures, 'results': results,
              'modifier_capture_coverage_gap': missing_fields,
              'modifier_capture_coverage_gap_status': 'KNOWN INHERITED BASELINE OMISSION. Closure requires the root-owned independently frozen source-first full writable modifier RNA comparison and actual vertex_group negative probe; that native supplementary path is outside this pure harness.',
              'limits': ['Pure fixtures test guard rejection and identity handling only.',
                         'No actual DQS evaluation, seam/clearance/appearance pass, or author acceptance is claimed.',
                         'The DQS native trial was rejected visually; unchanged-source fake modifier motion is not native candidate proof.',
                         'Existing inherited preservation bounds are retained; injected deltas are defects, not new aesthetic tolerances.',
                         'Uncaptured modifier properties require separate root-owned metadata evidence; these tests cannot infer their native values.',
                         'Native raw-control finger/location/scale probes require the independent native source guard and are outside this pure harness.']}
    if not report['baseline_files_unchanged']:
        raise RuntimeError('Immutable baseline hashes changed')
    text = json.dumps(report, indent=2, allow_nan=False) + '\n'
    args.report.write_text(text, encoding='utf-8')
    args.mirror.parent.mkdir(parents=True, exist_ok=True)
    args.mirror.write_text(text, encoding='utf-8')
    print(json.dumps({'status': report['status'], 'probes': len(results), 'failed': failures,
                      'modifier_capture_coverage_gap': missing_fields, 'report': str(args.report),
                      'mirror': str(args.mirror)}), flush=True)
    return 1 if failures else 0


if __name__ == '__main__':
    raise SystemExit(main())
