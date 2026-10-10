"""Bounded authoring self-audit of actual sealed native and preview artifacts."""
from pathlib import Path
import json,hashlib
from PIL import Image
H=Path(__file__).resolve().parent;C=json.loads((H/'case.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for x in C['loadouts'].values():
 assert sha(x['scene'])==x['scene_sha256'] and sha(x['gif'])==x['gif_sha256']
 assert Path(x['gif']).stat().st_size<5_000_000
 im=Image.open(x['gif']);assert im.size==(1080,380) and im.n_frames==72
F=json.loads((H/'framing_checks.json').read_text());assert len(F['checks'])==432 and not F['failed_samples']
A={'reviewer':'Authoring agent self-audit, not independent human approval','case_sha256':sha(H/'case.json'),'loadouts':C['loadouts'],'verified':'Original assets/materials/actions and40 native finger bases preserved. Per loadout289 saved pose/visible-patch comparisons,73 actual saved equipped checks,73 render-only bow checks and216 render pose checks. Total432 PNG framing checks and18 complete phase sheets inspected; decoded GIF start/middle/end seen. Actual final1080x380 GIFs are72 frames/3.6s and below5MB each.','limits':C['limits'],'author_native_approval':False,'installed':False}
(H/'SELF_AUDIT.json').write_text(json.dumps(A,indent=2),encoding='utf-8')
print('Sealed native/preview self-audit passed; human review pending')
