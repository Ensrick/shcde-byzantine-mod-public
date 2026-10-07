"""Resample the approved R53 action into six forward native alternate entries.

No rig/action/appearance edits. R66's guard/late-followthrough/guard sampling
missed the cut. Contact is entry four, as in the native Archer counter.
"""
from pathlib import Path
import types
ROOT = Path(__file__).resolve().parents[3]
base = ROOT / 'art/sentinel/game_ready_r66/render.py'
code = base.read_text().replace("'sweep':3", "'sweep':6").replace(
    "if b=='sweep':u=(0,.55,1)[p]",
    "if b=='sweep':u=(0,.20,.32,.37,.43,1)[p]")
assert code != base.read_text()
m = types.ModuleType('sentinel_r67_export')
m.__file__ = str(base)
exec(compile(code, str(base), 'exec'), m.__dict__)
def frames(block):
    assert block == 'sweep'
    for phase in range(6):
        for facing in range(8):
            yield phase, facing, False, 840 + phase * 8 + facing
m.slots.frames = frames
m.main()
