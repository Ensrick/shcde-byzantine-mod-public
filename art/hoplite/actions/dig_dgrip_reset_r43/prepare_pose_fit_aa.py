"""Static left-elbow guide correction, without changing physical joint policy."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_w.py').read_text()
s=s.replace("(.06 if side=='l' else -.035)", "(.12 if side=='l' else -.035)")
s=s.replace("[(70,12,0),(70,12,30),(70,12,60)]", "[(70,12,0)]")
s=s.replace("[(.36,-.70)]", "[(.30,-.70),(.34,-.70),(.36,-.70)]")
s=s.replace('fresh_end_grip_w','fresh_end_grip_aa')
(H/'build_static_aa.py').write_text(s,encoding='utf-8')
