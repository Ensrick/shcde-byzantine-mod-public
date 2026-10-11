"""Adversarial pure-data checks against actual frozen R30 captures; no Blender."""
import copy
import hashlib
import json
from pathlib import Path
from scoped_guard import (PreservationViolation, SOURCE_SHA, SIGNATURE_SHA, SKIRT,
                          check_plan, check_signature, check_states, canonical,
                          digest, float32)

ROOT = Path('C:/CodexArtBackups/lord-varangian/waist_connection_r31')
sig_path = ROOT/'baseline_v1/signature.json'
require_signature = hashlib.sha256(sig_path.read_bytes()).hexdigest()
assert require_signature == SIGNATURE_SHA
sig = json.loads(sig_path.read_text())
capture_path = ROOT/'audit_waist/native_capture_v1/native_capture.json'
assert hashlib.sha256(capture_path.read_bytes()).hexdigest() == 'efd1cfcccf212a1e2f259c4d3f1021a0b4aff3018e801ec349486c0527c21e77'
capture = json.loads(capture_path.read_text())
assert capture['source_sha256'] == SOURCE_SHA
states = {name: obj['state'] for name, obj in capture['objects'].items()}
upper_id = next(i for i, co in enumerate(states[SKIRT]['co']) if co[2] > .80)
lower_id = next(i for i, co in enumerate(states[SKIRT]['co'])
                if co[2] <= .80 and states[SKIRT]['weights'][i].get('thigh_l', 0) > .3)
plan = {'source_sha256': SOURCE_SHA, 'signature_sha256': SIGNATURE_SHA,
        'objects': {SKIRT: {'allowed_weight_ids': [upper_id],
                           'expected_weights': {str(upper_id): states[SKIRT]['weights'][upper_id]},
                           'lower_front_exception_ids': [], 'lower_front_evidence': {}}}}
plan = check_plan(plan, digest(plan))
assert check_signature(sig, sig, plan) == {k: {} for k in sig}
assert not any(row['changed_weight_ids'] for row in check_states(states, states, plan).values())
# Recreate the historical tuple/list false difference; canonical boundary holds.
tuple_sig = copy.deepcopy(sig)
for row in tuple_sig['meshes'].values():
    if row['shape_keys'] is not None:
        row['shape_keys'] = [tuple(v) for v in row['shape_keys']]
assert canonical(tuple_sig) == sig
check_signature(sig, tuple_sig, plan)

passed = []
def rejects(name, fn):
    try:
        fn()
    except PreservationViolation:
        passed.append(name)
    else:
        raise AssertionError('Guard accepted negative probe: ' + name)

shrunk = copy.deepcopy(states)
shrunk[SKIRT]['co'][lower_id][0] *= .99
shrunk[SKIRT]['co'][lower_id][2] *= .99
rejects('original skirt shrink', lambda: check_states(states, shrunk, plan))

capped = copy.deepcopy(states)
for i, co in enumerate(capped[SKIRT]['co']):
    if co[2] <= .80:
        w = capped[SKIRT]['weights'][i]
        old = w.get('thigh_l', 0)
        if old > .15:
            w['thigh_l'] = float32(.15)
            w['pelvis'] = float32(w.get('pelvis', 0) + old - .15)
rejects('global lower thigh cap', lambda: check_states(states, capped, plan))

wrong_recipe = copy.deepcopy(states)
wrong_recipe[SKIRT]['weights'][upper_id] = {'pelvis': 1.0}
if wrong_recipe[SKIRT]['weights'][upper_id] == states[SKIRT]['weights'][upper_id]:
    wrong_recipe[SKIRT]['weights'][upper_id] = {'spine_01': 1.0}
rejects('wrong skin inside declared region', lambda: check_states(states, wrong_recipe, plan))

bad_scope = copy.deepcopy(plan)
bad_scope['objects'][SKIRT]['allowed_weight_ids'].append(lower_id)
rejects('post-freeze widening of vertex list', lambda: check_plan(bad_scope, digest(plan)))

bad_source = copy.deepcopy(sig)
action = next(iter(bad_source['actions']))
bad_source['actions'][action] = 'source curve changed'
rejects('source action curve', lambda: check_signature(sig, bad_source, plan))

for category, name, field in [
    ('meshes', 'Lord_R30_Original_Closed_Hands', 'co'),
    ('meshes', 'Lord_R30_Scale_upper_l', 'weights'),
    ('meshes', 'Lord_R19_Idle_Native_Cloth_Replay', 'shape_keys'),
    ('bindings', SKIRT, 'local'),
]:
    mutation = copy.deepcopy(sig)
    mutation[category][name][field] = 'protected data changed'
    rejects(category + '/' + name + '/' + field,
            lambda m=mutation: check_signature(sig, m, plan))

missing = copy.deepcopy(sig)
del missing['meshes']['Lord_R30_Original_Closed_Hands']
rejects('missing donor source hand surface', lambda: check_signature(sig, missing, plan))

# Demonstrate a declared lower exception does not waive recipe or its complement.
exception = copy.deepcopy(plan)
row = exception['objects'][SKIRT]
row['allowed_weight_ids'] = sorted([upper_id, lower_id])
row['expected_weights'][str(lower_id)] = states[SKIRT]['weights'][lower_id]
row['lower_front_exception_ids'] = [lower_id]
row['lower_front_evidence'] = {str(lower_id): {
    'source_co': states[SKIRT]['co'][lower_id],
    'source_weights': states[SKIRT]['weights'][lower_id],
    'reason': 'Fixture demonstrating explicit lower-ID boundary; not correction approval',
    'measurement_receipt': 'TEST FIXTURE; NOT AN AUTHOR OR FIT RECEIPT'}}
exception = check_plan(exception, digest(exception))
check_states(states, states, exception)
rejects('global thigh cap despite one lower exception',
        lambda: check_states(states, capped, exception))

report = {'status': 'PASS PURE-DATA PRESERVATION GUARD REGRESSION',
          'signature_sha256': SIGNATURE_SHA,
          'native_state_capture_sha256': hashlib.sha256(capture_path.read_bytes()).hexdigest(),
          'canonical_roundtrip_exact': True,
          'negative_probes_rejected': passed,
          'explicit_lower_exception_is_not_blanket_skin_waiver': True,
          'limits': 'Actual frozen source snapshots, controlled JSON mutations. No native candidate or trajectory evaluation; fixture lower exception is not fit approval.'}
Path(__file__).with_name('tests.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
