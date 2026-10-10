"""Experimental production renderer with exact source-scene import only.

Every other statement executes from the pinned original renderer. This adapter
must pass actual source pixel, geometry and mask equivalence before production.
"""
import argparse, ast, json, re, sys
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import scene_loader

args = sys.argv[sys.argv.index('--')+1:]
ap = argparse.ArgumentParser(add_help=False)
ap.add_argument('--plan', required=True)
ap.add_argument('--group', required=True)
ap.add_argument('--patterns', default='all')
a, _ = ap.parse_known_args(args)
plan = json.loads(Path(a.plan).read_text())
assert a.patterns != 'all', 'Use one pattern per bounded process'
log = Path('C:/CodexArtWork/vanguard-game-r135/logs')/(a.group+'_'+a.patterns+'_render_single.log')
# Resolve the original native scene from a completed log of this same action.
if not log.is_file() or log.stat().st_size == 0:
    candidates = list(log.parent.glob(a.group+'_*_render_single.log'))
else:
    candidates = [log]
names = set()
for p in candidates:
    with p.open(encoding='utf-8', errors='replace') as stream:
        for line in stream:
            hit = re.search(r'\| ([^|]+), ViewLayer \|', line)
            if hit:
                names.add(hit.group(1)); break
assert len(names) == 1, ('Exact original scene unavailable/ambiguous', a.group, names)
native_name = names.pop()
original = H.parent/'game_ready_r135/render.py'
tree = ast.parse(original.read_text())
class LoadOnly(ast.NodeTransformer):
    count = 0
    def visit_Expr(self, node):
        if isinstance(node.value, ast.Call) and ast.unparse(node.value.func) == 'bpy.ops.wm.open_mainfile':
            assert ast.unparse(node.value) == "bpy.ops.wm.open_mainfile(filepath=g['scene'])"
            self.count += 1
            return ast.copy_location(ast.parse("scene_loader.load(Path(g['scene']), g['action'], native_name)").body[0], node)
        return self.generic_visit(node)
adapter = LoadOnly(); tree = adapter.visit(tree); assert adapter.count == 1
ast.fix_missing_locations(tree)
exec(compile(tree, str(original), 'exec'), {
    '__file__': str(original), '__name__': '__main__',
    'scene_loader': scene_loader, 'native_name': native_name})
