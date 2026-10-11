"""Fail-closed R32 preservation against the one exact R31 baseline capture.

No Blender imports or mutations. Elbow geometry/skin must match a frozen recipe
on explicit persistent IDs; all other surfaces and R31 waist motion stay held.
"""
import hashlib
import json
import math
import struct
from pathlib import Path

SOURCE_SHA = '6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112'
ELBOW_CANDIDATES = frozenset('Lord_R30_Scale_' + role + '_' + side
                           for role in ['lower', 'upper'] for side in ['l', 'r'])
WAIST = frozenset(['Lord_R14_Belt', 'Lord_R14_Waist_Cushion',
                   'Lord_R14_Lamellar_Torso', 'Lord_R12_Articulated_Lamellar_Skirt'])
HIDDEN_ARM = 'Lord_R26_Original_Quaternius_Arms'


class PreservationViolation(ValueError):
    pass


def require(value, message):
    if not value:
        raise PreservationViolation(message)


def canonical(value):
    return json.loads(json.dumps(value, allow_nan=False))


def digest(value):
    return hashlib.sha256(json.dumps(canonical(value), sort_keys=True,
                                     separators=(',', ':')).encode()).hexdigest()


def exact(left, right):
    """JSON typed equality: bool True must not silently equal integer 1."""
    return digest(left) == digest(right)


def file_sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def float32(value):
    require(type(value) in (int, float) and math.isfinite(value), 'Nonfinite numeric recipe value')
    return struct.unpack('<f', struct.pack('<f', value))[0]


def load_baseline(folder, independently_frozen_receipt_sha):
    folder = Path(folder)
    receipt_path = folder/'receipt.json'
    require(file_sha(receipt_path) == independently_frozen_receipt_sha,
            'Baseline receipt changed after freeze')
    receipt = json.loads(receipt_path.read_text())
    require(receipt['source_sha256'] == SOURCE_SHA, 'Wrong R31 source authority')
    require(set(receipt['files']) == {'signature.json', 'supplemental.json',
                                    'rig_rest.json', 'baseline.json', 'motion.npz'},
            'Missing baseline capture coverage')
    for name, expected in receipt['files'].items():
        require(file_sha(folder/name) == expected, ('Baseline evidence hash changed', name))
    capture = json.loads((folder/'baseline.json').read_text())
    require(capture['source_sha256'] == SOURCE_SHA and len(capture['objects']) == 16,
            'Wrong/partial protected surface capture')
    require(set(capture['object_order']) == set(capture['objects'])
            and len(capture['object_order']) == 16, 'Invalid surface indexing')
    require(capture['native_phases'] == capture['source_guard_checks']
            == capture['clavicle_guard_checks'] == 241, 'Missing baseline native guards')
    require(capture['hidden_original_arm_diagnostic']['exactly_restored'],
            'Original hidden-arm flags not restored')
    return {'folder': folder, 'receipt_sha256': independently_frozen_receipt_sha,
            'receipt': receipt, 'capture': capture,
            'signature': json.loads((folder/'signature.json').read_text()),
            'supplemental': json.loads((folder/'supplemental.json').read_text()),
            'rig_rest': json.loads((folder/'rig_rest.json').read_text())}


