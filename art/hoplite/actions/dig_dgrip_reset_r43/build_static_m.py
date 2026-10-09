"""Place shaft and grips in front of the measured tilted shoulder frame."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_k.py').read_text(encoding='utf-8').replace('fresh_end_grip_k','fresh_end_grip_m')
s=s.replace("for station in (.20,):","for station,ty_offset in [(.20,-.18),(.20,-.16),(.20,-.20),(.24,-.18),(.28,-.18)]:")
s=s.replace("Vector((.12,-.54,.01))","Vector((.12,-.54+ty_offset,.01))")
s=s.replace("if s=='l':\n                                try:","if s=='l' and orbit in (210,225):\n                                try:")
exec(compile(s,str(H/'build_static_k.py'),'exec'))
