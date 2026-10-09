"""Place shaft under left shoulder line, with the right fist inside crossbar span."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_ab.py').read_text()
s=s.replace("Vector((.12,tip_y,.01))", "Vector((.19,tip_y,.01))")
s=s.replace("-.065 if s=='r'", "-.10 if s=='r'")
s=s.replace("(.12 if side=='l' else -.035)", "(.08 if side=='l' else -.035)")
s=s.replace('fresh_end_grip_ab','fresh_end_grip_ac')
(H/'build_static_ac.py').write_text(s,encoding='utf-8')
