"""One focused fit: tool 12cm forward, lower-hand station closer to end."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_u_native.py').read_text()
s=s.replace("(.17 if side=='l' else .025)", "(.06 if side=='l' else -.035)")
s=s.replace("for station,tip_y in [(.42,-.64)]", "for station,tip_y in [(.35,-.76),(.38,-.76)]")
s=s.replace("if s=='l' and orbit in (120,135,150,165):", "if False:")
s=s.replace('fresh_end_grip_u','fresh_end_grip_v')
(H/'build_static_v.py').write_text(s,encoding='utf-8')
print('V: 12cm forward; elbow guides keep upper arms clear of chest; caps unchanged.')
