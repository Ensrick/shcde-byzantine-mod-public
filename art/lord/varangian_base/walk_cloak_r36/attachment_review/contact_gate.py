"""Read-only array contact/binding checks for the new R36 cloak.

Every triangle of the 29x37 sheet is checked. The upper selection includes
every face incident to rows0..5, including the row5-to6 boundary. No blanket
neck, helmet, clasp, or pin-adjacent contact exemptions are applied.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
CONTACT_HELPER = ROOT / 'elbow_fit_r32/audit_join/triangle_contact.py'
CONTACT_SHA = '0142136f0e867853428cf5bdf7866972186618986555d548e65b170e3ce6d1bd'
SOURCE_SHA = '5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'
ROWS, COLS = 29, 37
R36_PINS = np.array([0, 1, 17, 18, 19, 20, 35, 36], dtype=np.int64)
EXCLUDED_SOURCE = {'Ground', 'CC0_Eyes', 'CC0_Eyebrows',
                   'Lord_Helmet_Lips_Jan_27', 'Lord_Mace'}
LIMITS = ('Inclusive two-sided segment/triangle contact; no coplanar or '
          'closed-volume certificate. Base sheet only unless thickness '
          'surfaces are checked separately. Sampled phases are not continuous '
          'collision proof. No visual or author approval is inferred.')
_CROSSINGS = None


class GateFailure(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise GateFailure(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def array_sha(value):
    value = np.ascontiguousarray(value)
    h = hashlib.sha256()
    h.update(str(value.dtype).encode())
    h.update(str(value.shape).encode())
    h.update(value.tobytes())
    return h.hexdigest()


def contacts_function():
    global _CROSSINGS
    require(sha(CONTACT_HELPER) == CONTACT_SHA, 'Frozen triangle helper changed')
    if _CROSSINGS is None:
        spec = importlib.util.spec_from_file_location('r36_frozen_triangle_contact', CONTACT_HELPER)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _CROSSINGS = module.crossings
    return _CROSSINGS


def mesh_arrays(positions, triangles, label):
    positions, triangles = np.asarray(positions), np.asarray(triangles)
    require(positions.ndim == 2 and positions.shape[1] == 3 and len(positions) >= 3
            and np.isfinite(positions).all(), label + ': empty/nonfinite positions')
    require(triangles.ndim == 2 and triangles.shape[1] == 3 and len(triangles) > 0
            and np.issubdtype(triangles.dtype, np.integer), label + ': invalid/empty triangle selection')
    require(triangles.min() >= 0 and triangles.max() < len(positions), label + ': triangle index outside mesh')
    require(np.all(np.diff(np.sort(triangles, axis=1), axis=1) > 0), label + ': repeated vertex within triangle')
    return positions, triangles


def grid_contract(positions, triangles):
    require(positions.shape == (ROWS * COLS, 3), 'Cloth must be the complete1073-vertex29x37 sheet')
    require(triangles.shape == (2 * (ROWS - 1) * (COLS - 1), 3), 'Full sheet triangle selection is incomplete')
    rr, cc = triangles // COLS, triangles % COLS
    require(np.all(rr.max(1) - rr.min(1) == 1) and np.all(cc.max(1) - cc.min(1) == 1),
            'Triangle is outside the declared adjacent grid cells')
    cell = rr.min(1) * (COLS - 1) + cc.min(1)
    require(np.all(np.bincount(cell, minlength=(ROWS - 1) * (COLS - 1)) == 2),
            'Missing/duplicated grid cell triangles')
    order = np.argsort(cell, kind='stable')
    pairs = np.sort(triangles[order].reshape(-1, 2, 3), axis=2)
    for index, pair in enumerate(pairs):
        r, c = divmod(index, COLS - 1)
        a, b, d, e = r * COLS + c, r * COLS + c + 1, (r + 1) * COLS + c, (r + 1) * COLS + c + 1
        actual = {tuple(q) for q in pair.tolist()}
        require(actual in ({(a, b, e), (a, d, e)}, {(a, b, d), (b, d, e)}),
                'Cell triangulation has a hole or overlapping half at cell' + str(index))
    area = np.linalg.norm(np.cross(positions[triangles[:, 1]] - positions[triangles[:, 0]],
                                   positions[triangles[:, 2]] - positions[triangles[:, 0]]), axis=1)
    require(np.all(area > 1e-12), 'Cloth includes a collapsed triangle')


def normalize_surfaces(surfaces, expected_surface_names=None):
    require(isinstance(surfaces, dict) and len(surfaces) > 0, 'Missing/empty actual body inventory')
    require(all(isinstance(name, str) and name.strip() for name in surfaces), 'Unnamed actual surface')
    if expected_surface_names is not None:
        require(set(surfaces) == set(expected_surface_names), 'Actual body inventory differs from expected surfaces')
    normalized = {}
    for name, value in surfaces.items():
        if isinstance(value, dict):
            value = (value['positions'], value['triangles'])
        require(isinstance(value, (tuple, list)) and len(value) == 2, 'Bad surface arrays: ' + name)
        normalized[name] = mesh_arrays(*value, name)
    return normalized


def bounded_crossings(cloth_triangles, body_triangles, chunk=128):
    require(isinstance(chunk, int) and 1 <= chunk <= 512, 'Invalid broadphase chunk bound')
    crossing = contacts_function()
    pairs, broadphase_count = set(), 0
    for start in range(0, len(cloth_triangles), chunk):
        found, tested = crossing(cloth_triangles[start:start + chunk], body_triangles)
        pairs.update((a + start, b) for a, b in found)
        broadphase_count += tested
    return pairs, broadphase_count


def check_frame(positions, triangles, surfaces, *, pins=R36_PINS, frame=None,
                expected_surface_names=None, source_positions=None, source_pins=None,
                binding_declaration=None):
    """Return a strict PASS/REJECT receipt; invalid evidence raises GateFailure.

    surfaces maps every actual named collider to (world_positions, triangles).
    Call at input and every native review phase. Exact contact IDs are retained.
    A separate audit_binding() proves the spine target math; check_frame()
    records the fitted pin coordinates without claiming an actor audit.
    """
    positions, triangles = mesh_arrays(positions, triangles, 'cloth')
    grid_contract(positions, triangles)
    surfaces = normalize_surfaces(surfaces, expected_surface_names)
    pins = np.asarray(pins)
    require(pins.ndim == 1 and len(pins) > 0 and np.issubdtype(pins.dtype, np.integer)
            and pins.min() >= 0 and pins.max() < len(positions)
            and len(np.unique(pins)) == len(pins), 'Invalid/empty pin selection')
    upper = np.any(triangles < 6 * COLS, axis=1)
    require(upper.sum() == 6 * 2 * (COLS - 1), 'Upper strip/boundary is incomplete')
    objects = {}
    for name, (q, body_tri) in surfaces.items():
        pairs, broad = bounded_crossings(positions[triangles], q[body_tri])
        upper_pairs = {pair for pair in pairs if upper[pair[0]]}
        ids = sorted({int(i) for a, _ in pairs for i in triangles[a]})
        objects[name] = {'body_vertices': len(q), 'body_triangles': len(body_tri),
                         'body_positions_sha256': array_sha(q), 'body_triangles_sha256': array_sha(body_tri),
                         'broadphase_pairs_tested': broad, 'contact_pairs': len(pairs),
                         'upper_strip_pairs': len(upper_pairs), 'lower_only_pairs': len(pairs - upper_pairs),
                         'pairs': [list(pair) for pair in sorted(pairs)],
                         'upper_pairs': [list(pair) for pair in sorted(upper_pairs)],
                         'cloth_vertex_ids': ids, 'grid_rows': sorted({i // COLS for i in ids}),
                         'grid_columns': sorted({i % COLS for i in ids})}
    count = sum(item['contact_pairs'] for item in objects.values())
    upper_count = sum(item['upper_strip_pairs'] for item in objects.values())
    pin_record = {'pin_ids': pins.tolist(), 'initial_world_positions': positions[pins].tolist(),
                  'initial_world_positions_sha256': array_sha(positions[pins]),
                  'scope': 'New garment only; original actor and hidden source garment must remain immutable'}
    if source_positions is not None:
        source_positions = np.asarray(source_positions)
        require(source_positions.shape == positions.shape and np.isfinite(source_positions).all(),
                'Invalid source pin comparison')
        pin_record['pin_location_changed'] = not np.array_equal(positions[pins], source_positions[pins])
        pin_record['maximum_pin_relocation_m'] = float(np.linalg.norm(positions[pins] - source_positions[pins], axis=1).max())
    if source_pins is not None:
        pin_record['pin_selection_changed'] = not np.array_equal(pins, np.asarray(source_pins))
    if binding_declaration is not None:
        require(binding_declaration.get('status') == 'PASS'
                and binding_declaration.get('pin_ids') == pins.tolist()
                and binding_declaration.get('source_sha256') == SOURCE_SHA,
                'Binding declaration is absent/stale for the selected pins')
        require(binding_declaration.get('initial_pin_positions_sha256') == array_sha(positions[pins]),
                'Binding declaration refers to different fitted pin positions')
        pin_record['binding_declaration'] = binding_declaration
    return {'status': 'PASS' if not count else 'REJECT', 'frame': frame,
            'scope': 'Complete base-sheet contacts including all upper rows0..5 plus row5-to6 boundary',
            'positions_sha256': array_sha(positions), 'triangles_sha256': array_sha(triangles),
            'crossing_helper_sha256': CONTACT_SHA, 'cloth_vertices': len(positions),
            'cloth_triangles': len(triangles), 'upper_strip_triangles': int(upper.sum()),
            'surface_names': list(surfaces), 'surface_count': len(surfaces),
            'total_contact_pairs': count, 'total_upper_strip_pairs': upper_count,
            'objects': objects, 'pin_binding': pin_record, 'limits': LIMITS}


def audit_binding(initial_positions, pins, local_pin_coordinates, spine_transforms,
                  pin_targets, frame_ids, *, source_sha256=SOURCE_SHA, tolerance_m=1e-6,
                  garment_name='Lord_R36_Native_Cloth_Solver', bone='spine_03'):
    """Verify the complete recorded target sequence, without running Blender.

    Each spine_transform is rig.matrix_world @ spine_03.pose.matrix, captured
    from the protected actor at the recorded actual simulation/display phase.
    This validates submitted transforms/targets, not actor preservation.
    """
    require(source_sha256 == SOURCE_SHA and bone == 'spine_03', 'Unrecognized protected source/bone binding')
    initial, pins = np.asarray(initial_positions), np.asarray(pins)
    local, transforms, targets, frames = (np.asarray(v) for v in
                                          (local_pin_coordinates, spine_transforms, pin_targets, frame_ids))
    require(initial.shape == (ROWS * COLS, 3) and np.isfinite(initial).all(), 'Invalid binding initial garment')
    require(pins.ndim == 1 and len(pins) > 0 and np.issubdtype(pins.dtype, np.integer)
            and pins.min() >= 0 and pins.max() < len(initial) and len(np.unique(pins)) == len(pins), 'Invalid binding pin IDs')
    require(local.shape == (len(pins), 3) and np.isfinite(local).all(), 'Invalid bone-local fitted coordinates')
    require(transforms.ndim == 3 and transforms.shape[1:] == (4, 4) and len(transforms) > 0
            and np.isfinite(transforms).all(), 'Empty/nonfinite spine transforms')
    require(frames.shape == (len(transforms),) and np.isfinite(frames).all()
            and (len(frames) == 1 or np.all(np.diff(frames) > 0)), 'Missing/repeated binding sample phases')
    require(targets.shape == (len(transforms), len(pins), 3) and np.isfinite(targets).all(), 'Empty/nonfinite target sequence')
    require(np.allclose(transforms[:, 3], [0, 0, 0, 1], atol=1e-8, rtol=0), 'Non-affine target transforms')
    require(isinstance(tolerance_m, (float, int)) and 0 < tolerance_m <= 1e-5, 'Invalid binding tolerance')
    expected = np.einsum('fij,pj->fpi', transforms[:, :3, :3], local) + transforms[:, None, :3, 3]
    target_error = float(np.linalg.norm(expected - targets, axis=2).max())
    initial_error = float(np.linalg.norm(expected[0] - initial[pins], axis=1).max())
    require(target_error <= tolerance_m and initial_error <= tolerance_m, 'Actual pin targets differ from recorded spine binding')
    return {'status': 'PASS', 'new_garment': True, 'garment_name': garment_name,
            'source_sha256': source_sha256, 'bone': bone, 'pin_ids': pins.tolist(),
            'initial_pin_positions_sha256': array_sha(initial[pins]),
            'bone_local_coordinates': local.tolist(), 'bone_local_coordinates_sha256': array_sha(local),
            'spine_transforms_sha256': array_sha(transforms), 'pin_targets_sha256': array_sha(targets),
            'sample_frames': frames.tolist(), 'native_samples_checked': len(frames),
            'maximum_target_error_m': target_error, 'maximum_initial_binding_error_m': initial_error,
            'tolerance_m': tolerance_m, 'original_body_immutable': True, 'old_cloth_immutable': True,
            'limits': 'Target arithmetic only; protected actor source and actual saved replay preservation are separate checks.'}


def load_frozen_surfaces(capture, inventory):
    """Decode the R35 source capture's full visible inventory without reindexing."""
    inv = json.loads(Path(inventory).read_text())
    require(inv.get('source_sha256') == SOURCE_SHA and inv.get('frame') == 240, 'Frozen source identity/phase mismatch')
    names = [o for o in inv['objects'] if o['type'] == 'MESH' and o['visible']
             and o['name'] not in EXCLUDED_SOURCE]
    require(len(names) > 0 and len({o['name'] for o in names}) == len(names), 'Empty/ambiguous frozen source inventory')
    surfaces, documented_empty = {}, []
    for index, item in enumerate(names):
        pkey, tkey = 'world_' + str(index), 'triangles_' + str(index)
        if pkey not in capture or tkey not in capture:
            require(pkey not in capture and tkey not in capture
                    and item.get('evaluated_count') == [0, 0], 'Missing actual frozen surface: ' + item['name'])
            documented_empty.append(item['name'])
            continue
        surfaces[item['name']] = mesh_arrays(capture[pkey], capture[tkey], item['name'])
    normalize_surfaces(surfaces)
    return surfaces, documented_empty


