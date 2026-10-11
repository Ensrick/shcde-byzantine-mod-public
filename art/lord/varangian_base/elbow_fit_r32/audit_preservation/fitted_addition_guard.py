"""Prescribed radial fit of two new patches; all existing R31 data stay exact.

This separate mode uses the frozen raw-coordinate/head-landmark recipe. It does
not apply the source binding as a geometry transform, and does not claim that
the fitted patch's evaluated motion equals the unfitted source arm.
"""
import copy

import addition_guard as source_guard
import radial_profile
from elbow_guard import canonical, digest, exact, require, check_motion as original_motion

SOURCE_SHA = source_guard.SOURCE_SHA
SOURCE_OBJECT = source_guard.SOURCE_OBJECT
ADDITIONS = source_guard.ADDITIONS
PATCH_COUNTS = source_guard.PATCH_COUNTS
ROW_FIELDS = source_guard.ROW_FIELDS
SOURCE_ID_CONVENTION = source_guard.SOURCE_ID_CONVENTION
VERTEX_ATTRIBUTE = source_guard.VERTEX_ATTRIBUTE
FACE_ATTRIBUTE = source_guard.FACE_ATTRIBUTE
MATERIAL = source_guard.MATERIAL


def _recipe(row, baseline, profile):
    radial_profile.validate_profile(profile, baseline)
    source_guard._selection(row, baseline)
    recipe = radial_profile.derive(row, baseline, profile)
    source = source_guard.derive_state(row, baseline)['co']
    require(exact(recipe['source_co'], source), 'Radial recipe used a different raw original source')
    require(len(recipe['expected_co']) == len(source), 'Radial recipe changed source coverage')
    return recipe


def derive_state(row, baseline, profile):
    state = source_guard.derive_state(row, baseline)
    state['co'] = copy.deepcopy(_recipe(row, baseline, profile)['expected_co'])
    return state


def derive_signature(row, baseline, profile):
    signature = source_guard.derive_signature(row, baseline)
    signature['co'] = source_guard._hash(
        (v for co in _recipe(row, baseline, profile)['expected_co'] for v in co), 'f')
    return signature


derive_binding = source_guard.derive_binding
derive_edges = source_guard.derive_edges
derive_surface_layout = source_guard.derive_surface_layout
check_supplemental = source_guard.check_supplemental
check_modifiers = source_guard.check_modifiers


def make_plan(donor, donor_receipt, baseline, profile):
    """Convert v3 donor claims; desired candidate co never define authority."""
    radial_profile.validate_profile(profile, baseline)
    require(type(donor) is dict and set(donor) == {
        'status', 'source_sha256', 'baseline', 'patches', 'existing_objects_all_exact', 'scope'},
        'Unexpected fitted donor root schema')
    require(set(donor['patches']) == ADDITIONS, 'Exactly two fitted elbow patches are permitted')
    source_donor = copy.deepcopy(donor)
    v2_fields = {'mesh_name', 'source_object', 'source_vertex_ids', 'source_face_ids',
                 'source_edge_ids', 'expected_edges', 'expected_co', 'expected_faces',
                 'expected_uv', 'expected_weights', 'expected_groups', 'expected_materials',
                 'expected_material_indices', 'expected_modifiers', 'expected_binding',
                 'attribute_vertex', 'attribute_face', 'attributes_convention', 'anatomical_selection'}
    rule_fields = {'kind', 'factor', 'rest_shoulder', 'rest_elbow', 'rest_wrist',
                   'part_by_vertex', 'centerline_by_vertex', 'axis_by_vertex',
                   'axial_coordinate_by_vertex', 'maximum_displacement_m',
                   'axial_dimensions_preserved', 'note'}
    for name in sorted(ADDITIONS):
        claims = donor['patches'][name]
        require(set(claims) == v2_fields | {'source_co', 'fitting_rule'},
                (name, 'Expected exact v3 fitted donor schema'))
        row = {'mesh_name': claims['mesh_name'], 'source_object': claims['source_object'],
               'source_vertex_ids': claims['source_vertex_ids'],
               'source_face_ids': claims['source_face_ids'],
               'materials': claims['expected_materials'],
               'face_material_indices': claims['expected_material_indices']}
        source_guard._selection(row, baseline, name)
        recipe = _recipe(row, baseline, profile)
        require(exact(claims['source_co'], recipe['source_co'])
                and exact(claims['expected_co'], recipe['expected_co']),
                (name, 'Fitted coordinates are not the independent frozen source prescription'))
        rule = claims['fitting_rule']
        require(type(rule) is dict and set(rule) == rule_fields,
                (name, 'Unknown/missing radial fitting rule fields'))
        require(rule['kind'] == 'piecewise_bone_centerline_radial_inset'
                and exact(rule['factor'], .72) and rule['axial_dimensions_preserved'] is True
                and type(rule['note']) is str and rule['note'],
                (name, 'Wrong radial operation/factor or missing declared source fit evidence'))
        for claim, derived in [('rest_shoulder', 'rest_shoulder'), ('rest_elbow', 'rest_elbow'),
                               ('rest_wrist', 'rest_wrist'), ('part_by_vertex', 'part_by_vertex'),
                               ('centerline_by_vertex', 'centers'), ('axis_by_vertex', 'axes'),
                               ]:
            require(exact(rule[claim], recipe[derived]),
                    (name, claim, 'Donor radial rule is not source-derived'))
        # Scalar dot/reduction pathways differ by at most machine rounding in
        # the selected donor's diagnostic axial rows. Compare native-f32 values;
        # exact once-cast expected_co remains the geometric authority above.
        import numpy as np
        require(exact(np.asarray(rule['axial_coordinate_by_vertex'], dtype=np.float32).tolist(),
                      np.asarray(recipe['axial'], dtype=np.float32).tolist()),
                (name, 'Donor axial diagnostic differs at native coordinate precision'))
        require(exact(rule['maximum_displacement_m'], recipe['maximum_displacement_m']),
                (name, 'Invalid source displacement diagnostic'))
        original = source_donor['patches'][name]
        original.pop('source_co')
        original.pop('fitting_rule')
        original['expected_co'] = copy.deepcopy(recipe['source_co'])
    plan = source_guard.make_plan(source_donor, donor_receipt, baseline)
    for row in plan['objects'].values():
        row['expected_state'] = derive_state(row, baseline, profile)
        row['expected_signature'] = derive_signature(row, baseline, profile)
    return check_plan(plan, digest(plan), baseline, profile)


