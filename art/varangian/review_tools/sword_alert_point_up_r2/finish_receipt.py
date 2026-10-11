"""Package actual completed evidence; refuse partial inspection or mixed candidates.

Run only after all24 native banks have actually been opened and recorded.
Does not grant author approval or touch a shared delivery row.
"""
import json,hashlib,datetime,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_point_up_r2'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def rel(p):return p.relative_to(R).as_posix()
m=read(O/'manifest_a.json');v=read(H/'VISUAL_REVIEW_A.json');phase=read(H/'PHASE_VISUAL_A.json');progress=read(O/'progress_a.json')
assert not m['failures'] and m['sampled_poses']==181
assert v['state']=='COMPLETE_NATIVE_BANK_SELF_REVIEW' and v['unique_native_frames_inspected']==270 and len(v['opened_banks'])==24
assert v['candidate_sha256']==phase['candidate_sha256']==m['candidate_sha256']==sha(O/m['candidate'])
assert phase['state']=='PHASE_SELF_REVIEW_COMPLETE' and len(phase['opened'])==16
assert sha(R/m['source'])==m['source_sha256']
assert progress['state']=='COMPLETE_MEDIA_PENDING_SELF_REVIEW'
stages={}
for name in ['build_a','proof_a','check_a','render_a','package_a','encode_a']:
 x=read(O/(name+'_worker.json'));assert x['state']=='COMPLETE' and x['exit_code']==0
 x['elapsed_seconds']=(datetime.datetime.fromisoformat(x['end_utc'])-datetime.datetime.fromisoformat(x['start_utc'])).total_seconds();stages[name]=x
media=read(O/'media_receipt_a.json');renders=read(O/'render_receipt_a.json');videos=read(O/'video_receipt_a.json')
assert set(media)==set(renders)==set(videos)=={'game','quarter','side'}
for paths in [v['opened_banks'],phase['opened']]:
 for p,d in paths.items():assert sha(R/p)==d,p
for view in ['game','quarter','side']:
 mr=media[view];rr=renders[view];vr=videos[view]
 assert mr['candidate_sha256']==rr['candidate_sha256']==vr['candidate_sha256']==m['candidate_sha256']
 assert len(rr['frames'])==len(mr['video_input_hashes'])==mr['native_frame_count']==90
 assert vr['frames']==180 and vr['seconds']==6 and vr['fps']==30 and vr['size']==[420,480]
 for name,d in rr['frames'].items():assert sha(O/'frames_a'/view/name)==d
 for name,d in mr['video_input_hashes'].items():assert sha(O/'video_inputs_a'/view/name)==d
 for bank in mr['banks']:assert sha(O/bank['file'])==bank['sha256']==v['opened_banks'][rel(O/bank['file'])]
 assert sha(O/vr['file'])==vr['sha256'];vr['bytes']=(O/vr['file']).stat().st_size
approved={}
for p in [R/'art/varangian/review_tools/sword_weighted_sword_idle_r5/AUTHOR_SHIELD_APPROVAL_2026-10-10.json',R/'art/varangian/review_tools/sword_rear_cloak_review_r1/AUTHOR_SWORD_APPROVAL_2026-10-11.json',R/'tools/art_review_cleanup/sweep_20261011/AUTHOR_CLOAK_APPROVAL_2026-10-11.json']:
 x=read(p);scene=R/x.get('native_scene',x.get('candidate'));assert sha(scene)==x['candidate_sha256'];approved[rel(p)]=sha(p)
 for name,d in x.get('media',x.get('displayed_media',x.get('preview_files',{}))).items():
  if isinstance(d,str) and len(d)==64:assert sha(R/name)==d
failures={}
for p in sorted(H.glob('FAILED_*.json')):
 x=read(p);n=0
 for name,d in x.get('evidence',{}).items():
  if isinstance(d,str) and len(d)==64:assert sha(R/name)==d,name;n+=1
 failures[rel(p)]={'sha256':sha(p),'pinned_files_verified':n,'state':x['state']}
rejection=read(H/'REJECTION_R1_G.json');prior=R/rejection['failed_source_receipt'];assert sha(prior)==rejection['failed_source_receipt_sha256'];old=read(prior)
for name,d in old['files'].items():assert sha(R/name)==d,name
failures['R1_G_author_rejection']={'record':rejection,'prior_pinned_files_verified':len(old['files'])}
pref=read(H/'PREFLIGHT1.json')
for name,d in pref['evidence'].items():assert sha(R/name)==d,name
failures['Minimal_raise_static_refusal']=pref
dependencies=read(H/'DEPENDENCIES.json')
for name,d in dependencies['files'].items():assert sha(R/name)==d,name
sources=read(H/'SOURCE_REFERENCE.json')
for name,d in sources['opened_evidence'].items():assert sha(R/name)==d,name
progress.update(state='COMPLETE_SELF_REVIEW_AUTHOR_PENDING',author_review='PENDING',unique_native_frames_inspected=270,opened_bank_count=24)
(O/'progress_a.json').write_text(json.dumps(progress,indent=2)+'\n',encoding='utf-8')
changes='\n'.join(['Sword now points up77..80deg throughout the complete alert breathing loop; right upper-arm orientation only.','Original local wrists/fingers, sword grip, left arm/shield hardware and all other G source motion/appearance preserved.','181 saved half-frame checks pass; G13.685deg baseline RED, known source garment/grasp/pommel contacts disclosed.','270 native game/quarter/side frames/24 banks and16 equipped phases self-inspected; three30fps six-second MP4s.','PROPOSED author motion pending; failed G frozen, inherited kinematic cloak, no sprites/export/install/runtime/game.'])+'\n'
(O/'changes.md').write_text(changes,encoding='utf-8')
paths=[p for p in H.rglob('*') if p.is_file() and p.name!='REVIEW_RECEIPT.json' and p.suffix in ('.py','.json','.md','.txt')]+[O/'candidate_a.blend',O/'changes.md',O/'before_after_front.jpg']
paths+=sorted(p for p in O.glob('*a*') if p.is_file())+sorted((O/'proof_a').glob('*.png'))+sorted(O.glob('*_bank_*.jpg'))+sorted(O.glob('alert_*_a.mp4'))
paths+=sorted(p for p in O.glob('probe*') if p.is_file())
receipt={'date_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_head':subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),'state':'PROPOSED_COMPLETE_NATIVE_PREVIEWS_AUTHOR_PENDING','candidate':rel(O/m['candidate']),'candidate_sha256':m['candidate_sha256'],'candidate_bytes':(O/m['candidate']).stat().st_size,'source':m['source'],'source_sha256':m['source_sha256'],'source_reference':sources,'native_sampled_poses':181,'failures':m['failures'],'native_unique_frames_per_view':90,'native_rendered_and_inspected_frames':270,'native_opened_banks':24,'opened_phase_images':16,'videos':videos,'stages':stages,'source_approvals_verified_unchanged':approved,'failed_cases_verified_unchanged':failures,'visual_self_review':v,'check_limits':m['limits'],'deployment':'NONE: no sprites/export/install/runtime/game/desktop or new author approval','files':{rel(p):sha(p) for p in sorted(set(paths))}}
(H/'REVIEW_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
print('FINAL_POINT_UP_REVIEW_RECEIPT',m['candidate_sha256'],'native_frames270','banks24','phase16','author_pending')
print('VIDEO_BYTES',{k:x['bytes'] for k,x in videos.items()})
