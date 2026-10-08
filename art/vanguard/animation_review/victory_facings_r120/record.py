"""Seal the actual complete facing review without claiming a game export."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;AR=HERE.parent;REPO=HERE.parents[3]
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
r=read(HERE/'render_receipt.json');f=read(HERE/'finish_receipt.json');a=read(HERE/'r119_approval.json')
assert r['sha256']==f['sha256']==a['sha256']==sha(r['scene'])
assert len(r['rows'])==f['finished_count']==336 and f['all_gif_decoded_pixels_and_durations_exact'] and f['loop_ms']==3500
root=Path(r['root'])/'review';files=[Path(f['preview']),root/'raised_all_eight_2x.png']+[root/f'all_phases_{i}.jpg' for i in (1,2,3)]
media={'state':'PROPOSED facing review; R119 source3D-approved','sha256':r['sha256'],'files':[{'path':str(p),'sha256':sha(p)} for p in files],
 'self_review':'Sol: all42 complete eight-facing boards inspected via three contact sheets, plus raised pose at2x nearest-neighbor. All eight silhouettes rotate in place around one fixed pivot; shield broad end remains up, kite tip down; original body/sword motion retained. Sparse edge-on sword pixels vary with facing as expected. No clipping, missing unit or direction-stuck image seen. No real-time playback inspection claim.',
 'limits':f['limits']+' Motion source approval and this offline render are separate from author acceptance of game sprites. No native mapping or game installation.'}
write(HERE/'media_review.json',media)
manifest={'scene':r['scene'],'sha256':r['sha256'],'rig':r['rig'],'action':r['action'],'status':'PROPOSED complete eight-facing sprite-size diagnostic; R119 source3D-approved','preview':f['preview'],'frames':[1,85],'phases':42,'facings':8,'source_approval':'r119_approval.json','render_receipt':'render_receipt.json','finish_receipt':'finish_receipt.json','media_review':'media_review.json','installed_in_game':False,'native_export_migration_done':False,'author_review':'pending facing diagnostic; source approved'}
write(HERE/'manifest.json',manifest)
p=AR/'CURRENT_REVIEW.json';d=read(p);assert 'victory_facings_r120' not in d
d['victory_facings_r120']={**manifest,'manifest':'victory_facings_r120/manifest.json','source_approval':'victory_facings_r120/r119_approval.json','render_receipt':'victory_facings_r120/render_receipt.json','finish_receipt':'victory_facings_r120/finish_receipt.json','media_review':'victory_facings_r120/media_review.json'};write(p,d)
p=AR/'GAME_STATE_CHECKLIST.md';s=p.read_text(encoding='utf-8',errors='surrogateescape');old=next(x for x in s.splitlines() if x.startswith('| Celebrate |'))
s=s.replace(old,'| Celebrate | Reuses idle loop A natively | R119 corrected sword/shield celebration 3D-approved; R120 complete eight-facing camera/readability diagnostic proposed after full inspection | Native migration, team-mask/atlas export, relaxed-idle transition and separate runtime cheer routing remain |',1);p.write_text(s,encoding='utf-8',errors='surrogateescape')
p=REPO/'PROJECT_WORK_ITEMS.json';d=read(p);i=next(i for parent in d['deliverables'] if parent['id']=='U-VAN' for i in parent['items'] if i['id']=='U-VAN-03')
i['evidence']='R119 complete corrected sword/shield celebration 3D-approved 2026-10-08; exact source bound to0bb8bc0a in victory_facings_r120/r119_approval.json. R120 complete336-phase eight-facing sprite-camera diagnostic inspected, fixed pivot/bounds and geometric shadows verified; proposed facing review, no mask/atlas/install. Native Cheer routing, idle transition/export/game acceptance and corrected complete Hoplite dig/fill transfer remain open; DIG_CURRENT R34 is an unapproved initial-pose reset.';write(p,d)
p=REPO/'WORK_LOG.md';raw=p.read_bytes();marker=b'Vanguard approved celebration facing check R120';rows=[x for x in raw.splitlines() if marker in x];assert len(rows)==1
new=b'| 2026-10-08 | Sol (Codex, Vanguard chat) | ~~Vanguard approved celebration facing check R120~~ | art/vanguard/animation_review/victory_facings_r120/, owned approval/checklist rows and U-VAN-03 evidence | R119 full celebration 3D-approved; R120 complete336-phase eight-facing fixed sprite camera/shadow diagnostic inspected. New facing verdict pending; native mapping, masks/atlas, idle transition/game Cheer and corrected dig remain open; no install |'
p.write_bytes(raw.replace(rows[0],new,1))
print('R120 full facing evidence sealed; R119 approval retained; export/game gaps open')
