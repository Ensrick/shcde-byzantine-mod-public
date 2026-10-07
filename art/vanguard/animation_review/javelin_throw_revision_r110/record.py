"""Update only this action's review records and Vanguard work-item evidence."""
import json,sys,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3];AR=HERE.parent
quotes=['The javelin throw his arm has the elbow twisted too far inward and he weirdly has his hand come down excessively slow when he releases it. We should fix that','Have him also take wider stance in the legs to support himself when he steps back. His legs/feet are too close together']
old=AR/'javelin_throw_grip_r109';src=json.loads((old/'manifest.json').read_text())
rejection={'date':'2026-10-07','review_state':'REJECTED complete 3D throw; grip preservation evidence retained','source_commit':'9049ff89','scene_sha256':src['sha256'],'author_reports':quotes,'installed_in_game':False,'preserved_approvals':['R105 spare grip/relaxed idle','R108 lower attentive idle'],'follow_up':'../javelin_throw_revision_r110/FAILURE_REVIEW.md'}
(old/'rejection.json').write_text(json.dumps(rejection,indent=2)+'\n')
p=AR/'CURRENT_REVIEW.json';d=json.loads(p.read_text());d['javelin_throw_grip_r109']['status']=rejection['review_state'];d['javelin_throw_grip_r109']['author_review']='rejected';d['javelin_throw_grip_r109']['rejection']='javelin_throw_grip_r109/rejection.json'
complete='--review-inspected' in sys.argv
if complete:
 m=json.loads((HERE/'manifest.json').read_text());c=json.loads((HERE/'saved_checks.json').read_text());assert c['sha256']==m['sha256'] and c['gates_passed'];root=Path(m['raw_render_root'])/'review';views={}
 for v in ('front_quarter','side','sword_side','rear_quarter','game'):
  receipt=json.loads((HERE/f'{v}_receipt.json').read_text());assert len(receipt['frames'])==50 and receipt['sha256']==m['sha256']
  files=[root/f'vanguard_javelin_throw_{v}_r110.gif',root/f'all_phases_{v}_1.jpg',root/f'all_phases_{v}_2.jpg'];assert all(f.is_file() for f in files)
  views[v]=[{'path':str(f),'sha256':hashlib.sha256(f.read_bytes()).hexdigest()} for f in files]
 media={'sha256':m['sha256'],'state':'PROPOSED','author_review':'pending','views':views,'visual_inspection':'Sol self-review: complete 250 equipped material phases across five fixed views, entry/backswing/release/quick lowering/recovery. No image generation. Numeric gates are not author approval.','renderer':'Cycles CPU, source sprite lighting, six samples 512x512','gif_timing':'50 independently decoded frames at 50ms: 2500ms complete action','scope_limit':c['scope']}
 (HERE/'media_review.json').write_text(json.dumps(media,indent=2)+'\n')
 m.update(status='PROPOSED complete wider-stance/outward-elbow/shorter-recovery throw; saved checks and multi-angle review done, author verdict pending; no export/install',checks='saved_checks.json',media_review='media_review.json',preview_gifs=[v[0]['path'] for v in views.values()],motion_source={'asset':'art/shared_humanoid/assets/UAL2_Standard.glb','sha256':'8cee20ab1bc55130092447e810e26df22dd2803eccc54f52137a7d54d7ab88a8','clip':'OverhandThrow','license':'CC0','reviewed_reference':'art/reference_workflow/cases/vanguard-javelin-r74-donor/OverhandThrow_overview.jpg'});(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
 d['javelin_throw_revision_r110']={k:m[k] for k in ('scene','sha256','rig','action','frames','release_frame','status','author_review','installed_in_game','preview_gifs')};d['javelin_throw_revision_r110'].update(manifest='javelin_throw_revision_r110/manifest.json',checks='javelin_throw_revision_r110/saved_checks.json',media_review='javelin_throw_revision_r110/media_review.json',native_export_migration_done=False)
p.write_text(json.dumps(d,indent=2)+'\n')
p=AR.parent/'APPROVALS.md';s=p.read_text();s=s.replace('| Corrected spare grip through full javelin throw (R109) | PROPOSED |','| Corrected spare grip through full javelin throw (R109) | REJECTED full motion 2026-10-07 |').replace('corrected full throw awaits author verdict','full throw rejected: inward elbow, slow lowering and narrow support stance; original spare-fit evidence retained')
if complete and '| Wider braced javelin throw (R110) |' not in s:s+='\n| Wider braced javelin throw (R110) | PROPOSED | animation_review/javelin_throw_revision_r110/manifest.json | Author verdict pending | Outward complete-arm solve, wider rear-foot backstep, coupled faster recovery; original hands/left guard/kit retained. Saved checks and 250 material phases/five views inspected. Not exported or installed |\n'
p.write_text(s,newline='\n')
p=AR/'GAME_STATE_CHECKLIST.md';s=p.read_text();lines=s.splitlines();rows=[i for i,line in enumerate(lines) if line.startswith('| Javelin throw |')];assert len(rows)==1
lines[rows[0]]='| Javelin throw | 1496–1751; release phase 20 | R109 full motion rejected 2026-10-07: inward elbow, slow lowering, narrow support stance. '+('R110 complete correction PROPOSED; author review pending' if complete else 'R110 correction in progress')+' | Author multi-angle verdict; native phase/release mapping and count-kit export checks |'
p.write_text('\n'.join(lines)+'\n',newline='\n')
p=REPO/'PROJECT_WORK_ITEMS.json';d=json.loads(p.read_text());parent=next(p for p in d['deliverables'] if p['id']=='U-VAN');child=next(i for i in parent['items'] if i['id']=='U-VAN-02');assert child['status']=='open'
child['evidence']='R105 grip/relaxed idle and R108 attentive idle 3D-approved; R107 ranged-combat only. R109 full throw rejected for elbow/recovery/stance; '+('R110 complete correction proposed after saved regression and five-view material review. ' if complete else 'R110 correction in progress. ')+'Reduced-count/export coverage remains open.'
p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
print('Vanguard throw reopened; independently approved grip/idles preserved. R110 '+('PROPOSED' if complete else 'in progress')+'.')