def check_plan(plan, independently_frozen_digest, baseline, permit_empty=False):
    plan = canonical(plan)
    require(digest(plan) == independently_frozen_digest, 'Elbow scope/recipe changed after freeze')
    require(plan['source_sha256'] == SOURCE_SHA, 'Wrong elbow source')
    require(plan['baseline_receipt_sha256'] == baseline['receipt_sha256'],
            'Plan refers to a different baseline capture')
    require(set(plan) == {'source_sha256', 'baseline_receipt_sha256', 'objects'},
            'Unexpected geometry-plan fields/exemptions')
    require(set(plan['objects']) <= ELBOW_CANDIDATES, 'Broad arm/gear edit exemption')
    require(bool(plan['objects']) or permit_empty, 'Empty elbow fitting selection')
    for name, row in plan['objects'].items():
        require(set(row) == {'allowed_vertex_ids', 'allowed_fields', 'source_vertex_ids',
                             'anatomical_selection_receipt', 'expected_co', 'expected_weights'},
                (name, 'Unexpected geometry recipe fields/exemptions'))
        obj = baseline['capture']['objects'][name]
        count = len(obj['state']['co'])
        ids = row['allowed_vertex_ids']
        require(ids == sorted(set(ids)) and ids and all(type(i) is int and 0 <= i < count for i in ids),
                (name, 'Invalid/empty elbow vertex selection'))
        require(len(ids) < count, (name, 'Whole shell exemption; missing protected cuff/complement'))
        fields = row['allowed_fields']
        require(fields == sorted(set(fields)) and fields and set(fields) <= {'co', 'weights'},
                (name, 'Only declared elbow coordinates/skin may change'))
        source_ids = obj['source_id_attributes'].get('R30_original_source_vertex')
        require(source_ids is not None and len(source_ids) == count, (name, 'Missing persistent source mapping'))
        require(row['source_vertex_ids'] == {str(i): source_ids[i]-1 for i in ids},
                (name, 'Elbow IDs do not match immutable donor mapping'))
        require(bool(row.get('anatomical_selection_receipt')), (name, 'Missing actual elbow selection evidence'))
        for field in ['co', 'weights']:
            expected = row.get('expected_' + field, {})
            require(set(expected) == ({str(i) for i in ids} if field in fields else set()),
                    (name, field, 'Declared IDs need complete prescribed values'))
    return plan


def check_signature(candidate, plan, baseline):
    source, candidate = canonical(baseline['signature']), canonical(candidate)
    require(set(candidate) == set(source), 'Signature category added/removed')
    changed = {}
    for category, rows in source.items():
        require(set(rows) == set(candidate[category]), (category, 'Protected objects/data added or removed'))
        changed[category] = {}
        for name, original in rows.items():
            current = candidate[category][name]
            if exact(original, current):
                continue
            require(category == 'meshes' and name in plan['objects'],
                    (category, name, 'Protected R31 field changed'))
            require(set(original) == set(current), (name, 'Mesh metadata coverage changed'))
            fields = sorted(k for k in original if not exact(original[k], current[k]))
            require(set(fields) <= set(plan['objects'][name]['allowed_fields']),
                    (name, fields, 'Undeclared elbow fields changed'))
            changed[category][name] = fields
    return changed


def check_objects(candidate_objects, plan, baseline):
    original = baseline['capture']['objects']
    require(set(candidate_objects) == set(original), 'Protected raw-surface capture changed')
    report = {}
    for name, obj in original.items():
        current = candidate_objects[name]
        require(set(current) == set(obj), (name, 'Surface metadata fields changed'))
        # mesh identity, UV/source-ID attributes, topology, material slots,
        # binding/modifier path and production visibility remain exact.
        for field in obj:
            if field != 'state':
                require(exact(current[field], obj[field]), (name, field, 'Protected surface identity/layout changed'))
        before, after = obj['state'], current['state']
        require(set(before) == set(after), (name, 'Raw snapshot coverage changed'))
        row = plan['objects'].get(name, {})
        allowed = set(row.get('allowed_vertex_ids', []))
        fields = set(row.get('allowed_fields', []))
        require(name not in WAIST or not allowed, (name, 'R31 waist cannot inherit R31 edit exemptions'))
        changed = {field: [] for field in ['co', 'weights']}
        for field in before:
            if field not in fields:
                require(exact(after[field], before[field]), (name, field, 'Protected raw data changed'))
                continue
            require(len(after[field]) == len(before[field]), (name, field, 'Vertex count changed'))
            for index, (old, new) in enumerate(zip(before[field], after[field])):
                if index not in allowed:
                    require(new == old, (name, field, index, 'Changed outside actual elbow IDs'))
                    continue
                expected = row['expected_' + field][str(index)]
                if field == 'co':
                    require(len(expected) == 3, (name, index, 'Invalid coordinate recipe'))
                    expected = [float32(v) for v in expected]
                else:
                    expected = {bone: float32(v) for bone, v in expected.items()}
                    require(set(expected) <= set(before['groups'])
                            and all(0 <= v <= 1 for v in expected.values()),
                            (name, index, 'Undeclared/invalid skin owner'))
                    require(abs(sum(expected.values())-1) <= 2e-6,
                            (name, index, 'Skin is not normalized within inherited bound'))
                require(new == expected, (name, field, index, 'Saved elbow values differ from frozen recipe'))
                if new != old:
                    changed[field].append(index)
        report[name] = {'changed': changed, 'protected_vertices': len(before['co'])-len(allowed)}
    return report


