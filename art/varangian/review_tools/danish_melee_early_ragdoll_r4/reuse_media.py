"""Run the stable review packaging stages against this candidate."""
from pathlib import Path
import runpy
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import TOOLS

stage = sys.argv[-1]
assert stage in {'prepare', 'encode', 'package'}
path = TOOLS.parent/'danish_melee_soft_arms_r2'/f'{stage}.py'
if stage == 'package':
    source = path.read_text(encoding='utf-8')
    assert source.count("'checks.json'") == 1
    exec(compile(source.replace("'checks.json'", "'saved_checks.json'"), str(path), 'exec'))
else:
    runpy.run_path(str(path), run_name='__main__')
