"""Stop a source-sheet input with newly introduced attachment intersections.

Pure native-capture/receipt validation. No Blender, fitting, filtering or saves.
This source-sheet contract preserves the capture's topology and indexing.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

CONTACT_HELPER = Path(__file__).resolve().parents[2] / 'elbow_fit_r32/audit_join/triangle_contact.py'
CONTACT_SHA = '0142136f0e867853428cf5bdf7866972186618986555d548e65b170e3ce6d1bd'
WATCHED = ('Lord_R14_Lamellar_Torso', 'Male_Peasant_Body', 'Varangian_Armour_Throat',
           'Lord_R17_Neck_and_Upper_Chest_Guard', 'Lord_Helmet_Cylinder.001')
EXCLUDED = {'Ground', 'CC0_Eyes', 'CC0_Eyebrows', 'Lord_Helmet_Lips_Jan_27', 'Lord_Mace'}


class GateFailure(ValueError):
    pass


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(ok, message):
    if not ok:
        raise GateFailure(message)


def read(path):
    require(Path(path).is_file(), f'Missing evidence: {path}')
    data = json.loads(Path(path).read_text())
    require(isinstance(data, dict) and bool(data), f'Empty/malformed receipt: {path}')
    return data


def arrays(path, keys):
    require(Path(path).is_file() and Path(path).stat().st_size > 0, f'Missing/empty capture: {path}')
    with np.load(path, allow_pickle=False) as data:
        require(set(keys) <= set(data.files), f'Incomplete capture: {path}')
        values = {key: np.asarray(data[key]) for key in data.files}
    for key in keys:
        require(values[key].size > 0 and np.isfinite(values[key]).all(), f'Empty/nonfinite {key}: {path}')
    return values


def record_pairs(records, source, triangles, positions, body_triangles):
    require(isinstance(records, list), 'Contact records must be an explicit list')
    result = set()
    for record in records:
        a = record['cloth_triangle']
        b = record['body_evaluated_triangle'] if source else record['body_triangle']
        require(type(a) is int and type(b) is int, 'Contact IDs must be integers')
        require(0 <= a < len(triangles) and 0 <= b < len(body_triangles), 'Contact ID out of bounds')
        ids = triangles[a]
        require(record['cloth_ids'] == ids.tolist(), 'Contact cloth IDs disagree with actual capture')
        co = record['cloth_coordinates'] if source else record['coordinates']
        require(np.asarray(co).shape == (3, 3) and np.array_equal(np.asarray(co), positions[ids]),
                'Contact coordinates disagree with actual capture')
        body_ids = record['body_evaluated_ids'] if source else record['body_vertex_ids']
        require(body_ids == body_triangles[b].tolist(), 'Contact body IDs disagree with actual capture')
        require((a, b) not in result, 'Duplicate contact record')
        result.add((a, b))
    return result


def check_approval(path, hashes, new_pairs, pins):
    """An evidence-bound exception, never an approval inferred by this program."""
    require(path is not None, 'New attachment crossings have no explicit author-approved new-garment receipt')
    approval = read(path)
    require(approval.get('status') == 'AUTHOR_APPROVED'
            and approval.get('permission') == 'new_garment_attachment'
            and approval.get('new_garment') is True,
            'Exception must explicitly authorize a new garment attachment')
    for key, value in hashes.items():
        require(approval.get(key) == value, f'Approval is stale or missing {key}')
    require(isinstance(approval.get('garment_name'), str) and approval['garment_name'].strip(),
            'Approval must name the new garment')
    require(isinstance(approval.get('author_quote'), str) and approval['author_quote'].strip(),
            'Approval must include the actual author instruction')
    evidence = approval.get('author_evidence', {})
    require(evidence.get('path') and evidence.get('sha256') and sha(evidence['path']) == evidence['sha256'],
            'Approval lacks stable author evidence')
    scope = approval.get('attachment_scope', {})
    require(scope.get('pin_ids') == pins.tolist() and scope.get('original_body_immutable') is True
            and scope.get('old_cloth_immutable') is True,
            'Approval must declare exact new pins while preserving the source body and old cloth')
    allowed = approval.get('allowed_new_pin_adjacent_pairs', {})
    require(set(allowed) <= set(WATCHED), 'Approval contains an unwatched/unbounded object exemption')
    normalized = {}
    for name, pairs in allowed.items():
        require(isinstance(pairs, list) and all(isinstance(p, list) and len(p) == 2
                 and all(type(v) is int for v in p) for p in pairs), 'Malformed exact allowed-pair scope')
        normalized[name] = {tuple(p) for p in pairs}
    require(normalized == {n: p for n, p in new_pairs.items() if p},
            'Approval does not match the exact newly introduced contact pairs')
    binding = approval.get('binding_audit', {})
    require(binding.get('path') and binding.get('sha256') and sha(binding['path']) == binding['sha256'],
            'New garment binding audit is absent or changed')
    audit = read(binding['path'])
    require(audit.get('status') == 'PASS' and audit.get('new_garment') is True
            and audit.get('garment_name') == approval['garment_name']
            and audit.get('source_sha256') == hashes['source_sha256']
            and audit.get('fit_input_npz_sha256') == hashes['fit_input_npz_sha256']
            and audit.get('pin_ids') == pins.tolist()
            and audit.get('pin_targets_sha256')
            and audit.get('native_samples_checked', 0) > 0,
            'Binding audit does not prove the declared new attachment on this actual input')
    return {'approval_sha256': sha(path), 'binding_audit_sha256': binding['sha256'],
            'author_evidence_sha256': evidence['sha256'], 'garment_name': approval['garment_name']}


def check_new_binding(path, hashes, pins):
    """Ordinary new-cape fitting is already authorized, but must be declared/audited."""
    require(path is not None, 'Changed attachment requires its declared new-garment binding scope')
    scope = read(path)
    require(scope.get('status') == 'PASS' and scope.get('new_garment') is True
            and isinstance(scope.get('garment_name'), str) and scope['garment_name'].strip(),
            'Binding scope must identify the fitted new garment')
    require(scope.get('source_sha256') == hashes['source_sha256']
            and scope.get('fit_input_npz_sha256') == hashes['fit_input_npz_sha256']
            and scope.get('pin_ids') == pins.tolist(), 'New binding scope is stale or mismatched')
    require(scope.get('original_body_immutable') is True and scope.get('old_cloth_immutable') is True,
            'New binding must preserve original source body and old cloth')
    binding = scope.get('binding_audit', {})
    require(binding.get('path') and binding.get('sha256') and sha(binding['path']) == binding['sha256'],
            'New binding audit is missing or changed')
    audit = read(binding['path'])
    require(audit.get('status') == 'PASS' and audit.get('source_sha256') == hashes['source_sha256']
            and audit.get('fit_input_npz_sha256') == hashes['fit_input_npz_sha256']
            and audit.get('pin_ids') == pins.tolist() and audit.get('pin_targets_sha256')
            and audit.get('native_samples_checked', 0) > 0,
            'Actual new pin binding was not audited on this input')
    return {'scope_sha256': sha(path), 'binding_audit_sha256': binding['sha256'],
            'garment_name': scope['garment_name']}


def validate(source_receipt, candidate_receipt, source_capture, candidate_capture, inventory,
             approval=None, binding_scope=None):
    require(sha(CONTACT_HELPER) == CONTACT_SHA, 'Crossing helper differs from frozen tested dependency')
    sys.path.insert(0, str(CONTACT_HELPER.parent))
    from triangle_contact import crossings
    baseline, candidate, inv = read(source_receipt), read(candidate_receipt), read(inventory)
    hashes = {'source_sha256': baseline['source_sha256'], 'source_capture_sha256': sha(source_capture),
              'fit_input_npz_sha256': sha(candidate_capture),
              'source_contact_receipt_sha256': sha(source_receipt),
              'candidate_contact_receipt_sha256': sha(candidate_receipt)}
    require(baseline['source_capture_sha256'] == hashes['source_capture_sha256']
            and candidate['source_capture_sha256'] == hashes['source_capture_sha256'], 'Capture hash mismatch')
    require(candidate['fit_input_npz_sha256'] == hashes['fit_input_npz_sha256'], 'Candidate capture hash mismatch')
    require(candidate['source_sha256'] == inv['source_sha256'] == hashes['source_sha256'], 'Source identity mismatch')
    require(baseline['frame'] == candidate['frame'] == 240, 'Attachment checks must describe the same source phase240')
    source = arrays(source_capture, ['positions', 'triangles', 'pins'])
    fit = arrays(candidate_capture, ['before', 'after', 'triangles', 'pins'])
    positions, current = source['positions'], fit['after']
    triangles, pins = source['triangles'], fit['pins']
    require(positions.ndim == 2 and positions.shape[1] == 3 and current.shape == positions.shape, 'Position shape mismatch')
    require(triangles.ndim == 2 and triangles.shape[1] == 3 and np.issubdtype(triangles.dtype, np.integer), 'Invalid triangle indexing')
    require(np.array_equal(fit['before'], positions) and np.array_equal(fit['triangles'], triangles),
            'Candidate is outside this immutable source-sheet topology contract')
    require(pins.ndim == 1 and np.issubdtype(pins.dtype, np.integer) and len(set(pins.tolist())) == len(pins)
            and pins.min() >= 0 and pins.max() < len(positions), 'Invalid/empty pin selection')
    require(triangles.min() >= 0 and triangles.max() < len(positions), 'Triangle IDs outside source sheet')
    names = [o['name'] for o in inv['objects'] if o['type'] == 'MESH' and o['visible'] and o['name'] not in EXCLUDED]
    require(len(names) == len(set(names)), 'Inventory object names are ambiguous')
    require(isinstance(baseline.get('records'), list) and baseline['records'], 'Missing/empty source contact evidence')
    require(isinstance(candidate.get('objects'), dict) and set(WATCHED) <= set(candidate['objects']),
            'Missing watched candidate surface evidence')
    new_pairs, summaries = {}, {}
    for name in WATCHED:
        require(name in names, f'Missing watched source surface: {name}')
        index = names.index(name)
        q, body_tri = source.get('world_' + str(index)), source.get('triangles_' + str(index))
        require(q is not None and body_tri is not None and q.size and body_tri.size,
                f'Missing/empty actual source surface: {name}')
        require(np.isfinite(q).all() and q.ndim == 2 and q.shape[1] == 3
                and body_tri.ndim == 2 and body_tri.shape[1] == 3 and np.issubdtype(body_tri.dtype, np.integer)
                and body_tri.min() >= 0 and body_tri.max() < len(q), f'Invalid watched source surface: {name}')
        old_records = [r for r in baseline['records'] if r['object'] == name]
        old = record_pairs(old_records, True, triangles, positions, body_tri)
        item = candidate['objects'][name]
        recorded = record_pairs(item.get('records'), False, triangles, current, body_tri)
        actual_old = crossings(positions[triangles], q[body_tri])[0]
        actual_new = crossings(current[triangles], q[body_tri])[0]
        require(old == actual_old, f'Source contact receipt is incomplete or wrong: {name}')
        require(recorded == actual_new and item.get('pairs') == len(actual_new),
                f'Candidate contact receipt is incomplete or wrong: {name}')
        adjacent = {p for p in actual_new if np.isin(triangles[p[0]], pins).any()}
        introduced = adjacent - actual_old
        new_pairs[name] = introduced
        ids = sorted({int(v) for a, b in introduced for v in triangles[a]})
        summaries[name] = {'source_total_pairs': len(actual_old), 'candidate_total_pairs': len(actual_new),
                           'new_pin_adjacent_pairs': len(introduced), 'cloth_vertex_ids': ids,
                           'source_grid_rows': sorted({i // 37 for i in ids}),
                           'source_grid_columns': sorted({i % 37 for i in ids}),
                           'introduced_pairs': [list(p) for p in sorted(introduced)]}
    result = {'status': 'PASS', 'scope': 'Attachment preflight only; no free-sheet, simulated-action or visual acceptance',
              **hashes, 'inventory_sha256': sha(inventory), 'crossing_helper_sha256': CONTACT_SHA,
              'watched_surfaces': summaries, 'pin_ids': pins.tolist()}
    binding_changed = not np.array_equal(pins, source['pins']) or not np.array_equal(current[pins], positions[pins])
    if binding_changed:
        result['new_garment_binding'] = check_new_binding(binding_scope, hashes, pins)
    if any(new_pairs.values()):
        if approval is None:
            result.update(status='REJECT', reason='New pin-adjacent body/torso/throat/neck/helmet crossings without explicit author-approved new attachment scope')
        else:
            result['exception'] = check_approval(approval, hashes, new_pairs, pins)
            result['status'] = 'PASS_EXPLICIT_AUTHOR_ATTACHMENT_EXCEPTION'
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for flag in ('source-receipt', 'candidate-receipt', 'source-capture', 'candidate-capture', 'inventory'):
        p.add_argument('--' + flag, required=True, type=Path)
    p.add_argument('--approval', type=Path)
    p.add_argument('--binding-scope', type=Path)
    p.add_argument('--out', type=Path)
    args = p.parse_args()
    try:
        report = validate(args.source_receipt, args.candidate_receipt, args.source_capture,
                          args.candidate_capture, args.inventory, args.approval, args.binding_scope)
    except (GateFailure, KeyError, ValueError, OSError, TypeError, IndexError) as error:
        report = {'status': 'REJECT_INVALID_EVIDENCE', 'reason': str(error)}
    encoded = json.dumps(report, indent=2) + '\n'
    if args.out:
        require(not args.out.exists(), 'Do not overwrite a prior gate receipt')
        args.out.write_text(encoded)
    print(encoded)
    return 0 if report['status'].startswith('PASS') else 2


if __name__ == '__main__':
    raise SystemExit(main())
