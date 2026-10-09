"""A tube has two axial signs. Fit both without reversing the underhand requirement."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_z.py').read_text()
s=s.replace("((1,-1) if s=='r' else (1,))", "((1,-1) if s=='r' else (-1,1))")
s=s.replace("rd=Vector((0,0,1));fd=", "rd=Vector((0,0,channel_sign));fd=")
s=s.replace('fresh_end_grip_z','fresh_end_grip_ae')
(H/'build_static_ae.py').write_text(s,encoding='utf-8')
