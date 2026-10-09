"""Move shoulder tilt through the whole spine/armor, not the neck segment."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_n.py').read_text(encoding='utf-8').replace('fresh_end_grip_n','fresh_end_grip_t')
s=s.replace('(r*.8+f*.6).normalized()','(r*.6+f*.8).normalized()')
s=s.replace("'outward_elbow':(E.x-S.x)*(1 if side=='l' else -1)+.025","'outward_elbow':(E.x-S.x)*(1 if side=='l' else -1)+(.17 if side=='l' else .025)")
s=s.replace('[(70,12,30),(70,12,-30),(65,12,30),(65,12,-30),(70,18,30),(70,18,-30),(65,12,0)]','[(70,12,30)]')
s=s.replace('[(.24,-.70),(.28,-.70),(.20,-.70),(.24,-.64),(.28,-.64)]','[(.42,-.64)]')
s=s.replace("if s=='l' and orbit in (90,105,120,135):","if s=='l' and orbit in (120,135,150,165):")
old="legs={s:plant(s) for s in 'lr'}; M=W@pb['spine_03'].matrix; R=Matrix.Rotation(math.radians(20),3,'Y')@M.to_3x3(); B=R.to_4x4(); B.translation=M.translation; assign('spine_03',B)"
new="legs={s:plant(s) for s in 'lr'}; old_anchor=(W@pb['spine_03'].matrix).translation.copy(); M=W@pb['spine_01'].matrix; R=Matrix.Rotation(math.radians(20),3,'Y')@M.to_3x3(); B=R.to_4x4(); B.translation=M.translation; assign('spine_01',B); body_shift=(W@pb['spine_03'].matrix).translation-old_anchor"
assert s.count(old)==1;s=s.replace(old,new)
s=s.replace('Vector((.12,tip_y,.01))-d*tip','Vector((.12,tip_y,.01))+body_shift-d*tip')
exec(compile(s,str(H/'build_static_n.py'),'exec'))
