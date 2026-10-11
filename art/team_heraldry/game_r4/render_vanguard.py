"""Pinned installed R135/R138 action routes with isolated R3 shield materials."""
import argparse
import importlib.util
import json
import sys
import types
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
UNIT = ROOT / 'art/vanguard'
p = argparse.ArgumentParser()
p.add_argument('--bank', choices=('gold', 'white'), required=True)
p.add_argument('--shape', choices=('kite', 'triangular'), required=True)
p.add_argument('--output', type=Path, required=True)
a, extra = p.parse_known_args(sys.argv[sys.argv.index('--') + 1:])
sys.path.insert(0, str(UNIT / 'game_ready_r138'))
sp = importlib.util.spec_from_file_location('r4_vanguard_colors', HERE.parent / 'color_standard_r3/materials.py')
cal = importlib.util.module_from_spec(sp)
sp.loader.exec_module(cal)
edits = []
def field(scope, pattern):
    if a.shape == 'triangular':
        gear = scope['triangle_gear']
        mats = list(gear.objects['board'].data.materials)
        paint = list(gear.objects['paint'].data.materials)
    else:
        mats = list(bpy.data.objects['Vanguard_Kite_Shield'].data.materials)
        paint = mats
    _, receipt = cal.apply('Vanguard', mats, a.shape)
    receipt['full_strength_mask'] = cal.full_strength(mats)
    edits.append(receipt)
    if a.bank == 'white':
        edits.extend(p.receipt() for p in cal.art.apply('Vanguard', pattern['key'], paint, shape=a.shape))

hooks = types.ModuleType('r4_vanguard_hooks')
hooks.field = field
sys.modules[hooks.__name__] = hooks
original_read = Path.read_text
base_path = (UNIT / 'game_ready_r135/render.py').resolve()
plan_arg = Path(extra[extra.index('--plan') + 1])
original_plan = json.loads(plan_arg.read_bytes())
def read(path, *args, **kwargs):
    code = original_read(path, *args, **kwargs)
    if path.resolve() == base_path:
        before = "plan=json.loads(Path(a.plan).read_text());O=Path(plan['output'])"
        assert code.count(before) == 1
        code = code.replace(before, before + '\nO=Path(' + repr(str(a.output)) + ')')
        before = ' paint.set_pattern(pattern);paint.set_team(None)'
        assert code.count(before) == 1
        code = code.replace(before, before + "\n sys.modules['r4_vanguard_hooks'].field(globals(),pattern)")
    return code
Path.read_text = read
group = extra[extra.index('--group') + 1]
if a.shape == 'triangular':
    filename = UNIT / 'game_ready_r138/render_triangle.py'
else:
    filename = UNIT / ('game_ready_r138/render_dig_optional.py' if group == 'dig' else 'game_ready_r135/render.py')
sys.argv = [sys.argv[0], '--', *extra]
# Dig's existing proof stays bound to its immutable original plan/source.
# Only its output location changes for this material-only successor.
if group == 'dig':
    proof = Path(original_plan['output']) / 'native_facing.json'
    assert proof.exists()
    # The existing dig adapter builds a string after reading the base provider.
    import render_dig_optional
    old_adapted = render_dig_optional.adapted
    def adapted():
        code = old_adapted()
        old = "check=json.loads((O/'native_facing.json').read_text())"
        assert code.count(old) == 1
        return code.replace(old, 'check=json.loads(Path(' + repr(str(proof)) + ').read_text())')
    render_dig_optional.adapted = adapted
if group == 'dig' and a.shape == 'kite':
    code = render_dig_optional.adapted()
    filename = UNIT / 'game_ready_r137/render_dig.py'
else:
    code = filename.read_text()
exec(compile(code, str(filename), 'exec'), {'__file__': str(filename), '__name__': '__main__'})
assert edits
a.output.mkdir(parents=True, exist_ok=True)
(a.output / (group + '_' + extra[extra.index('--patterns') + 1] + '_source_colors.json')).write_text(json.dumps({'bank': a.bank, 'shape': a.shape, 'edits': edits}, indent=2) + '\n')
