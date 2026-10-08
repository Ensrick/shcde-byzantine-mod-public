"""Seal actual full visual review and scoped author/delivery records."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;AR=HERE.parent;REPO=HERE.parents[3]
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
m=read(HERE/'manifest.json');checks=read(HERE/'saved_checks.json');assert checks['gates_passed'] and checks['sha256']==m['sha256']==sha(m['scene'])
root=Path(m['raw_render_root'])/'review'
media={'state':'PROPOSED','author_review':'pending','sha256':m['sha256'],'views':{},
 'inspected':'Sol self-review: all84 full-material frames over front-quarter and sword-side, including six complete contact sheets and full512px raised poses atframe39. Body rises and raises both arms together, fists and equipped mounts preserved; no sampled surface crossing or new visible arm deformation. Front sword blade is near edge-on and less conspicuous than side view. No full-speed playback claim.',
 'timing':'42 phases each at12fps; decoded pixels and durations checked,3500ms per loop.',
 'limits':'Proposed source-phase interpolation; returns to Hoplite phase1, not yet a mapped transition to Vanguard relaxed idle. Native70 migration, routing/cadence and game acceptance pending.'}
for view in ('front_quarter','sword_side'):
 files=[root/f'vanguard_victory_{view}_r118.gif']+[root/f'all_phases_{view}_{i}.jpg' for i in (1,2,3)]
 media['views'][view]=[{'path':str(p),'sha256':sha(p)} for p in files]
write(HERE/'media_review.json',media)
m.update(status='PROPOSED complete celebration preview; saved checks and complete front/side inspection passed; no export/install',checks='saved_checks.json',media_review='media_review.json',preview_gifs=[media['views'][v][0]['path'] for v in media['views']]);write(HERE/'manifest.json',m)
# Last displayed sprint verdict: do not imply approval of unseen count motion.
verdict={'state':'3D-APPROVED','date':'2026-10-07','author_quote':"We can skip these 1 2 and 3 javelins I've already seen it looks fine. What's next?",'review_commit':'4719bea6','scene_hashes':{},'scope':'Displayed R117 two/one-javelin sprint approved; future redundant count previews waived. Unseen modified motion and export/install/game acceptance not certified.'}
for count in (2,1):
 cm=read(AR/f'javelin_sprint_counts_r117/manifest{count}.json');assert sha(cm['scene'])==cm['sha256'];verdict['scene_hashes'][str(count)]=cm['sha256']
write(HERE/'sprint_approval.json',verdict)
p=AR/'CURRENT_REVIEW.json';d=read(p)
for count in (2,1):
 item=d[f'javelin_count{count}_sprint_r117'];assert item['sha256']==verdict['scene_hashes'][str(count)]
 item.update(status='3D-APPROVED reduced-count sprint; further count-only previews waived; no export/install',author_review=verdict['author_quote'],approval='victory_r118/sprint_approval.json')
assert 'victory_r118' not in d
d['victory_r118']={k:m[k] for k in ('scene','sha256','rig','action','frames','status','author_review','installed_in_game','native_export_migration_done','preview_gifs')}
d['victory_r118'].update(manifest='victory_r118/manifest.json',checks='victory_r118/saved_checks.json',media_review='victory_r118/media_review.json');write(p,d)
p=AR.parent/'APPROVALS.md';s=p.read_text(encoding='utf-8',errors='surrogateescape')
old=next(r for r in s.splitlines() if r.startswith('| Reduced-count sprint (R117) |'))
new='| Reduced-count sprint (R117) | 3D-APPROVED | animation_review/victory_r118/sprint_approval.json | Author says shown counts look fine and waives further count-only previews,2026-10-07 | Saved R117 hashes bound to verdict. Native export and game QA open. |'
s=s.replace(old,new,1);assert '| Victory (R118) |' not in s
s+='\n| Victory (R118) | PROPOSED | animation_review/victory_r118/manifest.json | Author verdict pending | Actual B3 full-body key poses on current R90 sword/shield appearance; original fists and mounts preserved. Full saved/contact checks and complete front/side material review. Smoothed timing proposed; relaxed-idle transition/native export/game QA pending. |\n'
p.write_text(s,encoding='utf-8',errors='surrogateescape')
p=AR/'GAME_STATE_CHECKLIST.md';s=p.read_text(encoding='utf-8',errors='surrogateescape')
for prefix,new in (
 ('| Walk/run with javelin |','| Walk/run with javelin | 0–127 / 256–383 plus x alternates | R106 full-count gait,R116 reduced walk and R117 reduced sprint 3D-approved; author waives further count-only previews | Native migration/export and game review remain |'),
 ('| Celebrate |','| Celebrate | Reuses idle loop A natively | R118 actual B3 celebration on current R90 sword/shield appearance PROPOSED after complete donor/preservation/contact/material review; R33/R70/R71 not approved | Author review, relaxed-idle transition and separate runtime cheer routing remain |')):
 old=next(r for r in s.splitlines() if r.startswith(prefix));s=s.replace(old,new,1)
p.write_text(s,encoding='utf-8',errors='surrogateescape')
p=REPO/'PROJECT_WORK_ITEMS.json';d=read(p);items=next(parent['items'] for parent in d['deliverables'] if parent['id']=='U-VAN')
for i in items:
 if i['id']=='U-VAN-02':i['evidence']='R105/R114 relaxed,R108/R115 attentive,R106 full-count gait,R116/R117 reduced gait and R111/R112/R113 throws3D-approved. Author waives further count-only previews; offline count/contact/export checks still required. R107 combat-only; rejected R109/R110 preserved. Native export/game acceptance remain open.'
 if i['id']=='U-VAN-03':i['evidence']='Prior dig/victory transfers rejected. R118 actual Hoplite B3 celebration on current Vanguard display rig proposed after full saved donor/asset/fist/mount/contact checks and complete two-view material inspection. Author verdict, relaxed-idle/native cheer routing and corrected complete Hoplite dig/fill transfer remain open.'
write(p,d)
p=REPO/'WORK_LOG.md';raw=p.read_bytes();marker=b'Vanguard actual Hoplite celebration R118';assert marker not in raw
raw=raw.rstrip()+b'\n| 2026-10-07 | Sol (Codex, Vanguard chat) | Vanguard actual Hoplite celebration R118 | art/vanguard/animation_review/victory_r118/, owned approval/checklist rows and U-VAN-02/03 evidence | PROPOSED full-body B3 celebration on preserved current sword/shield appearance; saved/contact/material checks passed; author review and native/export/game work pending |\n';p.write_bytes(raw)
print('R118 complete preview recorded; R117 verdict and count-review direction preserved.')
