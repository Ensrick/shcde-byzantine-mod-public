"""Bring shaft toward left supporting arm; keep right fist on actual end bar."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_y.py').read_text()
s=s.replace("Vector((.12,tip_y,.01))", "Vector((.19,tip_y,.01))")
s=s.replace("-.065 if s=='r'", "-.10 if s=='r'")
s=s.replace('fresh_end_grip_y','fresh_end_grip_z')
(H/'build_static_z.py').write_text(s,encoding='utf-8')
