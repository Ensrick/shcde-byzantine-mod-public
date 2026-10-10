"""Create the established private-index, row-scoped commit helper locally."""
from pathlib import Path
H=Path(__file__).resolve().parent;W=H/'_work';W.mkdir(exist_ok=True)
s=(H.parent/'helmet_seat_r87/_work/commit_scoped.py').read_text(encoding='utf-8').replace('helmet_seat_r87','scale_tone_r88').replace('Helmet collar seating R87','Scale armor tone R88')
a=s.index("message.write_text(");b=s.index(",encoding='utf-8')",a)
message='art(cataphract): match full scale armor to dark steel tone\n\nR88 material-only derived torso/boots shaders reduce violet tint and\nbrightness in original metallic-map regions, retain leather and PBR\nwear/normal details. All original packed pixels, geometry, rig/pose,\nhelmet/plume and other materials protected on reopened native. Five\nnative views and matched R87 reference comparisons. Author/export/game\nremain pending; no desktop or game operation.\n\nAgent: Sol (ChatGPT Codex)\n'
s=s[:a]+'message.write_text('+repr(message)+s[b:]
(W/'commit_scoped.py').write_text(s,encoding='utf-8')