def check_supplemental(candidate_supplemental, candidate_rig_rest, baseline):
    require(exact(candidate_supplemental, baseline['supplemental']),
            'Original keys/images/UV-layer identity/edge layout changed')
    require(exact(candidate_rig_rest, baseline['rig_rest']),
            'Rig head/tail/length/use_connect changed; matrix-only rest checks insufficient')
    return {'supplemental': 'EXACT', 'all_rig_rest_heads_tails_lengths': 'EXACT'}


def check_motion(candidate_arrays, plan, baseline, max_error=1e-6,
                 compare_hidden_arm_diagnostic=False):
    """Compare native arrays, not the fitting calculation. No aesthetic seam gate."""
    import numpy as np
    require(0 <= max_error <= 1e-6, 'Preservation bound exceeds established limit')
    with np.load(baseline['folder']/'motion.npz') as source:
        frames = source['frames']
        require(np.array_equal(candidate_arrays['frames'], frames)
                and frames.tolist() == [240+i*.5 for i in range(241)], 'Incomplete native phase coverage')
        report = {'surfaces': {}, 'grip_and_chain': {}}
        for name, obj in baseline['capture']['objects'].items():
            key = 'world_' + str(obj['index'])
            before, after = source[key], np.asarray(candidate_arrays[key])
            require(before.shape == after.shape and before.shape[0] == 241
                    and np.isfinite(after).all(), (name, 'Invalid native array coverage'))
            if name == HIDDEN_ARM and not compare_hidden_arm_diagnostic:
                report['surfaces'][name] = {'status': 'DIAGNOSTIC ARRAY ONLY; RAW/SOURCE GUARDS REQUIRED'}
                continue
            allowed = set(plan['objects'].get(name, {}).get('allowed_vertex_ids', []))
            held = [i for i in range(before.shape[1]) if i not in allowed]
            require(held, (name, 'Empty protected motion complement'))
            distance = np.linalg.norm(after[:, held]-before[:, held], axis=2)
            frame, vertex = np.unravel_index(np.argmax(distance), distance.shape)
            error = float(distance[frame, vertex])
            require(error <= max_error, (name, float(frames[frame]), held[vertex], error,
                                         'R31 protected native geometry changed'))
            report['surfaces'][name] = {'vertices': len(held), 'phases': 241,
                'max_error_m': error, 'worst_frame': float(frames[frame]), 'worst_vertex': held[vertex]}
        for key in ['palms', 'mace', 'chain_landmarks', 'chain_bone_heads', 'chain_bone_tails',
                    'chain_pose_matrices', 'chain_world_matrices', 'skin_matrices',
                    'bone_rest_matrices', 'rig_world_matrices']:
            before, after = source[key], np.asarray(candidate_arrays[key])
            require(before.shape == after.shape and np.isfinite(after).all(), (key, 'Native landmark/matrix coverage changed'))
            error = float(np.abs(after-before).max())
            require(error <= max_error, (key, error, 'Protected palm/mace/body chain changed'))
            report['grip_and_chain'][key] = {'max_abs_error': error}
    return report
