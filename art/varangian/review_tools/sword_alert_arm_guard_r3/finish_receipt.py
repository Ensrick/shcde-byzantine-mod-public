"""Refuse incomplete visual review, stale candidate/media and changed failures."""
import json,hashlib,datetime,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_arm_guard_r3'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def rel(p):return p.relative_to(R).as_posix()
b=read(O/'build_receipt_b.json');m=read(O/'manifest_b.json');v=read(H/'VISUAL_REVIEW_B.json');ph=read(H/'PHASE_VISUAL_B.json');reg=read(O/'regression_b.json');progress=read(O/'progress_b.json');assert not m['failures'] and m['sampled_poses']==181
assert sha(O/b['candidate'])==b['candidate_sha256']==m['candidate_sha256']==v['candidate_sha256']==ph['candidate_sha256']==reg['candidate_sha256'];assert sha(R/b['source'])==b['source_sha256'];assert sha(R/b['intermediate_guard_source'])==b['intermediate_guard_sha256'];assert len(reg['tests'])==13 and all(t['passed'] for t in reg['tests'])
assert v['state']=='COMPLETE_NATIVE_BANK_SELF_REVIEW' and v['unique_native_frames_inspected']==270 and len(v['opened_banks'])==24;assert ph['state']=='PHASE_SELF_REVIEW_COMPLETE' and len(ph['opened'])==16;assert progress['state']=='COMPLETE_MEDIA_PENDING_SELF_REVIEW'
for mapping in [v['opened_banks'],ph['opened']]:
 for p,d in mapping.items():assert sha(R/p)==d,p
renders=read(O/'render_receipt_b.json');media=read(O/'media_receipt_b.json');videos=read(O/'video_receipt_b.json');assert set(renders)==set(media)==set(videos)=={'game','quarter','side'}
for view in renders:
 rr=renders[view];mr=media[view];vr=videos[view];assert rr['candidate_sha256']==mr['candidate_sha256']==vr['candidate_sha256']==b['candidate_sha256'];assert len(rr['frames'])==mr['native_frame_count']==len(mr['video_input_hashes'])==90;assert vr['frames']==180 and vr['fps']==30 and vr['seconds']==6 and vr['size']==[420,480]
 for n,d in rr['frames'].items():assert sha(O/'frames_b'/view/n)==d
 for n,d in mr['video_input_hashes'].items():assert sha(O/'video_inputs_b'/view/n)==d
 for bank in mr['banks']:assert sha(O/bank['file'])==bank['sha256']==v['opened_banks'][rel(O/bank['file'])]
 assert sha(O/vr['file'])==vr['sha256'];vr['bytes']=(O/vr['file']).stat().st_size
stages={}
for n in ['audit','build_a','fit_b','regression_b','check_b','proof_b','render_b','package_b','encode_b']:
 x=read(O/(n+'_worker.json'));assert x['state']=='COMPLETE' and x['exit_code']==0;stages[n]=x
frozen={}
for p in H.glob('FAILED_*.json'):
 x=read(p)
 for n,d in x.get('evidence',{}).items():assert sha(R/n)==d,n
 frozen[rel(p)]=sha(p)
failure=read(H/'FAILED_R2_A.json');prior=R/failure['receipt'];assert sha(prior)==failure['receipt_sha256'];old=read(prior)
for n,d in old['files'].items():assert sha(R/n)==d,n
old_g=read(R/'art/varangian/review_tools/sword_alert_idle_r1/REVIEW_RECEIPT.json')
for n,d in old_g['files'].items():assert sha(R/n)==d,n
approved={}
for p in [R/'art/varangian/review_tools/sword_weighted_sword_idle_r5/AUTHOR_SHIELD_APPROVAL_2026-10-10.json',R/'art/varangian/review_tools/sword_rear_cloak_review_r1/AUTHOR_SWORD_APPROVAL_2026-10-11.json',R/'tools/art_review_cleanup/sweep_20261011/AUTHOR_CLOAK_APPROVAL_2026-10-11.json']:
 x=read(p);assert sha(R/x.get('native_scene',x.get('candidate')))==x['candidate_sha256'];approved[rel(p)]=sha(p)
 for n,d in x.get('media',x.get('displayed_media',x.get('preview_files',{}))).items():
  if isinstance(d,str) and len(d)==64:assert sha(R/n)==d,n
progress.update(state='COMPLETE_SELF_REVIEW_AUTHOR_PENDING',author_review='PENDING',unique_native_frames_inspected=270,opened_bank_count=24);(O/'progress_b.json').write_text(json.dumps(progress,indent=2)+'\n')
ranges={key:[min(x['controls'][key] for x in m['rows']),max(x['controls'][key] for x in m['rows'])] for key in ['elbow_outward_m','flex_deg','swing_deg','twist_deg']};ranges['sword_elevation_deg']=[min(x['sword_elevation_deg'] for x in m['rows']),max(x['sword_elevation_deg'] for x in m['rows'])]
(O/'changes.md').write_text('Native sword-arm shoulder swing/twist drivers, single elbow hinge, fixed joint offsets/scale and control curves added.\nOriginal source wrists/fingers/hand shape/grip and all native body/left-arm channels preserved; right elbow moved outward and opened.\nBounded12mm right shoulder-wrap clearance key, original collar/back seam/material/UV/weight/source keys retained; kinematic cloth.\n181 saved half-frame poses,13 actual native guard regression fixtures,16 phases and270 full native game/quarter/side frames inspected.\nPROPOSED author review pending,8/9 other action approvals intact; no sprites/export/install/runtime/game/desktop.\n')
paths=[p for p in H.rglob('*') if p.is_file() and p.name!='REVIEW_RECEIPT.json' and p.suffix in ('.py','.md','.json','.txt')]+[R/'art/varangian/AGENTS.md',R/'art/varangian/POSE_CONTROLS.md',O/'candidate_b.blend',O/'changes.md',O/'progress_b.json']
paths+=sorted(p for p in O.glob('*') if p.is_file() and p.suffix in ('.json','.log','.err','.mp4','.jpg'))+sorted((O/'proof_b').glob('*.png'))
receipt={'state':'PROPOSED_COMPLETE_NATIVE_GUARDED_ALERT_AUTHOR_PENDING','date_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_head':subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),'candidate':rel(O/b['candidate']),'candidate_sha256':b['candidate_sha256'],'source':b['source'],'source_sha256':b['source_sha256'],'native_sampled_poses':181,'native_guard_regression_tests':13,'native_rendered_and_inspected_frames':270,'native_opened_banks':24,'opened_phase_images':16,'motion_ranges':ranges,'failures':m['failures'],'stages':stages,'videos':videos,'visual_self_review':v,'check_limits':m['limits'],'failed_r2_prior_files_verified':len(old['files']),'failed_g_prior_files_verified':len(old_g['files']),'frozen_cases':frozen,'approved_sources_verified':approved,'deployment':'NONE; source preview, author pending; no sprites/export/install/runtime/game/desktop','files':{rel(p):sha(p) for p in sorted(set(paths))}};(H/'REVIEW_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n');print('GUARDED_B_RECEIPT_COMPLETE',b['candidate_sha256'],ranges,flush=True)
