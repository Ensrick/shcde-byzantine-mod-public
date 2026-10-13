"""Prepare a separate uniform freeze driver, retaining earlier R37 drivers."""
import ast
import hashlib
import json
from pathlib import Path

OWN = Path(__file__).resolve().parent
PARENT = OWN.parent / 'freeze_audits.py'
EXPECTED = '22c7a79a3ed748d8b7b815c99aaf66bdde3b97695d3fa6a9b42de76c4b43b4cf'
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(PARENT) == EXPECTED
text = PARENT.read_text()


def replace_once(old, new):
    global text
    assert text.count(old) == 1, (old, text.count(old))
    text = text.replace(old, new)


replace_once('REPO = OWN.parents[4]', 'REPO = OWN.parents[5]')
replace_once("sys.path[:0] = [str(OWN), str(PRIOR), str(OLD)]", "UNIFORM = REPO / 'art/lord/varangian_base/walk_cloak_r37/uniform_input_v1'\nsys.path[:0] = [str(OWN), str(UNIFORM), str(PRIOR), str(OLD)]")
replace_once('import contact_gate_bilinear as cg', 'import contact_gate_uniform as cg')
replace_once("for branch in ('damped_v1', 'air_drag_v1')", "for branch in ('uniform_v1',)")
replace_once("07f65358650d365c91b73161e111fa4d855a00bcc0d4d1a43ee186e33682f864", "ec0f9e65202df47ae39ec071723ed5028d44d6b8747189948f1838469979913f")
replace_once("setup['physical_grid'] == [60, 73] and setup['physical_upper_intervals'] == 36", "setup['physical_grid'] == [88, 37] and setup['physical_upper_intervals'] == 18")
replace_once("str(PRIOR / 'contact_gate_bilinear.py'): '9a1b9e80d970affd33a489fcb38f0ce7c4e6ca7fefda16632ad39d6876ac219b'", "str(UNIFORM / 'contact_gate_uniform.py'): '6d191f57d193567fc79f6e90134e94842f376d1aad7ab2b20af3ad630fcddd3d'")
replace_once("str(PRIOR / 'fixed_triangle_connectivity.py'): '77c0c89c413988d79b8a52bed7859137fdbf5ee425408a9ececfeacc122627eb'", "str(UNIFORM / 'fixed_triangle_connectivity.py'): '644ef8a542b8eba798ecc92210bb30fedcfb36d1477625584977165919d3ef1f'")
replace_once("('audit_focused_damped.py', 'audit_original_static.py')", "('audit_focused_uniform.py', 'audit_original_static.py')")
replace_once("(build['native_steps'], 4380, 3)", "(build['native_steps'], 3256, 3)")
replace_once("    with np.load(input_path, allow_pickle=False) as data:\n        tri =", "    gate_path = args.input_root / 'exact_gate.json'\n    assert sha(gate_path) == '2ae761dfe06dd439fe03cace454aae8a82b789182587bb5e1c8c11319345ee51'\n    input_gate = json.loads(gate_path.read_text())\n    assert input_gate['status'] == 'PASS' and input_gate['input_sha256'] == sha(input_path)\n    assert input_gate['total_contact_pairs'] == 0 and input_gate['surface_count'] == 34\n    assert input_gate['actual_shell']['status'] == 'PASS' and input_gate['actual_shell']['total_contact_pairs'] == 0\n    assert input_gate['actual_shell']['vertices'] == 6512 and input_gate['actual_shell']['triangles'] == 13020\n    assert input_gate['actual_shell']['sheet_triangles'] == 12528 and input_gate['actual_shell']['rim_triangles'] == 492\n    assert not input_gate['actual_shell']['contact_exemptions']\n    assert sha(UNIFORM / 'check_input.py') == input_gate['recipe_sha256'] == 'b353c09962af458ec8fe3d2d3c866915f4695c14d5e4f2399d9c8480f0811afe'\n    with np.load(input_path, allow_pickle=False) as data:\n        tri =")
replace_once("              'input_sha256': sha(input_path), 'input_fixed_connectivity': tri,", "              'input_sha256': sha(input_path), 'input_fixed_connectivity': tri,\n              'input_gate_sha256': sha(gate_path), 'input_gate_actual_source_phase240': 'PASS full base/shell/rim all34 actual source readbacks',")
ast.parse(text)
target = OWN / 'freeze_audits.py'
with target.open('x', encoding='utf-8', newline='\n') as output:
    output.write(text)
receipt = {'status': 'NEW UNIFORM FREEZE DRIVER PREPARED ONLY; CANDIDATE FREEZE PENDING',
           'parent_driver_sha256': EXPECTED, 'driver_sha256': sha(target),
           'source_recaptures': 0, 'native_runs': 0, 'saves': 0,
           'limits': 'Preparation is not saved-candidate/contact/static verification, motion quality or author acceptance.'}
with (OWN / 'FREEZE_PREPARATION.json').open('x', encoding='utf-8', newline='\n') as output:
    output.write(json.dumps(receipt, indent=2) + '\n')
print(json.dumps(receipt, indent=2))
