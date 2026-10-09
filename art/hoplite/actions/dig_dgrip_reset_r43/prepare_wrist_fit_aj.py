"""Refine the reference-compatible elbow plane with allowed two-axis wrist tilt."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_grasp_refit_ai.py').read_text()
s=s.replace("tuple(range(0,360,5))", "(315,320,325,330,335)")
s=s.replace("[45,50,55,60,40,35,30,25,20,15,10,5,0,-5,-10,-15,-20,-25,-30,-35,-40,-45,-50,-55,-60]", "[65,62.5,60,57.5,55]")
s=s.replace("for tilt in ((0,-5,5,-10,10,-15,15,-20,20) if s=='l' else (0,)):", "for tilt,deviation in (tuple((ext,dev) for ext in (10,15,20,25) for dev in (-10,-5,0,5,10)) if s=='l' else ((0,0),)):")
s=s.replace("Rh=Matrix.Rotation(math.radians(tilt),3,r)", "Rh=Matrix.Rotation(math.radians(deviation),3,n)@Matrix.Rotation(math.radians(tilt),3,r)")
s=s.replace("'wrist_tilt':tilt,'reasons'", "'wrist_tilt':tilt,'radial_tilt':deviation,'reasons'")
s=s.replace('fresh_end_grip_ai','fresh_end_grip_aj')
(H/'build_grasp_refit_aj.py').write_text(s,encoding='utf-8')
