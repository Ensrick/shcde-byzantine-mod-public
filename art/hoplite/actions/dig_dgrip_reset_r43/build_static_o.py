"""Lower support hand to the marker-guided working station; signed wrists."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_n.py').read_text(encoding='utf-8').replace('fresh_end_grip_n','fresh_end_grip_o')
s=s.replace('[(70,12,30),(70,12,-30),(65,12,30),(65,12,-30),(70,18,30),(70,18,-30),(65,12,0)]','[(70,12,30),(70,12,-30)]')
s=s.replace('[(.24,-.70),(.28,-.70),(.20,-.70),(.24,-.64),(.28,-.64)]','[(.30,-.70),(.32,-.70),(.34,-.70),(.36,-.70)]')
s=s.replace("if s=='l' and orbit in (90,105,120,135):","if s=='l' and orbit in (120,135,150,165,180):")
exec(compile(s,str(H/'build_static_n.py'),'exec'))
