"""Lower support hold with the protected wrist policy; bounded fine elbow selection."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_aa.py').read_text()
s=s.replace("[(.30,-.70),(.34,-.70),(.36,-.70)]", "[(.42,-.70)]")
s=s.replace('if False:', "if s=='l' and orbit in (150,165,180):")
s=s.replace('fresh_end_grip_aa','fresh_end_grip_ab')
(H/'build_static_ab.py').write_text(s,encoding='utf-8')
