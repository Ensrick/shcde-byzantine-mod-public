"""Retain anatomy gates; judge inward reaching with actual torso mesh clearance."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_n.py').read_text(encoding='utf-8').replace('fresh_end_grip_n','fresh_end_grip_s')
s=s.replace('(r*.8+f*.6).normalized()','(r*.6+f*.8).normalized()')
s=s.replace("'outward_elbow':(E.x-S.x)*(1 if side=='l' else -1)+.025","'outward_elbow':(E.x-S.x)*(1 if side=='l' else -1)+(.17 if side=='l' else .025)")
s=s.replace('[(70,12,30),(70,12,-30),(65,12,30),(65,12,-30),(70,18,30),(70,18,-30),(65,12,0)]','[(70,12,30)]')
s=s.replace('[(.24,-.70),(.28,-.70),(.20,-.70),(.24,-.64),(.28,-.64)]','[(.42,-.64),(.40,-.64),(.44,-.64)]')
s=s.replace("if s=='l' and orbit in (90,105,120,135):","if s=='l' and orbit in (120,135,150,165):")
exec(compile(s,str(H/'build_static_n.py'),'exec'))
