"""Reuse the matched R6 renderer and add unobstructed rear-quarter proof views."""
import math
import runpy
from pathlib import Path

renderer=Path(__file__).resolve().parent.parent/'mounted_barding_r6'/'render.py'
state=runpy.run_path(str(renderer))
render=state['render']
render('rear_quarter',2.35,(0,.24,1.00),1.70,18)
render('tail_close',math.pi,(0,.61,1.05),1.10,8)
print('R7 REAR PROOFS DONE',flush=True)
