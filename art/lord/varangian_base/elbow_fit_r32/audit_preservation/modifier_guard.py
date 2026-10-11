"""R32 alternative: precisely two lower-shell Preserve Volume Boolean changes.

This is a separate typed contract. It does not permit any raw co/skin fitting.
"""
import copy
from elbow_guard import (SOURCE_SHA, canonical, digest, exact, require,
                         check_supplemental, check_motion)

MODE = 'TWO_LOWER_SHELL_ARMATURE_PRESERVE_VOLUME_ONLY'
LOWER = frozenset(['Lord_R30_Scale_lower_l', 'Lord_R30_Scale_lower_r'])
PROPERTY = 'use_deform_preserve_volume'
SIGNATURE_FIELD = 'preserve_volume'


def blend_ids(baseline, name):
    side = name[-1]
    upper, lower = 'upperarm_' + side, 'lowerarm_' + side
    rows = baseline['capture']['objects'][name]['state']['weights']
    require(all({n for n, v in row.items() if v > 0} <= {upper, lower} for row in rows),
            (name, 'Unexpected deform owner; mixed influence mask needs new diagnosis'))
    result = [i for i, row in enumerate(rows)
              if row.get(upper, 0) > 0 and row.get(lower, 0) > 0]
    require(result and len(result) < len(rows), (name, 'Missing actual elbow blend/rigid complement'))
    return result


def make_plan(baseline, diagnosis_receipt):
    """Root freezes this result only after reviewing the actual native trial."""
    objects = {}
    for name in sorted(LOWER):
        mods = baseline['signature']['bindings'][name]['modifiers']
        candidates = [(i, mod) for i, mod in enumerate(mods) if mod['type'] == 'ARMATURE']
        require(len(candidates) == 1, (name, 'Expected exactly one original Armature modifier'))
        index, mod = candidates[0]
        require(mod[SIGNATURE_FIELD] is False, (name, 'Wrong original deformation mode'))
        objects[name] = {'modifier_index': index, 'modifier_name': mod['name'],
                         'modifier_type': 'ARMATURE', 'rig': mod['rig'],
                         'native_property': PROPERTY, 'signature_field': SIGNATURE_FIELD,
                         'source_value': False, 'candidate_value': True,
                         'mixed_influence_vertex_ids': blend_ids(baseline, name)}
    return {'mode': MODE, 'source_sha256': SOURCE_SHA,
            'baseline_receipt_sha256': baseline['receipt_sha256'],
            'diagnosis_receipt': diagnosis_receipt, 'objects': objects}


def check_plan(plan, independently_frozen_digest, baseline):
    plan = canonical(plan)
    require(digest(plan) == independently_frozen_digest, 'Modifier recipe changed after freeze')
    require(plan['mode'] == MODE and plan['source_sha256'] == SOURCE_SHA,
            'Wrong source/mode; no coordinate or skin exemption in this plan')
    require(plan['baseline_receipt_sha256'] == baseline['receipt_sha256'], 'Wrong R31 baseline')
    require(set(plan['objects']) == LOWER, 'Only the two original lower donor shells are permitted')
    require(bool(plan['diagnosis_receipt']), 'Missing native source failure/skin-path evidence')
    expected = make_plan(baseline, plan['diagnosis_receipt'])
    for name, row in plan['objects'].items():
        require(type(row['source_value']) is bool and type(row['candidate_value']) is bool,
                (name, 'Modifier mode must be explicitly Boolean'))
        require(row == expected['objects'][name], (name, 'Modifier target/property/mask differs from exact scope'))
    require(set(plan) == set(expected), 'Unexpected plan fields/exemptions')
    return plan


def check_signature(candidate, plan, baseline):
    expected = copy.deepcopy(baseline['signature'])
    for name, row in plan['objects'].items():
        expected['bindings'][name]['modifiers'][row['modifier_index']][SIGNATURE_FIELD] = True
    require(exact(candidate, expected),
            'R31 raw geometry/weights/UV/rig/actions/materials or another modifier/binding changed')
    return {'bindings': {name: {'modifier': row['modifier_name'],
                                'field': SIGNATURE_FIELD, 'before': False, 'after': True}
                         for name, row in plan['objects'].items()},
            'all_mesh_fields': 'EXACT', 'all_other_signature_fields': 'EXACT'}


def check_objects(candidate_objects, plan, baseline):
    expected = copy.deepcopy(baseline['capture']['objects'])
    for name, row in plan['objects'].items():
        expected[name]['modifiers'][row['modifier_index']][SIGNATURE_FIELD] = True
    require(exact(candidate_objects, expected),
            'Original source IDs/raw coordinates/skin/UVs/topology/waist/hands/bracers or other object metadata changed')
    return {'all_sixteen_raw_snapshots': 'EXACT',
            'all_four_complete_R31_waist_dictionaries': 'EXACT',
            'closed_hand_vertices': len(expected['Lord_R30_Original_Closed_Hands']['state']['co'])}


def check_native_motion(candidate_arrays, plan, baseline, max_error=1e-6,
                        compare_hidden_arm_diagnostic=False):
    # The Boolean affects DQS/LBS blending; single-owner forearm/cuff vertices
    # remain protected against the native source rather than exempting the shell.
    motion_mask = {'objects': {name: {'allowed_vertex_ids': row['mixed_influence_vertex_ids']}
                               for name, row in plan['objects'].items()}}
    report = check_motion(candidate_arrays, motion_mask, baseline, max_error,
                          compare_hidden_arm_diagnostic)
    report['deformation_mode_scope'] = {name: {
        'mixed_influence_vertices_requiring_seam_fit_review': len(row['mixed_influence_vertex_ids']),
        'pure_influence_vertices_exactly_preserved': len(baseline['capture']['objects'][name]['state']['co'])
                                                    - len(row['mixed_influence_vertex_ids'])}
        for name, row in plan['objects'].items()}
    return report


def check_metadata(candidate_supplemental, candidate_rig_rest, baseline):
    return check_supplemental(candidate_supplemental, candidate_rig_rest, baseline)
