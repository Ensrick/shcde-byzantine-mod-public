"""Actual-source positive control and V6/missing-evidence rejection regressions."""
import argparse
import json
from pathlib import Path

import numpy as np

from attachment_gate import validate, sha, GateFailure, WATCHED

ROOT = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r35')
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--out', type=Path, default=ROOT / 'input_gate_review/tests_v1')
OUT = parser.parse_args().out
OUT.mkdir(parents=True, exist_ok=False)
SOURCE = ROOT / 'input_fit_review/arrays_v2/localization.json'
CANDIDATE = ROOT / 'input_fit_review/v6_contacts_v1/receipt.json'
CAPTURE = ROOT / 'input_fit_review/diagnostic_v1/source_surfaces.npz'
FIT = ROOT / 'native_v6/INPUT_FIT.npz'
INVENTORY = ROOT / 'source/inventory.json'
probes = []


def rejected(name, call):
    try:
        value = call()
        assert value['status'].startswith('REJECT'), (name, value['status'])
        probes.append({'name': name, 'status': 'PASS rejection', 'reason': value.get('reason'),
                       'watch_counts': {n: r['new_pin_adjacent_pairs'] for n, r in value['watched_surfaces'].items()}})
        return value
    except (GateFailure, KeyError, ValueError, OSError, TypeError, IndexError) as error:
        probes.append({'name': name, 'status': 'PASS rejection', 'reason': str(error)})


actual = rejected('Actual V6 new attachment contacts',
                  lambda: validate(SOURCE, CANDIDATE, CAPTURE, FIT, INVENTORY))
assert actual['status'] == 'REJECT'
assert {n: r['new_pin_adjacent_pairs'] for n, r in actual['watched_surfaces'].items()} == {
    'Lord_R14_Lamellar_Torso': 94, 'Male_Peasant_Body': 24, 'Varangian_Armour_Throat': 1,
    'Lord_R17_Neck_and_Upper_Chest_Guard': 244, 'Lord_Helmet_Cylinder.001': 146}
(OUT / 'actual_v6_gate.json').write_text(json.dumps(actual, indent=2) + '\n')

rejected('Missing capture', lambda: validate(SOURCE, CANDIDATE, OUT / 'does_not_exist.npz', FIT, INVENTORY))
empty = OUT / 'empty_capture.npz'
np.savez_compressed(empty, positions=np.empty((0, 3)), triangles=np.empty((0, 3), dtype=int), pins=np.empty(0, dtype=int))
empty_source = json.loads(SOURCE.read_text())
empty_candidate = json.loads(CANDIDATE.read_text())
empty_source['source_capture_sha256'] = empty_candidate['source_capture_sha256'] = sha(empty)
es, ec = OUT / 'empty_source_receipt.json', OUT / 'empty_candidate_receipt.json'
es.write_text(json.dumps(empty_source)); ec.write_text(json.dumps(empty_candidate))
rejected('Hashed but empty source capture', lambda: validate(es, ec, empty, FIT, INVENTORY))

empty_fit = OUT / 'empty_candidate_input.npz'
np.savez_compressed(empty_fit, before=np.empty((0, 3)), after=np.empty((0, 3)),
                    triangles=np.empty((0, 3), dtype=int), pins=np.empty(0, dtype=int))
empty_fit_receipt = json.loads(CANDIDATE.read_text())
empty_fit_receipt['fit_input_npz_sha256'] = sha(empty_fit)
efr = OUT / 'empty_fit_receipt.json'; efr.write_text(json.dumps(empty_fit_receipt))
rejected('Hashed but empty candidate capture', lambda: validate(SOURCE, efr, CAPTURE, empty_fit, INVENTORY))

missing_objects = json.loads(CANDIDATE.read_text())
missing_objects['objects'] = {}
mo = OUT / 'missing_object_receipt.json'; mo.write_text(json.dumps(missing_objects))
rejected('Empty candidate watched-surface receipt', lambda: validate(SOURCE, mo, CAPTURE, FIT, INVENTORY))

edited = json.loads(CANDIDATE.read_text())
edited['objects']['Lord_R14_Lamellar_Torso']['records'] = []
edited['objects']['Lord_R14_Lamellar_Torso']['pairs'] = 0
ed = OUT / 'false_zero_receipt.json'; ed.write_text(json.dumps(edited))
rejected('False zero contact list rejected by actual array query', lambda: validate(SOURCE, ed, CAPTURE, FIT, INVENTORY))

# Positive control uses the actual frozen native source, not made-up geometry.
with np.load(CAPTURE, allow_pickle=False) as data:
    native = {key: data[key].copy() for key in ('positions', 'triangles', 'pins')}
source_fit = OUT / 'unchanged_source_input.npz'
np.savez_compressed(source_fit, before=native['positions'], after=native['positions'],
                    triangles=native['triangles'], pins=native['pins'])
baseline = json.loads(SOURCE.read_text())
positive = {k: baseline[k] for k in ('source_sha256', 'source_capture_sha256', 'frame')}
positive['fit_input_npz_sha256'] = sha(source_fit)
positive['objects'] = {}
for name in WATCHED:
    records = []
    for r in baseline['records']:
        if r['object'] == name:
            records.append({'cloth_triangle': r['cloth_triangle'], 'body_triangle': r['body_evaluated_triangle'],
                            'cloth_ids': r['cloth_ids'], 'coordinates': r['cloth_coordinates'],
                            'body_vertex_ids': r['body_evaluated_ids']})
    positive['objects'][name] = {'pairs': len(records), 'records': records}
positive_path = OUT / 'unchanged_source_contacts.json'; positive_path.write_text(json.dumps(positive))
passed = validate(SOURCE, positive_path, CAPTURE, source_fit, INVENTORY)
assert passed['status'] == 'PASS' and all(r['new_pin_adjacent_pairs'] == 0 for r in passed['watched_surfaces'].values())
(OUT / 'unchanged_source_gate.json').write_text(json.dumps(passed, indent=2) + '\n')
probes.append({'name': 'Actual unchanged-source positive control', 'status': 'PASS no new attachment contacts',
               'limits': 'Not a full free-sheet pass: source has other arm intersections outside this attachment gate.'})
receipt = {'status': 'PASS', 'probe_count': len(probes), 'probes': probes,
           'gate_sha256': sha(Path(__file__).with_name('attachment_gate.py')),
           'test_sha256': sha(__file__), 'source_contact_receipt_sha256': sha(SOURCE),
           'candidate_contact_receipt_sha256': sha(CANDIDATE), 'source_capture_sha256': sha(CAPTURE),
           'candidate_capture_sha256': sha(FIT), 'actual_v6_gate_sha256': sha(OUT / 'actual_v6_gate.json'),
           'scope': 'Pure capture/receipt checks, no Blender/model/geometry/solver changes. Test fixtures persisted separately.'}
(OUT / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps(receipt, indent=2))
