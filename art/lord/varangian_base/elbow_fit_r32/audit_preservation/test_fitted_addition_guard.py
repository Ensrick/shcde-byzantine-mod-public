"""Controlled fitted-patch fixtures only; no Blender or aesthetic verdict."""
import copy
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import elbow_guard as eg
import addition_guard as sg
import fitted_addition_guard as fg
import radial_profile as rp

HERE = Path(__file__).resolve().parent
BASE = Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/baseline_v1')
RECEIPT = 'c1f240bd626f9bcb54376beb595bab3b25640e3723dda451fdacdbbc1a95bda5'
DONOR = Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/donor_fit/patch_plan_v3/patch_plan.json')
EXTERNAL = Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/audit_preservation/FITTED_ADDITION_GUARD_PROBES.json')


def main():
    baseline = eg.load_baseline(BASE, RECEIPT)
    profile = json.loads((HERE/'RADIAL_PROFILE.json').read_text())
    donor = json.loads(DONOR.read_text())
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
        results.append(dict(name=name, expected=expected, observed=observed, passed=passed, detail=detail))
        print(('PASS ' if passed else 'FAIL ') + name + ': ' + observed, flush=True)

    plan = fg.make_plan(donor, str(DONOR) + ' SHA256 ' + eg.file_sha(DONOR), baseline, profile)
    first = sorted(fg.ADDITIONS)[0]
    signature = copy.deepcopy(baseline['signature'])
    objects = copy.deepcopy(baseline['capture']['objects'])
    supplement = copy.deepcopy(baseline['supplemental'])
    for name, row in plan['objects'].items():
        signature['meshes'][name] = fg.derive_signature(row, baseline, profile)
        signature['bindings'][name] = fg.derive_binding(row, baseline)
        objects[name] = fg._expected_object(name, row, baseline, profile)
        supplement['surface_layout'][row['mesh_name']] = fg.derive_surface_layout(row, baseline)
    probe('actual_v3_all617_once_cast_coordinates_source_prescribed', False,
          lambda: fg.check_plan(plan, eg.digest(plan), baseline, profile))
    probe('controlled_fitted_signature_raw_snapshots_and_layouts', False, lambda: (
        fg.check_signature(signature, plan, baseline, profile),
        fg.check_objects(objects, plan, baseline, profile),
        fg.check_supplemental(supplement, baseline['rig_rest'], plan, baseline)))

    def profile_fault(field, value):
        altered = copy.deepcopy(profile)
        altered[field] = value
        return rp.validate_profile(altered, baseline)
    probe('factor_change', True, lambda: profile_fault('radial_factor', .71))
    probe('binding_transform_shortcut', True, lambda: profile_fault('coordinates', 'source binding transformed co'))
    probe('tail_centerline_shortcut', True, lambda: profile_fault('endpoints', 'bone head to tail'))
    probe('branch_tie_or_clamped_projection_change', True, lambda: profile_fault('branch', 'nearest finite segment, tie upper'))

    def donor_fault(field, change):
        altered = copy.deepcopy(donor)
        change(altered['patches'][first][field])
        return fg.make_plan(altered, 'CONTROLLED DONOR FAULT', baseline, profile)
    probe('donor_desired_coordinate_authority', True, lambda: donor_fault(
        'expected_co', lambda x: x[0].__setitem__(0, x[0][0] + .003)))
    probe('donor_wrong_branch', True, lambda: donor_fault(
        'fitting_rule', lambda x: x['part_by_vertex'].__setitem__(0, 1-x['part_by_vertex'][0])))
    probe('donor_source_UV_change', True, lambda: donor_fault(
        'expected_uv', lambda x: x[0][0].__setitem__(0, .123)))
    probe('donor_source_skin_change', True, lambda: donor_fault(
        'expected_weights', lambda x: x[0].__setitem__(next(iter(x[0])), .5)))

    def plan_fault():
        altered = copy.deepcopy(plan)
        altered['objects'][first]['expected_state']['co'][0][0] += .003
        return fg.check_plan(altered, eg.digest(altered), baseline, profile)
    probe('plan_candidate_desired_co_cannot_override_profile', True, plan_fault)

    def object_fault(name, change):
        altered = copy.deepcopy(objects)
        change(altered[name])
        return fg.check_objects(altered, plan, baseline, profile)
    probe('new_patch_additional_shrink', True, lambda: object_fault(first,
        lambda x: x['state']['co'][0].__setitem__(0, x['state']['co'][0][0]*.9)))
    probe('new_patch_axial_shift', True, lambda: object_fault(first,
        lambda x: x['state']['co'][0].__setitem__(0, x['state']['co'][0][0]+.003)))
    probe('new_patch_source_ID_change', True, lambda: object_fault(first,
        lambda x: x['source_id_attributes'][fg.VERTEX_ATTRIBUTE].__setitem__(0, 1)))
    probe('new_patch_face_mapping_change', True, lambda: object_fault(first,
        lambda x: x['state']['faces'][0].reverse()))
    probe('original_waist_raw_shrink', True, lambda: object_fault('Lord_R14_Belt',
        lambda x: x['state']['co'][0].__setitem__(0, x['state']['co'][0][0]+.003)))
    probe('original_closed_hand_change', True, lambda: object_fault('Lord_R30_Original_Closed_Hands',
        lambda x: x['state']['co'][0].__setitem__(0, x['state']['co'][0][0]+.003)))

    def signature_fault(category, name, change):
        altered = copy.deepcopy(signature)
        change(altered[category][name])
        return fg.check_signature(altered, plan, baseline, profile)
    probe('new_patch_detached_binding', True, lambda: signature_fault('bindings', first,
        lambda x: x.__setitem__('parent', None)))
    probe('new_patch_DQS_disabled', True, lambda: signature_fault('bindings', first,
        lambda x: x['modifiers'][0].__setitem__('preserve_volume', False)))
    probe('new_patch_boolean_numeric_one', True, lambda: signature_fault('bindings', first,
        lambda x: x['modifiers'][0].__setitem__('preserve_volume', 1)))
    def third_object():
        altered = copy.deepcopy(signature)
        altered['meshes']['Unauthorized_Third_Patch'] = copy.deepcopy(altered['meshes'][first])
        return fg.check_signature(altered, plan, baseline, profile)
    probe('whole_third_object_addition', True, third_object)
    def curve_fault():
        altered = copy.deepcopy(signature)
        altered['actions'][next(iter(altered['actions']))] = 'CONTROLLED_CHANGED_CURVE'
        return fg.check_signature(altered, plan, baseline, profile)
    probe('original_rig_action_curve', True, curve_fault)

    with np.load(BASE/'motion.npz') as source:
        arrays = {key: source[key] for key in source.files}
    source_key = 'world_' + str(baseline['capture']['objects'][fg.SOURCE_OBJECT]['index'])
    # Intentionally distinct fitted fixture arrays exercise coverage only. They
    # are not claimed to be evaluated native DQS results or visually accepted.
    additions = {name: arrays[source_key][:, row['source_vertex_ids'], :].copy() + .01
                 for name, row in plan['objects'].items()}
    probe('original241_exact_and_fitted_coverage_without_source_equality_claim', False,
          lambda: fg.check_motion(arrays, plan, baseline, additions))
    def motion_fault(key):
        altered = dict(arrays)
        altered[key] = arrays[key].copy()
        altered[key][121, 0, 0] += .003
        return fg.check_motion(altered, plan, baseline, additions)
    probe('hidden_original_arm_halftime_motion', True, lambda: motion_fault(source_key))
    waist_key = 'world_' + str(baseline['capture']['objects']['Lord_R14_Belt']['index'])
    probe('original_waist_halftime_motion', True, lambda: motion_fault(waist_key))
    probe('missing_new_patch_phase', True, lambda: fg.check_motion(arrays, plan, baseline,
        dict(additions, **{first: additions[first][::2]})))
    def nonfinite():
        altered = dict(additions)
        altered[first] = additions[first].copy()
        altered[first][121, 0, 0] = np.nan
        return fg.check_motion(arrays, plan, baseline, altered)
    probe('new_patch_nonfinite_native_array', True, nonfinite)
    unchanged = all(eg.file_sha(BASE/name) == sha for name, sha in baseline['receipt']['files'].items())
    eg.require(unchanged, 'Frozen baseline bytes changed')
    failures = [row['name'] for row in results if not row['passed']]
    report = {'status': 'PASS CONTROLLED FITTED ADDITION PROBES' if not failures else 'FAIL CONTROLLED FITTED ADDITION PROBES',
        'baseline_receipt_sha256': RECEIPT, 'baseline_files_unchanged': unchanged,
        'source_sha256': fg.SOURCE_SHA, 'donor_plan_sha256': eg.file_sha(DONOR),
        'radial_profile_sha256': eg.file_sha(HERE/'RADIAL_PROFILE.json'),
        'radial_helper_sha256': eg.file_sha(HERE/'radial_profile.py'),
        'guard_sha256': eg.file_sha(HERE/'fitted_addition_guard.py'), 'test_recipe_sha256': eg.file_sha(__file__),
        'controlled_plan_digest': eg.digest(plan), 'probe_count': len(results),
        'passed': sum(row['passed'] for row in results), 'failed_probe_names': failures, 'results': results,
        'patches': {name: {'vertices': len(row['source_vertex_ids']), 'faces': len(row['source_face_ids']),
                          'max_cast_axial_error_m': rp.derive(row, baseline, profile)['max_float32_axial_projection_error_m']}
                    for name, row in plan['objects'].items()},
        'native_saves': 0, 'Blender_processes_started': 0,
        'limits': ['Pure JSON/NumPy source-derived fixtures only; no native or visual fit acceptance.',
                   'Every original sixteen trajectory is held, including hidden original arm.',
                   'New patch world arrays certify finite fixed vertex coverage at 241 phases only; source-motion equality is not claimed.',
                   'Exact prescribed raw co, original UV/skin/groups/rig/actions/bindings and full modifier RNA establish the declared deformation prescription separately.',
                   'Donor axial scalar diagnostics are compared at native float32 precision; final prescribed coordinates remain exact once-cast equality.']}
    text = json.dumps(report, indent=2, allow_nan=False) + '\n'
    (HERE/'FITTED_ADDITION_GUARD_PROBES.json').write_text(text, encoding='utf-8')
    EXTERNAL.parent.mkdir(parents=True, exist_ok=True)
    EXTERNAL.write_text(text, encoding='utf-8')
    print(json.dumps({'status': report['status'], 'probes': len(results), 'failed': failures}), flush=True)
    return int(bool(failures))


if __name__ == '__main__':
    raise SystemExit(main())
