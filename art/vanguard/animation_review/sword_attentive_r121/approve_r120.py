"""Bind the author's offline eight-facing approval; no installation claim."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;AR=HERE.parent
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
source=read(AR/'victory_facings_r120/manifest.json');media=read(AR/'victory_facings_r120/media_review.json')
assert hashlib.sha256(Path(source['scene']).read_bytes()).hexdigest()==source['sha256']
for f in media['files']:assert hashlib.sha256(Path(f['path']).read_bytes()).hexdigest()==f['sha256']
approval={'state':'RENDERED','author_approved_offline_preview':True,'date':'2026-10-08','author_quote':'Good, next?','review_commit':'81995c0b','scene':source['scene'],'sha256':source['sha256'],'preview':source['preview'],'preview_sha256':next(f['sha256'] for f in media['files'] if f['path']==source['preview']),'scope':'Displayed complete unchanged R119 celebration in eight native-camera directions with geometric shadows, offline sprite-size review. No game installation, final team-mask/atlas export, native rig mapping or Cheer route approval.'}
write(HERE/'r120_approval.json',approval)
p=AR/'CURRENT_REVIEW.json';d=read(p);assert d['victory_facings_r120']['sha256']==approval['sha256']
d['victory_facings_r120'].update(status='RENDERED; author-approved complete offline eight-facing celebration preview; native/export/game gaps open',author_review=approval['author_quote'],approval='sword_attentive_r121/r120_approval.json');write(p,d)
p=AR.parent/'APPROVALS.md';s=p.read_text(encoding='utf-8',errors='surrogateescape');assert '| Celebration native-camera facing check (R120) |' not in s
s+='\n| Celebration native-camera facing check (R120) | RENDERED | animation_review/sword_attentive_r121/r120_approval.json; review commit 81995c0b | Author: "Good, next?" (2026-10-08) | Complete offline eight-facing sprite-size preview approved; exact R119 motion retained. Native migration, masks/atlas, idle transition and game Cheer routing/QA remain open. |\n';p.write_text(s,encoding='utf-8',errors='surrogateescape')
print('R120 exact displayed facing preview approved; no game acceptance claim')
