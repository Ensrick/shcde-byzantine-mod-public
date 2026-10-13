"""New uniform-grid saved audit; preserved older drivers/helpers remain unchanged."""
import ast
import hashlib
import json
import re
from pathlib import Path

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[5]
PARENT = OWN.parent / 'audit_focused_damped.py'
EXPECTED = 'd096ea285d78338d695aeefb86e6789ac8a3bc9904434c17f797c71bef280c7b'
UNIFORM = REPO / 'art/lord/varangian_base/walk_cloak_r37/uniform_input_v1'
GATE_SHA = '6d191f57d193567fc79f6e90134e94842f376d1aad7ab2b20af3ad630fcddd3d'
FIXED_SHA = '644ef8a542b8eba798ecc92210bb30fedcfb36d1477625584977165919d3ef1f'
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(PARENT) == EXPECTED
assert sha(UNIFORM / 'contact_gate_uniform.py') == GATE_SHA
assert sha(UNIFORM / 'fixed_triangle_connectivity.py') == FIXED_SHA
text = PARENT.read_text()


def replace_once(old, new):
    global text
    assert text.count(old) == 1, (old, text.count(old))
    text = text.replace(old, new)


replace_once('Focused root-selected R37 cape', 'Focused root-selected R37 uniform88x37 cape')
replace_once('REPO = OWN.parents[4]', 'REPO = OWN.parents[5]')
replace_once("sys.path[:0] = [str(OWN), str(PRIOR), str(OLD)]", "UNIFORM = REPO / 'art/lord/varangian_base/walk_cloak_r37/uniform_input_v1'\nsys.path[:0] = [str(OWN), str(UNIFORM), str(PRIOR), str(OLD)]")
replace_once('import contact_gate_bilinear as cg', 'import contact_gate_uniform as cg')
replace_once('9a1b9e80d970affd33a489fcb38f0ce7c4e6ca7fefda16632ad39d6876ac219b', GATE_SHA)
replace_once('77c0c89c413988d79b8a52bed7859137fdbf5ee425408a9ececfeacc122627eb', FIXED_SHA)
text = text.replace('DENSE_GATE_SHA', 'UNIFORM_GATE_SHA').replace('dense_gate_sha256', 'uniform_gate_sha256')
replace_once("for branch in ('damped_v1', 'air_drag_v1')", "for branch in ('uniform_v1',)")
assert text.count("(PRIOR / 'contact_gate_bilinear.py')") == 2
text = text.replace("(PRIOR / 'contact_gate_bilinear.py')", "(UNIFORM / 'contact_gate_uniform.py')")
assert text.count("(PRIOR/'fixed_triangle_connectivity.py')") == 2
text = text.replace("(PRIOR/'fixed_triangle_connectivity.py')", "(UNIFORM/'fixed_triangle_connectivity.py')")
replace_once("        assert cap.sha(input_root / 'input.npz') == setup['input_sha256'] == build['input_sha256']", "        assert cap.sha(input_root / 'input.npz') == setup['input_sha256'] == build['input_sha256'] == 'ec0f9e65202df47ae39ec071723ed5028d44d6b8747189948f1838469979913f'")
for old, new, expected_count in [('4380', '3256', 4), ('8760', '6512', 1), ('17516', '13020', 1), ('16992', '12528', 1), ('524', '492', 1)]:
    pattern = r'(?<![0-9a-zA-Z])' + old + r'(?![0-9a-zA-Z])'
    assert len(re.findall(pattern, text)) == expected_count, (old, len(re.findall(pattern, text)))
    text = re.sub(pattern, new, text)
