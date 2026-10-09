"""Fit a longitudinal support-palm shaft channel with forward wrists."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_n.py').read_text(encoding='utf-8').replace('fresh_end_grip_n','fresh_end_grip_p')
s=s.replace('(r*.8+f*.6).normalized()','(r*.435889894+f*.9).normalized()')
s=s.replace('[(70,12,30),(70,12,-30),(65,12,30),(65,12,-30),(70,18,30),(70,18,-30),(65,12,0)]','[(70,12,30),(70,12,-30),(65,12,30),(65,12,-30)]')
s=s.replace('[(.24,-.70),(.28,-.70),(.20,-.70),(.24,-.64),(.28,-.64)]','[(.28,-.70),(.32,-.70),(.36,-.70),(.28,-.64)]')
exec(compile(s,str(H/'build_static_n.py'),'exec'))
