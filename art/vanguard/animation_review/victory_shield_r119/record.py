"""Record only the owned shield verdict/candidate and delivery evidence."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;AR=HERE.parent;REPO=HERE.parents[3]
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
m=read(HERE/'manifest.json');c=read(HERE/'saved_checks.json');v=read(HERE/'preservation_direction.json')
assert c['gates_passed'] and v['candidate_green'] and v['baseline_red'] and c['sha256']==v['sha256']==m['sha256']==sha(m['scene'])
root=Path(m['raw_render_root'])/'review'
media={'state':'PROPOSED','author_review':'pending','sha256':m['sha256'],'views':{},'inspected':'Sol self-review: all126 production-material phases across front-quarter, sword-side and rear-quarter, nine complete sheets. Rounded broad top stays above tapered tip throughout both raises and returns; rear view shows unchanged supporting arm behind shield. No new visible sword/body/armor change. Frame1 front and frame37 rear also inspected at full512px. GIF timing/decoded pixels checked, not a claim of real-time playback inspection.','limits':'Orientation correction only; existing full action timing/rig/native transition limitations remain. No export/install.'}
for view in ('front_quarter','sword_side','rear_quarter'):
 files=[root/f'vanguard_victory_{view}_r119.gif']+[root/f'all_phases_{view}_{i}.jpg' for i in (1,2,3)]
 media['views'][view]=[{'path':str(p),'sha256':sha(p)} for p in files]
write(HERE/'media_review.json',media)
verdict={'date':'2026-10-08','source_commit':'0bfe9e5a','scene':m['source_scene'],'sha256':m['source_sha256'],'author_quote':'No good, his shield is upside down, the right arm is fine','whole_action':'REJECTED upside-down shield','partial_approval':'Entire right arm/sword motion accepted and preserved exactly; not whole action/export/game approval','candidate':'victory_shield_r119/manifest.json'}
write(HERE/'r118_verdict.json',verdict)
m.update(status='PROPOSED shield-only correction; saved direction/preservation/contact and full three-view material review passed; author verdict pending',checks='saved_checks.json',preservation_direction='preservation_direction.json',media_review='media_review.json',preview_gifs=[media['views'][v][0]['path'] for v in media['views']]);write(HERE/'manifest.json',m)
p=AR/'CURRENT_REVIEW.json';d=read(p)
d['victory_r118'].update(status='REJECTED upside-down shield; right-arm motion separately 3D-approved',author_review=verdict['author_quote'],verdict='victory_shield_r119/r118_verdict.json')
d['victory_shield_r119']={k:m[k] for k in ('scene','sha256','rig','action','frames','status','author_review','installed_in_game','native_export_migration_done','preview_gifs')}
d['victory_shield_r119'].update(manifest='victory_shield_r119/manifest.json',checks='victory_shield_r119/saved_checks.json',preservation_direction='victory_shield_r119/preservation_direction.json',media_review='victory_shield_r119/media_review.json');write(p,d)
p=AR.parent/'APPROVALS.md';s=p.read_text(encoding='utf-8',errors='surrogateescape');old=next(r for r in s.splitlines() if r.startswith('| Victory (R118) |'))
new='| Victory (R118) | PROPOSED - rejected shield | animation_review/victory_shield_r119/r118_verdict.json | Author: "No good, his shield is upside down, the right arm is fine" (2026-10-08) | Right arm/sword motion separately 3D-approved. Failed scene/media frozen; whole action rejected. |'
s=s.replace(old,new,1)
assert '| Victory shield correction (R119) |' not in s
s+='\n| Victory shield correction (R119) | PROPOSED | animation_review/victory_shield_r119/manifest.json | Author verdict pending | Kite turned180 degrees within its face plane;169 source RED/candidate GREEN samples, every66-bone pose/sword world matrix and protected data exact. Full three-view inspection; no export/install. |\n';p.write_text(s,encoding='utf-8',errors='surrogateescape')
p=AR/'GAME_STATE_CHECKLIST.md';s=p.read_text(encoding='utf-8',errors='surrogateescape');old=next(r for r in s.splitlines() if r.startswith('| Celebrate |'))
s=s.replace(old,'| Celebrate | Reuses idle loop A natively | R118 shield rejected/right arm approved; R119 shield-only correction PROPOSED after saved direction/preservation/contact and complete three-view review | Author review, relaxed-idle transition and separate runtime cheer routing remain |',1);p.write_text(s,encoding='utf-8',errors='surrogateescape')
p=REPO/'PROJECT_WORK_ITEMS.json';d=read(p)
i=next(i for parent in d['deliverables'] if parent['id']=='U-VAN' for i in parent['items'] if i['id']=='U-VAN-03')
assert i['status']=='open'
i['evidence']='R118 rejected: upside-down kite shield; right arm/sword motion author-approved. R119 shield-only correction proposed with169 source RED/candidate GREEN direction samples, exact entire body/action/sword/mesh/material preservation and full three-view material/contact review. Corrected shield verdict, relaxed-idle/native cheer routing and corrected complete Hoplite dig/fill transfer remain open. See art/vanguard/animation_review/victory_shield_r119/manifest.json.'
write(p,d)
p=REPO/'WORK_LOG.md';raw=p.read_bytes();marker=b'Vanguard victory shield R119';rows=[r for r in raw.splitlines() if marker in r];assert len(rows)==1
new=b'| 2026-10-08 | Sol (Codex, Vanguard chat) | ~~Vanguard victory shield R119~~ | art/vanguard/animation_review/victory_shield_r119/, owned approval/checklist rows and U-VAN-03 evidence | PROPOSED shield-only correction;169 direction RED/GREEN samples, exact body/action/sword/assets preserved, full three-view material/contact review. R118 rejected shield/right arm approved; new verdict and native/export/game work pending |'
p.write_bytes(raw.replace(rows[0],new,1))
print('R119 recorded; U-VAN-03 stays open, partial R118 approval preserved')
