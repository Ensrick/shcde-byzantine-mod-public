"""Use actual mesh clearance instead of a world-X heuristic for the LEFT elbow."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_n.py').read_text(encoding='utf-8').replace('fresh_end_grip_n','fresh_end_grip_q')
s=s.replace('(r*.8+f*.6).normalized()','(r*.435889894+f*.9).normalized()')
s=s.replace("'outward_elbow':(E.x-S.x)*(1 if side=='l' else -1)+.025","'outward_elbow':(E.x-S.x)*(1 if side=='l' else -1)+(.14 if side=='l' else .025)")
s=s.replace('[(70,12,30),(70,12,-30),(65,12,30),(65,12,-30),(70,18,30),(70,18,-30),(65,12,0)]','[(70,12,30)]')
s=s.replace('[(.24,-.70),(.28,-.70),(.20,-.70),(.24,-.64),(.28,-.64)]','[(.28,-.64),(.32,-.64),(.36,-.64)]')
exec(compile(s,str(H/'build_static_n.py'),'exec'))
