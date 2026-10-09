"""Classify the immutable R receipt using its independent shovel-frame proof.

No Blender evaluation or scene edits. Original physical caps, all raw samples
and all world-up sign refusals are preserved; only the wrong role reference is
classified separately. Surface clearance and author acceptance remain pending.
"""
import hashlib
import json
from copy import deepcopy
from pathlib import Path

H = Path(__file__).resolve().parent
REPO = H.parents[3]
RAW = H / 'out/independent_r_mechanical.json'
PROOF = H / 'out/independent_r_role_reference.json'
OUT = H / 'out/independent_r_mechanical_corrected.json'
PINS = {RAW: 'c5c0aec455cdc9f161da49cd5fb5c08824e750dffdd6dd2fd3e0f1d14ef7e5a6',
        PROOF: '85304e71b1a6a744212cdd6ec51fce2ce4f97f94d28f3a4140b01139ffe77940'}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def receipt(p):
    return {'path': p.relative_to(REPO).as_posix(), 'sha256': sha(p), 'bytes': p.stat().st_size}


def main():
    if OUT.exists() or any(sha(p) != value for p, value in PINS.items()):
        raise ValueError('Fresh output and exact raw/proof receipts required')
    raw, proof = [json.loads(p.read_bytes()) for p in (RAW, PROOF)]
    candidate = REPO / raw['candidate']['path']
    if sha(candidate) != raw['candidate']['sha256'] or proof['candidate'] != raw['candidate']:
        raise ValueError('Exact selected scene pin differs')
    inputs = {p['path']: p for source in (raw, proof) for p in source['inputs']}
    for p in inputs.values():
        if sha(REPO / p['path']) != p['sha256']:
            raise ValueError('Original raw/proof source input changed: ' + p['path'])
    if not raw['complete_motion_coverage'] or raw['native_half_frame_sample_count'] != 589:
        raise ValueError('Raw receipt lacks complete selected action coverage')
    if raw['source_guard']['policy_sha256'] != '280e04bdc83c9469c6e0483e8db3da8043357dcbc88d7726f71b43d0bf7ec4f2':
        raise ValueError('Original physical policy changed')
    if proof['physical_caps_changed'] or not proof['role_reference_proof_passed'] or not proof['valid_static_counterexamples']:
        raise ValueError('No immutable-source role contradiction proof')
    if proof['native_sample_count'] != len(raw['native_samples']):
        raise ValueError('Role proof lacks full native-key coverage')
    for source_row, proof_row in zip(raw['native_samples'], proof['role_samples']):
        if source_row['frame'] != proof_row['frame'] or source_row['t'] != proof_row['t'] or not source_row['native_guard_passed']:
            raise ValueError('Physical source or proof sample coverage mismatch')
        for side in 'lr':
            if source_row['grasp_errors'][side][2] > 2e-5 or proof_row['arms'][side]['complete_G_error'][2] > 2e-5:
                raise ValueError('Immutable station/orientation source-relative role failed')
    legacy = [f for f in raw['failures'] if f['check'] == 'Underhand/overhand role reversed']
    if len(legacy) != 1 or legacy[0] != proof['legacy_world_up_role_refusal_preserved']:
        raise ValueError('Legacy refusal mismatch; cannot classify away another failure')
    selected = deepcopy(raw)
    selected['failures'] = [f for f in selected['failures'] if f['check'] != 'Underhand/overhand role reversed']
    numeric = [f for f in selected['failures'] if not f['check'].startswith('Actual arm-mesh donor-cloth/cuirass')]
    if numeric:
        raise ValueError('Independent physical, continuity, source or soil refusal remains: ' + repr(numeric))
    selected.update(schema='hoplite_r38_saved_mechanics_with_tool_frame_role_proof/1',
                    status='MECHANICS_CHECKED_AUTHOR_PENDING_GEOMETRY_DEFERRED',
                    mechanical_passed=True, passed=False, author_approved=False, installed=False)
    selected['raw_receipt_preserved'] = receipt(RAW)
    selected['source_frame_role_proof'] = receipt(PROOF)
    selected['classification_script'] = receipt(Path(__file__))
    selected['legacy_world_up_role_diagnostic_refusal_preserved'] = legacy[0]
    selected['role_reference_classification'] = {
        'physical_caps_changed': False, 'full_contact_matrix_tolerance_unchanged': 2e-5,
        'source_guard_reinitialized_or_rebased_from_candidate': False,
        'primary': proof['primary_role_reference'], 'wrong_reference': proof['wrong_reference'],
        'counterexamples': proof['valid_static_counterexamples'], 'maxima': proof['maxima'],
        'complete_589_sample_contact_roles_passed': True,
        'unchanged_physical_guard_samples_passed': 589,
        'legacy_world_up_sign_failures_preserved': legacy[0]['frame_count']}
    for p in (RAW, PROOF, Path(__file__)):
        inputs[p.relative_to(REPO).as_posix()] = receipt(p)
    selected['inputs'] = list(inputs.values())
    selected['limitations'].append('The legacy world-Z role sign rejects an unchanged grip after rigid tool/hand tilt. Its 495 sign failures remain a source-frame diagnostic with saved static counterexamples; no physical cap was waived.')
    selected['limitations'].append('This selected receipt certifies numeric saved-motion mechanics only. Every-full-frame equipment surfaces and four-view naturalness review remain separate.')
    OUT.write_text(json.dumps(selected, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'mechanical_passed': True, 'complete_motion_coverage': True,
                      'raw': receipt(RAW), 'proof': receipt(PROOF), 'selected': receipt(OUT)}, indent=2))


if __name__ == '__main__':
    main()