def frozen_r35_red(source_capture, candidate_input, inventory):
    with np.load(source_capture, allow_pickle=False) as data:
        source = {key: data[key] for key in data.files}
    with np.load(candidate_input, allow_pickle=False) as data:
        candidate = {key: data[key] for key in data.files}
    require(np.array_equal(candidate['faces'], source['faces']), 'Frozen candidate faces differ from source capture')
    surfaces, empty = load_frozen_surfaces(source, inventory)
    report = check_frame(candidate['positions'], source['triangles'], surfaces,
                         pins=candidate['pins'], frame=240, source_positions=source['positions'], source_pins=source['pins'])
    report.update(source_capture_sha256=sha(source_capture), candidate_input_sha256=sha(candidate_input),
                  inventory_sha256=sha(inventory), documented_empty_source_objects=empty,
                  explicit_excluded_source_objects=sorted(EXCLUDED_SOURCE), source_sha256=SOURCE_SHA)
    return report


def main():
    parser = argparse.ArgumentParser(description='Reproduce strict R35 RED from immutable array evidence')
    parser.add_argument('--source-capture', type=Path, required=True)
    parser.add_argument('--candidate-input', type=Path, required=True)
    parser.add_argument('--inventory', type=Path, required=True)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    try:
        report = frozen_r35_red(args.source_capture, args.candidate_input, args.inventory)
    except (GateFailure, KeyError, ValueError, OSError, TypeError) as error:
        report = {'status': 'REJECT_INVALID_EVIDENCE', 'reason': str(error)}
    if args.out:
        require(not args.out.exists(), 'Refusing to overwrite prior evidence')
        args.out.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({key: report[key] for key in ('status', 'total_contact_pairs', 'total_upper_strip_pairs') if key in report}, indent=2))
    return 0 if report['status'] == 'PASS' else 2


if __name__ == '__main__':
    raise SystemExit(main())
