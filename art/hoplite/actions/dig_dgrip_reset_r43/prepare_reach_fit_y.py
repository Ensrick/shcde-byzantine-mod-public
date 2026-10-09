"""One reach correction with measured fist channel; native bones cannot stretch."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_x.py').read_text()
s=s.replace("[(.40,-.70),(.42,-.70),(.44,-.70)]", "[(.30,-.70),(.34,-.70)]")
s=s.replace('fresh_end_grip_x','fresh_end_grip_y')
(H/'build_static_y.py').write_text(s,encoding='utf-8')
