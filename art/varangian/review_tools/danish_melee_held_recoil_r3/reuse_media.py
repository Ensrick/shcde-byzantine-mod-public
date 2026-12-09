"""Reuse the R2 review publish stages with R3 paths and receipts."""
from pathlib import Path
import runpy
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import TOOLS

stage = sys.argv[-1]
assert stage in {'prepare', 'encode', 'package'}
runpy.run_path(str(TOOLS.parent / 'danish_melee_soft_arms_r2' / f'{stage}.py'), run_name='__main__')
