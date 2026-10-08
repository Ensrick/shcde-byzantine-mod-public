"""Bind the author's R119 approval without rewriting frozen candidate media."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;AR=HERE.parent;REPO=HERE.parents[3]
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
m=read(AR/'victory_shield_r119/manifest.json');assert hashlib.sha256(Path(m['scene']).read_bytes()).hexdigest()==m['sha256']
a={'state':'3D-APPROVED','date':'2026-10-08','author_quote':'Ok, good, next?','review_commit':'0bb8bc0a','scene':m['scene'],'sha256':m['sha256'],'rig':m['rig'],'action':m['action'],'preview_gifs':m['preview_gifs'],'scope':'Displayed full R119 corrected shield celebration on current sword/shield kit. No native mapping/idle transition, eight-facing export, atlas installation, developer Cheer routing or whole-unit game approval.'}
write(HERE/'r119_approval.json',a)
p=AR/'CURRENT_REVIEW.json';d=read(p);item=d['victory_shield_r119'];assert item['sha256']==a['sha256'];item.update(status='3D-APPROVED corrected complete celebration; native/export/game work pending',author_review=a['author_quote'],approval='victory_facings_r120/r119_approval.json');write(p,d)
p=AR.parent/'APPROVALS.md';s=p.read_text(encoding='utf-8',errors='surrogateescape');old=next(r for r in s.splitlines() if r.startswith('| Victory shield correction (R119) |'))
s=s.replace(old,'| Victory shield correction (R119) | 3D-APPROVED | animation_review/victory_facings_r120/r119_approval.json; exact scene hash, review commit0bb8bc0a | Author: "Ok, good, next?" (2026-10-08) | Corrected full celebration on sword/shield kit approved. Native migration, idle transition, eight-facing export and game Cheer routing/QA remain open. |',1);p.write_text(s,encoding='utf-8',errors='surrogateescape')
p=AR/'GAME_STATE_CHECKLIST.md';s=p.read_text(encoding='utf-8',errors='surrogateescape');old=next(r for r in s.splitlines() if r.startswith('| Celebrate |'))
s=s.replace(old,'| Celebrate | Reuses idle loop A natively | R119 corrected sword/shield celebration3D-approved2026-10-08; R118 rejection preserved | Eight-facing review/export, relaxed-idle transition and separate runtime cheer routing remain |',1);p.write_text(s,encoding='utf-8',errors='surrogateescape')
p=REPO/'PROJECT_WORK_ITEMS.json';d=read(p);i=next(i for parent in d['deliverables'] if parent['id']=='U-VAN' for i in parent['items'] if i['id']=='U-VAN-03')
i['evidence']='R119 corrected complete sword/shield celebration3D-approved2026-10-08 (author: Ok, good, next?; exact scene/hash bound to0bb8bc0a in victory_facings_r120/r119_approval.json). Eight-facing camera review in progress. Native Cheer routing/idle transition/export/game acceptance and corrected complete Hoplite dig/fill transfer remain open; DIG_CURRENT R34 is an unapproved initial-pose reset, not a transferable complete dig.';write(p,d)
print('R119 exact full celebration approval recorded; native/export/game gaps stay open')
