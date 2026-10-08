from pathlib import Path
import json
H=Path(__file__).resolve().parent;R=H.parents[3]
p=R/'art/cataphract/CURRENT_RIDER_REVIEW.json';d=json.loads(p.read_text(encoding='utf-8'))
d['ordinary_death_author_approval']='art/cataphract/review/lance_drop_r69/author_approval.json'
d['ordinary_death_status']='3D-APPROVED R69 2026-10-08, author Excellent! Shown steel/darkerBlack/floral-round/lance complete fall and corrected spear drop. Original assets retained. No export/install/game acceptance.'
d['arrow_death_review']='art/cataphract/review/arrow_death_r70/README.md';d['arrow_death_receipt']='art/cataphract/review/arrow_death_r70/scene_receipt.json'
d['arrow_death_status']='PROPOSED R70: same exact approved R69 fall including pole and native cloth; approved Border Rider arrow mesh embedded in horse front flank armor. Existing rider blood grows49..73 and holds through193. Native three-angle complete preview and saved preservation/quarterframe attachment checks; author verdict pending. No export/install.'
p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
p=R/'art/cataphract/APPROVALS.md';t=p.read_text(encoding='utf-8');t=t.replace('| Ordinary death released lance correction | PROPOSED R69, 2026-10-08; author spear verdict pending |','| Ordinary death released lance correction | 3D-APPROVED R69, 2026-10-08; author: Excellent! |')
row='| Arrow death and rider blood | PROPOSED R70, author review pending | review/arrow_death_r70; scene_receipt.json; saved_checks.json; visual_review.json | Complete R69 fall protected; donor horse arrow attached to front armor; rider blood full73..193, including final frame. Three fixed complete native views | Shown assembly only; native export/routing, other variants and game remain open |\n'
if '| Arrow death and rider blood |' not in t:t=t.replace('In-game ACCEPTED verdicts:',row+'\nIn-game ACCEPTED verdicts:')
p.write_text(t,encoding='utf-8')
p=R/'PROJECT_WORK_ITEMS.json';d=json.loads(p.read_text(encoding='utf-8'));cat=next(x for x in d['deliverables'] if x['id']=='U-CAT')
cat['current_parts']='Shown rest/walk/canter and mace sources approved; R58/R63/R64 refinements, R66 medium and R67 downward lance3D-approved. R69 ordinary death and corrected spear3D-approved. R70 same fall with horse arrow and late rider blood PROPOSED, complete native preview/preservation checks. Arrow review/cheer, other variants/export/game remain; no install.'
i=next(x for x in cat['items'] if x['id']=='U-CAT-02');prefix=i['evidence'].split(' R68 ordinary death')[0];i['evidence']=prefix+' R68 spear rejection/source retained. R69 ordinary death corrected pole3D-APPROVED 2026-10-08: art/cataphract/review/lance_drop_r69/author_approval.json. R70 arrow death PROPOSED: art/cataphract/review/arrow_death_r70/README.md; all385 original geometry/pose phases protected,769 arrow attachment phases and final rider blood checked, full three-angle native review. Arrow verdict/cheer, other loadouts, export/game remain open; no install.'
p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
p=R/'WORK_LOG.md';lines=p.read_text(encoding='utf-8').splitlines()
for n,line in enumerate(lines):
 if 'Cataphract chat)' not in line:continue
 if 'Spear death drop R69' in line:lines[n]=line.split('| PROPOSED:')[0]+'| 3D-APPROVED: author Excellent! Exact source/media hashes bound in author_approval.json. No export/install/game acceptance |'
 if '| Arrow death R70 |' in line:lines[n]=line.replace('| Arrow death R70 |','| ~~Arrow death R70~~ |').split('| ACTIVE:')[0]+'| PROPOSED: new horse arrow only; approved complete R69 fall/pole/native cloth/fists/materials protected. Saved385-phase preservation,769-phase attachment and full-size final rider blood; complete native review pending author. No export/install/game |'
p.write_text('\n'.join(lines)+'\n',encoding='utf-8')
