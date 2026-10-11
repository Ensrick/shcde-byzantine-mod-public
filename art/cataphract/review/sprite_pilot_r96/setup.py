"""Freeze approvals and current action sources; do not export or install here."""
from pathlib import Path
import json,hashlib,subprocess
R=Path.cwd();H=R/'art/cataphract/review/sprite_pilot_r96'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=R/'art/cataphract/review/scale_finish_r95'
quote="Good, I don't need to see animations with different colored armor. It's not going to change anything about how the animation looks. Keep things moving, find something else to do. I'm heading to bed"
approval={'state':'3D-APPROVED shown four actions','date':'2026-10-11','author_quote':quote,'candidate_commit':'f58d50c679a3cf5893e5b59ab095fcfae39a7d7a','scope':'Shown scale mace/lance cheers and ordinary/arrow mace deaths, darker Black horse and white-floral small round shield; steel/gilded appearance. No general approval of other loadouts or game acceptance.','scene_receipts':{a:json.loads((old/(a+'_scene_receipt.json')).read_text(encoding='utf8'))['scene_sha256'] for a in ['mace_cheer','lance_cheer','death','arrow']}}
assert not (old/'author_approval.json').exists();(old/'author_approval.json').write_text(json.dumps(approval,indent=2)+'\n',encoding='utf8')
p=R/'art/cataphract/CURRENT_RIDER_REVIEW.json';d=json.loads(p.read_text(encoding='utf8'));d['scale_finish_actions_status']='R95 shown scale cheers and mace deaths 3D-APPROVED2026-10-11; exact author verdict in art/cataphract/review/scale_finish_r95/author_approval.json. Other loadouts/export/game remain separate.';d['scale_finish_actions_author_approval']='art/cataphract/review/scale_finish_r95/author_approval.json';d['animation_preview_policy']='2026-10-11 author: use a single armor finish for motion previews; do not repeat an animation to show armor colors. Separate appearance checks still apply to materials/masks.';p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
p=R/'art/cataphract/APPROVALS.md';t=p.read_text(encoding='utf8');assert '| Scale cheers and mace deaths R95 author verdict |' not in t;t+='\n| Scale cheers and mace deaths R95 author verdict | 3D-APPROVED shown2026-10-11 | review/scale_finish_r95/author_approval.json; candidate f58d50c6 | Author: Good. Single armor finish for future motion previews; no repeated gold clips needed. | Other loadouts/export/game separate |\n';p.write_text(t,encoding='utf8')
specs=[('walk','scale_movement_r92','walk'),('canter','scale_movement_r92','canter'),('medium_lance','scale_lance_r93',None),('downward_lance','scale_actions_r94','downward'),('mace_melee','scale_actions_r94','mace'),('lance_death','scale_actions_r94','death'),('lance_arrow_death','scale_actions_r94','arrow'),('mace_cheer','scale_finish_r95','mace_cheer'),('lance_cheer','scale_finish_r95','lance_cheer'),('mace_death','scale_finish_r95','death'),('mace_arrow_death','scale_finish_r95','arrow')]
actions=[]
for name,round,a in specs:
 home=R/'art/cataphract/review'/round;receipt=home/((a+'_') if a else '')
 receipt=home/((a+'_scene_receipt.json') if a else 'scene_receipt.json');q=json.loads(receipt.read_text(encoding='utf8'));native=R/q['scene'];assert native.exists() and sha(native)==q['scene_sha256'],name
 ap=home/'author_approval.json';assert ap.exists(),name
 actions.append({'action':name,'scene':q['scene'],'sha256':q['scene_sha256'],'receipt':receipt.relative_to(R).as_posix(),'author_approval':ap.relative_to(R).as_posix(),'receipt_sha256':sha(receipt),'approval_sha256':sha(ap)})
(H/'approved_sources.json').write_text(json.dumps({'schema':'cataphract_approved_scale_sources/1','scope':'Exact shown scale sources; one finish per animation preview. No runtime source assignment yet.','actions':actions,'remaining_gaps':['Current-outfit gentle rest and rare head-shake need complete native action/cache fitting and review; older R46/R48 motion approvals preserved, not replaced by generic idle.','Lance movement and remaining shield shape compatibility on current scale outfit need bounded checks.','Native sprite carrier mapping/timing, coat/armor/shield pools, complete mask/shadow/atlas/export and game QA remain separate.']},indent=2)+'\n',encoding='utf8')
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text(encoding='utf8'))
# Exact established unit scale and camera, no reframing or pose rescaling.
(H/'sprite_config.json').write_text(json.dumps({k:cfg[k] for k in ['px_per_m','camera','canvas','ground_z','render','lighting','shadow','mask']},indent=2)+'\n',encoding='utf8')
print('Frozen eleven native approved scale actions and single-finish preview policy')
