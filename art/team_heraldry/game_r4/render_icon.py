"""Existing read-only Icon Bearer production route with source material edits."""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
TOOLS = ROOT / 'runtime/preview/tools'
p = argparse.ArgumentParser()
p.add_argument('--bank', choices=('gold', 'white'), required=True)
p.add_argument('--out', type=Path, required=True)
a, extra = p.parse_known_args(sys.argv[sys.argv.index('--') + 1:])
sys.path[:0] = [str(TOOLS), str(ROOT / 'art/hoplite/actions'), str(ROOT / 'art/tools')]
sp = importlib.util.spec_from_file_location('r4_icon_colors', HERE.parent / 'color_standard_r3/materials.py')
cal = importlib.util.module_from_spec(sp)
sp.loader.exec_module(cal)
import unit_icon_bearer_final as base

original = base.Posing.neutral_team
receipts = []
def neutral(self):
    original(self)
    _, receipt = cal.apply('IconBearer')
    receipts.append(receipt)
    if a.bank == 'white':
        receipts.extend(p.receipt() for p in cal.art.apply('IconBearer', 'eagle', cal.bpy.data.materials))
base.Posing.neutral_team = neutral
path = TOOLS / 'render_identity_sprites.py'
sys.argv = [sys.argv[0], '--', '--out', str(a.out), *extra]
exec(compile(path.read_text(), str(path), 'exec'), {'__file__': str(path), '__name__': '__main__'})
(a.out / 'r4_source_colors.json').write_text(json.dumps({'bank': a.bank, 'edits': receipts}, indent=2) + '\n')
