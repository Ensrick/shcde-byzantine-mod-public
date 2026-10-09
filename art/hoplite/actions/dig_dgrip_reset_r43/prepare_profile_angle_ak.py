"""Match reference side slope by reaching LH forward, without adding a squat."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_grasp_refit_aj.py').read_text()
s=s.replace("Vector((.20,-.40,.635))", "Vector((.20,-.53,.70))")
s=s.replace("(315,320,325,330,335)", "tuple(range(0,360,10))")
s=s.replace("[65,62.5,60,57.5,55]", "[60,50,40,30,20,10,0,-10,-20,-30,-40,-50,-60]")
s=s.replace("for ext in (10,15,20,25) for dev in (-10,-5,0,5,10)", "for ext in (-20,-10,0,10,20) for dev in (-10,0,10)")
s=s.replace('fresh_end_grip_aj','fresh_end_grip_ak')
(H/'build_grasp_refit_ak.py').write_text(s,encoding='utf-8')
