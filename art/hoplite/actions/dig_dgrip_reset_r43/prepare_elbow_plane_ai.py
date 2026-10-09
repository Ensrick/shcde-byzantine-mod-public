"""Fit LEFT elbow plane inside unchanged native bounds, not a preset pole branch."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_grasp_refit_ah.py').read_text()
s=s.replace("Vector((.20,-.40,.665))", "Vector((.20,-.40,.635))")
s=s.replace("Vector((.27,-.32,.85))", "Vector((.24,-.32,.85))")
s=s.replace("for angle in (0,5,-5,10,-10,15,-15,20,-20,25,-25,30,-30):", "for angle in (tuple(range(0,360,5)) if s=='l' else (0,5,-5,10,-10,15,-15,20,-20,25,-25,30,-30)):")
s=s.replace("abs(angle),abs(tilt)", "(E-guides[s]).length,abs(tilt)")
s=s.replace('fresh_end_grip_ah','fresh_end_grip_ai')
(H/'build_grasp_refit_ai.py').write_text(s,encoding='utf-8')