text = text.replace('bilinear2mm', 'uniform2mm').replace('Saved bilinear UV', 'Saved uniform UV')
replace_once("        source_uv_sha = hashlib.sha256(input_arrays['uv'].astype(np.float32).tobytes()).hexdigest()", "        rest_receipt = audit_fitted_rest(input_arrays)\n        write(out / 'fitted_rest_preservation.json', rest_receipt)\n        summary['fitted_rest_preservation'] = rest_receipt\n        source_uv_sha = hashlib.sha256(input_arrays['uv'].astype(np.float32).tobytes()).hexdigest()")
rest_function = '''\n\ndef audit_fitted_rest(actual):
    """Independent original-knot and exact per-face refinement check; no Blender writes."""
    base_path = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r36/input_dense18_v1/input.npz')
    assert cap.sha(base_path) == '988fcded208ac9a3a560c647b5018c5653747b35858d93a21f2ef624067e0e5b'
    with np.load(base_path, allow_pickle=False) as base:
        assert set(actual.files) == set(base.files), 'Source/input array inventory differs'
        original = base['positions'].reshape(42, 37, 3)
        row_map = [(r, 0) for r in range(19)] + [(18 + i // 3, i % 3) for i in range(1, 70)]
        expected_rows = []
        for row, third in row_map:
            expected_rows.append(original[row] if third == 0 else ((3 - third) * original[row] + third * original[row + 1]) / 3)
        expected = np.asarray(expected_rows, dtype=base['positions'].dtype).reshape(3256, 3)
        assert np.array_equal(actual['positions'], expected), 'Uniform fit is not exact source-surface interpolation'
        original_indices = np.asarray([(r if r <= 18 else 18 + 3 * (r - 18)) * 37 + c for r in range(42) for c in range(37)], np.int64)
        assert np.array_equal(actual['positions'][original_indices], base['positions']), 'Original1554 fitted knots moved'
        assert np.array_equal(actual['pins'], base['pins']) and np.array_equal(actual['pins'], cg.REFERENCE_PINS)
        assert np.array_equal(actual['positions'][actual['pins']], base['positions'][base['pins']])
        original_uv = base['uv'].reshape(41, 36, 4, 2)
        expected_uv = []
        for new_row in range(87):
            row, third = row_map[new_row]
            end_row, end_third = row_map[new_row + 1]
            start, end = third / 3, end_row - row + end_third / 3
            for column in range(36):
                chart = original_uv[row, column]
                expected_uv.extend([chart[0] if start == 0 else (1 - start) * chart[0] + start * chart[3],
                                    chart[1] if start == 0 else (1 - start) * chart[1] + start * chart[2],
                                    chart[2] if end == 1 else (1 - end) * chart[1] + end * chart[2],
                                    chart[3] if end == 1 else (1 - end) * chart[0] + end * chart[3]])
        assert np.array_equal(actual['uv'], np.asarray(expected_uv, dtype=base['uv'].dtype)), 'Original per-face UV refinement differs'
        unchanged = {name: cg.array_sha(base[name]) for name in base.files if name not in {'positions', 'faces', 'triangles', 'pins', 'uv'}}
        assert all(np.array_equal(actual[name], base[name]) for name in unchanged), 'Original equipped input arrays changed'
        return {'status': 'EXACT FITTED SOURCE SURFACE/ORIGINAL1554 KNOTS/UV CHARTS',
                'base_input_sha256': cap.sha(base_path), 'original_fitted_knots_exact': 1554,
                'new_interpolated_vertices': 3256, 'original_anchor_coordinates_exact': 8,
                'original_pin_ids_unchanged': cg.REFERENCE_PINS.tolist(), 'original_knots_map_sha256': cg.array_sha(original_indices),
                'per_face_uv_values': int(np.asarray(expected_uv).size), 'unchanged_source_array_sha256': unchanged,
                'limit': 'Rest/input only, not physical mass calibration or native temporal/visual proof.'}
'''
replace_once('\ndef main():', rest_function + '\n\ndef main():')
ast.parse(text)
target = OWN / 'audit_focused_uniform.py'
with target.open('x', encoding='utf-8', newline='\n') as output:
    output.write(text)
receipt = {'status': 'NEW UNIFORM FOCUSED DRIVER PREPARED ONLY; NO BLENDER JOB',
           'parent_driver_sha256': EXPECTED, 'driver_sha256': sha(target),
           'uniform_gate_sha256': GATE_SHA, 'fixed_checker_sha256': FIXED_SHA,
           'input_sha256': 'ec0f9e65202df47ae39ec071723ed5028d44d6b8747189948f1838469979913f',
           'source_recaptures': 0, 'native_runs': 0, 'saves': 0,
           'required_shell': {'vertices': 6512, 'triangles': 13020, 'fixed_sheet_triangles': 12528, 'rim_triangles': 492},
           'limits': 'Preparation is not native/contact verification, weight naturalness, loop or author acceptance.'}
with (OWN / 'FOCUSED_PREPARATION.json').open('x', encoding='utf-8', newline='\n') as output:
    output.write(json.dumps(receipt, indent=2) + '\n')
print(json.dumps(receipt, indent=2))
