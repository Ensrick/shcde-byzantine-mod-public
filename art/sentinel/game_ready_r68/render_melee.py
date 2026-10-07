"""Dense, forward-only samples of the unchanged approved R51/R53 actions.

Review defaults to four facings, one shield pattern. --all-facings exports
eight facings after review; no installed asset is written by this recipe.
"""
from pathlib import Path
import sys, types

ROOT = Path(__file__).resolve().parents[3]
base = ROOT / 'art/sentinel/game_ready_r66/render.py'
code = base.read_text()
for old, new in (
    ("'chop':6,'sweep':3", "'chop':64,'sweep':88"),
    ("if b=='chop':u=(0,.20,.38,.48,.59,1)[p]", "if b=='chop':u=p/(n-1)"),
    ("if b=='sweep':u=(0,.55,1)[p]", "if b=='sweep':u=p/(n-1)"),
):
    assert code.count(old) == 1, ('R66 renderer changed', old)
    code = code.replace(old, new)
m = types.ModuleType('sentinel_r68_export')
m.__file__ = str(base)
exec(compile(code, str(base), 'exec'), m.__dict__)
all_facings = '--all-facings' in sys.argv
if all_facings: sys.argv.remove('--all-facings')
def frames(block):
    assert block in ('chop', 'sweep')
    count, first = (64, 14336) if block == 'chop' else (88, 14848)
    for phase in range(count):
        for facing in (range(8) if all_facings else (3, 1, 2, 7)):
            yield phase, facing, False, first + phase * 8 + facing
m.slots.frames = frames
m.main()
