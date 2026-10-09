"""Keep left elbow ahead of ribcage with a moderate inward reference bend."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'build_static_ac.py').read_text()
s=s.replace("(.08 if side=='l' else -.035)", "(.11 if side=='l' else -.035)")
s=s.replace('fresh_end_grip_ac','fresh_end_grip_ad')
(H/'build_static_ad.py').write_text(s,encoding='utf-8')
