"""Seal complete material review and owned current-model idle evidence."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;AR=HERE.parent;REPO=HERE.parents[3]
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
m=read(HERE/'manifest.json');c=read(HERE/'saved_checks.json');assert c['gates_passed'] and c['sha256']==m['sha256']==sha(m['scene'])
root=Path(m['raw_render_root'])/'review';media={'state':'PROPOSED','author_review':'pending','sha256':m['sha256'],'views':{},'self_review':'Sol: all 234 full-material phases across complete front-quarter, sword-side and rear-quarter views, using 30 complete contact sheets. Front frame 1 also opened at full512px. Upright quiet posture, sword low beside right hip, shield held in front; slow paused head glances. Original cupped fist and unchanged grip/mount preserved; no newly visible armor loss, clipping or arm deformation. Sword is edge-on from front and clearer from its side, consistent with the approved carry. No real-time playback inspection claim.','limits':'This is a proposed complete attentive idle for the empty-ammo sword/shield kit. Prior sources are approved separately; the combined idle needs author review. Native migration, team-mask/atlas export, transitions and game routing remain open.'}
for view in ('front_quarter','sword_side','rear_quarter'):
 receipt=read(HERE/f'{view}_receipt.json');assert len(receipt['frames'])==78 and receipt['sha256']==m['sha256']
 files=[root/f'vanguard_sword_attentive_idle_{view}_r121.gif']+[root/f'qa_{view}_{i}.jpg' for i in range(1,11)]
 media['views'][view]=[{'path':str(p),'sha256':sha(p)} for p in files]
write(HERE/'media_review.json',media)
m.update(status='PROPOSED complete current sword/shield attentive idle; saved preservation/grip/contact/loop and complete three-view material review passed',checks='saved_checks.json',media_review='media_review.json',preview_gifs=[media['views'][v][0]['path'] for v in media['views']]);write(HERE/'manifest.json',m)
p=AR/'CURRENT_REVIEW.json';d=read(p);assert 'sword_attentive_r121' not in d
d['sword_attentive_r121']={k:m[k] for k in ('scene','sha256','rig','action','frames','status','author_review','installed_in_game','native_export_migration_done','preview_gifs')};d['sword_attentive_r121'].update(manifest='sword_attentive_r121/manifest.json',checks='sword_attentive_r121/saved_checks.json',media_review='sword_attentive_r121/media_review.json',role='Selected/attentive idle with no javelins; combat guard remains separate.');write(p,d)
p=AR.parent/'APPROVALS.md';s=p.read_text(encoding='utf-8',errors='surrogateescape');assert '| Attentive sword/shield idle (R121) |' not in s
s+='\n| Attentive sword/shield idle (R121) | PROPOSED | animation_review/sword_attentive_r121/manifest.json | Author verdict pending | Complete R108 slow body/head/left-arm motion plus approved R90 whole right carry chain and sword grip. Original fists/assets exact; 313 half-frame checks and complete three-view material review. No export/install. |\n';p.write_text(s,encoding='utf-8',errors='surrogateescape')
p=AR/'GAME_STATE_CHECKLIST.md';s=p.read_text(encoding='utf-8',errors='surrogateescape')
for prefix,new in [('| Alert/relaxed idle without javelin |','| Alert/relaxed idle without javelin | 1240–1495 | R37 relaxed look-around approved; R121 complete current-model attentive sword/shield idle PROPOSED after full saved/material review; combat guard is separate | R121 author verdict, exact attentive/relaxed native routing and export remain |'),('| Celebrate |','| Celebrate | Reuses idle loop A natively | R119 complete celebration 3D-approved; R120 complete offline eight-facing sprite-camera/shadow preview author-approved | Native migration, team-mask/atlas export, relaxed-idle transition and separate runtime cheer routing remain |')]:
 old=next(row for row in s.splitlines() if row.startswith(prefix));s=s.replace(old,new,1)
p.write_text(s,encoding='utf-8',errors='surrogateescape')
p=REPO/'PROJECT_WORK_ITEMS.json';d=read(p);items=next(parent['items'] for parent in d['deliverables'] if parent['id']=='U-VAN')
for i in items:
 if i['id']=='U-VAN-01':i['evidence']='R90 walk/R92 sprint/R94 climb and corrected deaths 3D-approved; melee mapping remains. R121 complete current-model no-javelin attentive sword/shield idle proposed, combining preserved R108 whole-body idle with approved R90 right carry chain/grip; 313 saved-pose checks and full three-view review passed. Author idle verdict and native export/game acceptance remain open.'
 if i['id']=='U-VAN-03':i['evidence']='R119 corrected complete celebration 3D-approved and R120 complete offline eight-facing sprite-camera/shadow preview author-approved (Good, next?; exact81995c0b media bound in sword_attentive_r121/r120_approval.json). Native Cheer routing, idle transition/masks/atlas/export/game acceptance and corrected complete Hoplite dig/fill transfer remain open.'
write(p,d)
p=REPO/'WORK_LOG.md';raw=p.read_bytes();marker=b'Vanguard sword attentive idle R121';rows=[r for r in raw.splitlines() if marker in r];assert len(rows)==1
new=b'| 2026-10-08 | Sol (Codex, Vanguard chat) | ~~Vanguard sword attentive idle R121~~ | art/vanguard/animation_review/sword_attentive_r121/, owned approvals/checklist rows and U-VAN-01/03 evidence | PROPOSED complete empty-ammo attentive sword/shield idle; 313 preservation/grip/contact/loop samples and full three-view material review. R120 facing approval recorded; new idle verdict, native/export/game and corrected dig remain open; no install |'
p.write_bytes(raw.replace(rows[0],new,1));print('R121 complete proposed idle recorded; source approvals retained')