def check_plan(plan, independently_frozen_digest, baseline, profile):
    radial_profile.validate_profile(profile, baseline)
    plan = canonical(plan)
    require(digest(plan) == independently_frozen_digest, 'Fitted patch recipe changed after root freeze')
    require(set(plan) == {'source_sha256', 'baseline_receipt_sha256', 'objects'}
            and set(plan['objects']) == ADDITIONS, 'Unknown fitted addition-plan scope')
    source_plan = copy.deepcopy(plan)
    for name, row in plan['objects'].items():
        require(set(row) == ROW_FIELDS, (name, 'Unknown/missing fitted patch row fields'))
        source_guard._selection(row, baseline, name)
        require(exact(row['expected_state'], derive_state(row, baseline, profile))
                and exact(row['expected_signature'], derive_signature(row, baseline, profile)),
                (name, 'Expected fitted patch is not independently prescribed from immutable source'))
        source_plan['objects'][name]['expected_state']['co'] = source_guard.derive_state(row, baseline)['co']
        source_plan['objects'][name]['expected_signature']['co'] = source_guard.derive_signature(row, baseline)['co']
    source_guard.check_plan(source_plan, digest(source_plan), baseline)
    return plan


def check_signature(candidate, plan, baseline, profile):
    candidate = canonical(candidate)
    source_candidate = copy.deepcopy(candidate)
    for name, row in plan['objects'].items():
        require(name in candidate.get('meshes', {})
                and exact(candidate['meshes'][name].get('co'), derive_signature(row, baseline, profile)['co']),
                (name, 'Native fitted patch co hash differs from frozen source prescription'))
        source_candidate['meshes'][name]['co'] = source_guard.derive_signature(row, baseline)['co']
    report = source_guard.check_signature(source_candidate, plan, baseline)
    report['new_coordinates'] = 'EXACT_FROZEN_RADIAL_PRESCRIPTION'
    return report


def _expected_object(name, row, baseline, profile):
    expected = source_guard._expected_object(name, row, baseline)
    expected['state']['co'] = copy.deepcopy(_recipe(row, baseline, profile)['expected_co'])
    return expected


def check_objects(candidate_objects, plan, baseline, profile):
    candidate = canonical(candidate_objects)
    source_candidate = copy.deepcopy(candidate)
    for name, row in plan['objects'].items():
        require(name in candidate
                and exact(candidate[name].get('state', {}).get('co'), _recipe(row, baseline, profile)['expected_co']),
                (name, 'Raw fitted patch co differs from exact source radial prescription'))
        source_candidate[name]['state']['co'] = source_guard.derive_state(row, baseline)['co']
    report = source_guard.check_objects(source_candidate, plan, baseline)
    report['new_coordinates'] = 'EXACT_FROZEN_RADIAL_PRESCRIPTION'
    return report


def check_motion(candidate_arrays, plan, baseline, addition_arrays, max_error=1e-6):
    """Hold every original trajectory; fitted patch arrays certify coverage only."""
    import numpy as np
    require(set(addition_arrays) == ADDITIONS, 'Missing/extra fitted patch native arrays')
    report = original_motion(candidate_arrays, {'objects': {}}, baseline, max_error,
                             compare_hidden_arm_diagnostic=True)
    report['fitted_patch_native_coverage'] = {}
    for name, row in plan['objects'].items():
        actual = np.asarray(addition_arrays[name])
        require(actual.shape == (241, len(row['source_vertex_ids']), 3)
                and np.issubdtype(actual.dtype, np.floating) and np.isfinite(actual).all(),
                (name, 'Invalid complete finite fitted patch native coverage'))
        report['fitted_patch_native_coverage'][name] = {
            'vertices': len(row['source_vertex_ids']), 'phases': 241,
            'claim': 'COVERAGE_ONLY; fitted static prescription and exact source skin/rig/actions/bindings checked separately'}
    report['new_patch_source_motion_equality'] = 'NOT_CLAIMED_FOR_RADIAL_FIT'
    return report
