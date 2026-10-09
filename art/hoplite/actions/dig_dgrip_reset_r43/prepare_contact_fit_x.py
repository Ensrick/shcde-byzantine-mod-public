"""Use measured source fist channel for shaft contact; no finger reposing."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_w.py').read_text()
s=s.replace("[(70,12,0),(70,12,30),(70,12,60)]", "[(70,12,0)]")
s=s.replace("[(.36,-.70)]", "[(.40,-.70),(.42,-.70),(.44,-.70)]")
s=s.replace("channel=(r*.6+f*.8).normalized() if s=='l' else r", "channel=Vector((.22663,.41544,.88094)).normalized() if s=='l' else r")
s=s.replace('fresh_end_grip_w','fresh_end_grip_x')
(H/'build_static_x.py').write_text(s,encoding='utf-8')
print('X: measured fist tube channel; left underhand/right end bar overhand; caps unchanged.')
