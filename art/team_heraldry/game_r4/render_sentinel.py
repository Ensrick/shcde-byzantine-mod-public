"""Preserve R66/67/70/72/77/82 motion; calibrate only the actual shield field."""
import argparse
import importlib.util
import json
import sys
import types
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
UNIT = ROOT / 'art/sentinel'
p = argparse.ArgumentParser()
p.add_argument('--route', choices=('r66', 'r67', 'r70', 'r72', 'r77', 'r82'), required=True)
p.add_argument('--bank', choices=('gold', 'white'), required=True)
p.add_argument('--audit', type=Path, required=True)
a, extra = p.parse_known_args(sys.argv[sys.argv.index('--') + 1:])
sp = importlib.util.spec_from_file_location('r4_sentinel_colors', HERE.parent / 'color_standard_r3/materials.py')
cal = importlib.util.module_from_spec(sp)
sp.loader.exec_module(cal)
edits = []
def field(board, item):
    mats = list(dict.fromkeys(board.data.materials[f.material_index] for f in board.data.polygons))
    _, receipt = cal.apply('Sentinel', mats)
    edits.append(receipt)
    if a.bank == 'white':
        edits.extend(p.receipt() for p in cal.art.apply('Sentinel', item['key'], mats))

hooks = types.ModuleType('r4_sentinel_hooks')
hooks.field = field
sys.modules[hooks.__name__] = hooks
original_read = Path.read_text
base_path = (UNIT / 'game_ready_r66/render.py').resolve()
def read(path, *args, **kwargs):
    code = original_read(path, *args, **kwargs)
    if path.resolve() == base_path:
        old = '    return item\n\nclass Mask:'
        new = "    sys.modules['r4_sentinel_hooks'].field(board,item)\n" + old
        assert code.count(old) == 1
        code = code.replace(old, new)
        if a.route != 'r82':
            # Materials alone change. Reuse the immutable, approved evaluated
            # poses/bounds/shadow meshes even for the first pattern. All original
            # source, camera, render, mask and rendered-pose checks still run.
            canonical = {'r66': 'sentinel_game_ready_r66',
                         'r67': 'sentinel_game_ready_r67',
                         'r70': 'sentinel_game_ready_r70',
                         'r72': 'sentinel_axe_acceleration_r71',
                         'r77': 'sentinel_game_ready_r77'}[a.route]
            old = "    if args.pattern>1:\n        base=args.out.parent/'pattern_1'/'raw'/args.block\n"
            new = ("    if True:\n        base=args.out.parent/'pattern_1'/'raw'/args.block\n"
                   + f"        base=Path('D:/CodexArtReviews/{canonical}/pattern_1/raw')/args.block\n")
            assert code.count(old) == 1
            code = code.replace(old, new)
    return code
Path.read_text = read
filename = UNIT / ('game_ready_' + a.route) / ('render_sweep.py' if a.route == 'r67' else 'render.py')
code = filename.read_text()
if a.route == 'r82':
    old = "for name in ('Sentinel_Bow','Sentinel_B3_String'):"
    assert code.count(old) == 1
    code = code.replace(old, "sys.modules['r4_sentinel_hooks'].field(board,item)\n" + old)
sys.argv = [sys.argv[0], '--', *extra]
exec(compile(code, str(filename), 'exec'), {'__file__': str(filename), '__name__': '__main__'})
assert edits
a.audit.write_text(json.dumps({'bank': a.bank, 'route': a.route, 'edits': edits}, indent=2) + '\n')
