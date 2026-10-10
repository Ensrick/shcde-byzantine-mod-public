"""Reuse inspected full-source semantic preservation check with owned paths."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
original=ROOT/'art/varangian/review_tools/sword_remaining_overnight_r1/asset_checks.py'
record('asset_check_dependency.json',{'path':original.relative_to(ROOT).as_posix(),'sha256':sha(original),'scope':'Same full original mesh/material/rig/action/decoded image comparison; new displayed garment only added'})
exec(compile(original.read_text(),str(original),'exec'))
