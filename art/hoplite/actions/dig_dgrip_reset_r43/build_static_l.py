"""Bounded2cm tool accommodation around the nearest measured LEFT refusal."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_k.py').read_text(encoding='utf-8').replace('fresh_end_grip_k','fresh_end_grip_l')
s=s.replace("for station in (.20,):","for station,tx_offset,ty_offset in [(.20,0,.02),(.20,.02,0),(.20,-.02,0),(.18,0,0),(.16,0,0),(.22,0,0)]:")
s=s.replace("Vector((.12,-.54,.01))","Vector((.12+tx_offset,-.54+ty_offset,.01))")
s=s.replace("if s=='l':\n                                try:","if s=='l' and orbit in (210,225):\n                                try:")
exec(compile(s,str(H/'build_static_k.py'),'exec'))
