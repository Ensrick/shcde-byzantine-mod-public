"""Matched R8/R9 cameras and production material lighting for the print review."""
import math
import runpy
from pathlib import Path

state = runpy.run_path(str(Path(__file__).resolve().parent.parent / 'mounted_barding_r8' / 'render.py'))
state['render']('print_side', math.pi / 2, (0, -.17, .90), 1.80, 0)
print('R10 RENDER DONE', flush=True)
