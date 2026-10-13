"""Pure geometry/hash preflight; no Blender job or source capture."""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import numpy as np

OWN = Path(__file__).resolve().parent
sys.path.insert(0, str(OWN))
import generic
import focused

sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()
for script in OWN.glob('*.py'):
    ast.parse(script.read_text())
with np.load(focused.INPUT, allow_pickle=False) as arrays:
    triangles = arrays['triangles']
    generic.require_exact(triangles[::-1][:, [1, 2, 0]], triangles)
    expected_tri = generic.digest(triangles)
    negatives = []
    for name, trial in (
        ('reversed winding', triangles[:, [0, 2, 1]]),
        ('missing triangle', triangles[:-1]),
        ('duplicate replacing original', np.vstack((triangles[:-1], triangles[:1]))),
        ('out-of-range vertex', np.vstack(([[1413, 0, 1]], triangles[1:])))):
        try:
            generic.require_exact(trial, triangles)
        except AssertionError:
            negatives.append({'probe': name, 'status': 'REJECTED'})
        else:
            raise AssertionError('Invalid connectivity accepted: ' + name)
original_predicate = focused.REPO / 'art/lord/varangian_base/elbow_fit_r32/audit_join/triangle_contact.py'
assert sha(original_predicate) == '0142136f0e867853428cf5bdf7866972186618986555d548e65b170e3ce6d1bd'
spec = importlib.util.spec_from_file_location('frozen_original_crossings', original_predicate)
module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
rng = np.random.default_rng(388)
a, b = rng.normal(size=(64, 3, 3)), rng.normal(size=(64, 3, 3))
a[0] = [[0, 0, 0], [1, 0, 0], [0, 1, 0]]
b[0] = [[.2, .2, -1], [.2, .2, 1], [.8, .2, 0]]
paired = generic.paired_crossings(a, b)
original = np.asarray([bool(module.crossings(a[i:i + 1], b[i:i + 1])[0]) for i in range(64)])
assert np.array_equal(paired, original) and paired[0]
preflight = {'status': 'GENERIC CONNECTIVITY AND PAIRED PREDICATE PREFLIGHT PASS',
             'vertices': 1413, 'triangles': 2629, 'actual_input_triangle_sha256': expected_tri,
             'cyclic_reorder': 'ACCEPTED', 'negative_connectivity_probes': negatives,
             'paired_predicate_fixtures': 64, 'paired_vs_original_boolean_results': 'EXACT',
             'original_predicate_sha256': sha(original_predicate), 'native_solves': 0, 'native_saves': 0,
             'limits': 'Synthetic predicate/actual input contract only; saved shell contacts/self samples remain pending.'}
with (OWN / 'PREFLIGHT.json').open('x', encoding='utf-8', newline='\n') as output:
    output.write(json.dumps(preflight, indent=2) + '\n')
root = focused.ROOT
inputs = {
    str(root / 'Lord_R38_Tailored_Cape_Walk.blend'): '5987786297939fe6318f79a9be88ae485013f03b4082a16a89e875db6f73e62a',
    str(root / 'build.json'): 'ece358497e390be1aa0e853eddfc39e7a311cc6d83513c00f83272bcc8a2af44',
    str(root / 'setup.json'): '80b64c079e687f968864f78484d17222fe588fcdac7724c1fc120091b1c62113',
    str(root / 'native_samples.npz'): '48b03c3a6d20a8e0f4c1fd156aa05fbc37fbdc4486b2429dcd151dd1d2797969',
    str(root / 'source_actor_phases.json'): focused.ACTOR_SHA,
    str(focused.SOURCE): focused.SOURCE_SHA, str(focused.INPUT): focused.INPUT_SHA}
assert all(sha(path) == expected for path, expected in inputs.items())
assert all(sha(path) == expected for path, expected in focused.DEPS.items())
arm_proof = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/full_static_audit/saved_v1/STATIC_AUDIT.json')
assert sha(arm_proof) == '38f712d2b93c365e94b601d29d1192ff2d9cc4a12a0e80ca07521c20ca2e6dc1'
freeze = {'status': 'FROZEN BEFORE ACTUAL SAVED R38 PATTERN AUDITS',
          'scripts_sha256': {path.name: sha(path) for path in OWN.glob('*.py')},
          'inputs_sha256': inputs, 'frozen_helpers_sha256': {str(path): expected for path, expected in focused.DEPS.items()},
          'preflight_sha256': sha(OWN / 'PREFLIGHT.json'), 'original_arm_v2_static_proof': str(arm_proof),
          'original_arm_v2_static_proof_sha256': sha(arm_proof),
          'native_solves': 0, 'native_saves': 0, 'source_recaptures': 0,
          'planned_contacts': 'All34native targets andalladditionalvisible actor surfaces, all121integer phases, complete2mm bothsheets+rim; optional5actualselfsamples.'}
with (OWN / 'FREEZE.json').open('x', encoding='utf-8', newline='\n') as output:
    output.write(json.dumps(freeze, indent=2) + '\n')
print(json.dumps({'status': freeze['status'], 'freeze_sha256': sha(OWN / 'FREEZE.json'),
                  'scripts_sha256': freeze['scripts_sha256']}, indent=2))
