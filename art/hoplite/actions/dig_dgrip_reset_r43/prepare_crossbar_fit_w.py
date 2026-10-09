"""Fit hand to right half of actual T bar, not central shaft junction."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_u_native.py').read_text()
s=s.replace("(.17 if side=='l' else .025)", "(.06 if side=='l' else -.035)")
s=s.replace("[(70,12,30)]", "[(70,12,0),(70,12,30),(70,12,60)]")
s=s.replace("for station,tip_y in [(.42,-.64)]", "for station,tip_y in [(.36,-.70)]")
s=s.replace("center=Vector((0,0,0 if s=='r' else station))", "center=Vector((-.065 if s=='r' else 0,0,0 if s=='r' else station))")
s=s.replace("if s=='l' and orbit in (120,135,150,165):", "if False:")
s=s.replace('fresh_end_grip_u','fresh_end_grip_w')
(H/'build_static_w.py').write_text(s,encoding='utf-8')
print('W: true right-half crossbar contact; original wrist/elbow caps and forward cone retained.')
