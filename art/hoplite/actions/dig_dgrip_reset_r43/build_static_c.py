"""Coupled tool placement: put the new crossbar in front of the shoulders."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_a.py').read_text(encoding='utf-8')
assert s.count("Vector((.075,-.34,.01))")==1
s=s.replace("Vector((.075,-.34,.01))","Vector((.075,-.62,.01))").replace('fresh_end_grip_a','fresh_end_grip_c')
s=s.replace("(0,30,-30,60,-60,90,-90,120,-120,150,-150,180)","(0,30,-30,45,-45,60,-60,75,-75,90,-90,120,-120,150,-150,180)")
exec(compile(s,str(H/'build_static_a.py'),'exec'))
