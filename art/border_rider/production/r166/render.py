"""Derive only the changed 3D layer; retain frozen R164 camera/evaluation guards.

Coats change lower beauty only. Shield patterns change upper beauty and its 3D
material-ID mask. All geometry/shadows/pivots are inherited from the same exact
base action, avoiding 42 duplicate whole-horse/rider combination banks.
"""
import hashlib
import json
from pathlib import Path
import sys

O = Path(__file__).resolve().parent
R = O.parents[3]
S = O.parent / 'r164'
args = sys.argv[sys.argv.index('--') + 1:]
validate_only = '--validate' in args
args = [arg for arg in args if arg != '--validate']
family, key, action = args
plan = json.loads((O / 'plan.json').read_bytes())
assert key in plan['coats' if family == 'coat' else 'shields']
base = S / '_work/raw' / action / 'frames.json'
receipt = json.loads(base.read_bytes())
assert receipt['complete'] and receipt['input_sha256'] == next(a['candidate_sha256'] for a in plan['actions'] if a['id'] == action)
out = O / '_work/raw' / family / key / action
assert not out.exists() or not any(out.iterdir()), 'Preserve an unreceipted partial variant instead of overwriting it'
source = S / 'render.py'
code = source.read_text()
load = 'bpy.ops.wm.open_mainfile(filepath=str(path));sc=bpy.context.scene'
assert code.count(load) == 1
code = code.replace(load, load + "\nsc.frame_set(math.floor(row['source_phases'][0]),subframe=row['source_phases'][0]%1);bpy.context.view_layer.update()\nimport importlib.util\nvs=importlib.util.spec_from_file_location('br_r166_materials',VARIANT_ROOT/'materials.py')\nvm=importlib.util.module_from_spec(vs);vs.loader.exec_module(vm)\nvariant_report=vm.apply(R,VARIANT_FAMILY,VARIANT_KEY)")
old_out = "out=O/'_work'/('proof' if 'proof' in args else 'batched_benchmark' if benchmark else 'raw')/block;out.mkdir(parents=True,exist_ok=True)"
assert code.count(old_out) == 1
code = code.replace(old_out, 'out=VARIANT_OUTPUT;out.mkdir(parents=True,exist_ok=True)')
begin = code.index('# Capture precisely the original shadow/bounds once.')
end = code.index('# Keep each material configuration across all phases/facings,')
code = code[:begin] + '''
# Appearance-only layer capture. Existing complete base proves identical source
# geometry/camera bounds. Its shadow files are referenced, never recopied here.
base_record=json.loads(BASE_RECEIPT.read_bytes())
assert base_record['input_sha256']==row['candidate_sha256']
assert base_record['inputs_sha256']==sha(O/'inputs.json')
records=[dict(f,images={}) for f in base_record['frames']]
by_key={r['key']:r for r in records}
''' + code[end:]
passes = "for layer,ids in (('lower',False),('upper',False),('lower',True),('upper',True)):"
assert code.count(passes) == 1
code = code.replace(passes, "for layer,ids in " + ("(('lower',False),):" if family == 'coat' else "(('upper',False),('upper',True)):") )
sys.argv = ['blender', '--', action]
compiled = compile(code, str(source), 'exec')
if validate_only:
    print('PASS wrapper compilation only; no Blender or render:', family, key, action)
    raise SystemExit(0)
scope = dict(__file__=str(source), VARIANT_ROOT=O,
     VARIANT_FAMILY=family, VARIANT_KEY=key, VARIANT_OUTPUT=out, BASE_RECEIPT=base)
exec(compiled, scope)
p = out / 'frames.json'
result = json.loads(p.read_bytes())
result.update(variant_family=family, variant_key=key, changed_layer='lower' if family == 'coat' else 'upper',
              material_report=scope['variant_report'],
              base_receipt_sha256=hashlib.sha256(base.read_bytes()).hexdigest(),
              variant_renderer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              material_adapter_sha256=hashlib.sha256((O / 'materials.py').read_bytes()).hexdigest(),
              injected_recipe_sha256=hashlib.sha256(code.encode()).hexdigest())
p.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
