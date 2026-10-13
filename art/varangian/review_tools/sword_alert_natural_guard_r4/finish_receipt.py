"""Verify inspected complete C, frozen failures and scoped approvals; author pending."""
import json,hashlib,datetime,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_natural_guard_r4'
read=lambda p:json.loads(p.read_text(encoding='utf-8'));sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();rel=lambda p:p.relative_to(R).as_posix()
b=read(O/'build_receipt_c.json');m=read(O/'manifest_c.json');v=read(H/'VISUAL_REVIEW_C.json');ph=read(H/'PHASE_VISUAL_C.json');reg=read(O/'regression_c.json');progress=read(O/'progress_c.json')
assert not m['failures'] and m['sampled_poses']==181
assert sha(O/b['candidate'])==b['candidate_sha256']==m['candidate_sha256']==v['candidate_sha256']==ph['candidate_sha256']==reg['candidate_sha256'];assert sha(R/b['source'])==b['source_sha256'];assert len(reg['tests'])==23 and all(t['passed'] for t in reg['tests'])
assert v['state']=='COMPLETE_NATIVE_BANK_SELF_REVIEW' and v['unique_native_frames_inspected']==270 and len(v['opened_banks'])==24;assert ph['state']=='PHASE_SELF_REVIEW_COMPLETE' and len(ph['opened'])==16;assert progress['state']=='COMPLETE_MEDIA_PENDING_SELF_REVIEW'
for mapping in [v['opened_banks'],ph['opened']]:
 for p,d in mapping.items():assert sha(R/p)==d,p
renders=read(O/'render_receipt_c.json');media=read(O/'media_receipt_c.json');videos=read(O/'video_receipt_c.json');assert set(renders)==set(media)==set(videos)=={'game','quarter','side'}
for view in renders:
 rr=renders[view];mr=media[view];vr=videos[view];assert rr['candidate_sha256']==mr['candidate_sha256']==vr['candidate_sha256']==b['candidate_sha256'];assert len(rr['frames'])==mr['native_frame_count']==len(mr['video_input_hashes'])==90;assert vr['frames']==180 and vr['fps']==30 and vr['seconds']==6 and vr['size']==[420,480]
 for n,d in rr['frames'].items():assert sha(O/'frames_c'/view/n)==d
 for n,d in mr['video_input_hashes'].items():assert sha(O/'video_inputs_c'/view/n)==d
 for bank in mr['banks']:assert sha(O/bank['file'])==bank['sha256']==v['opened_banks'][rel(O/bank['file'])]
 assert sha(O/vr['file'])==vr['sha256'];vr['bytes']=(O/vr['file']).stat().st_size
stages={}
for n in ['build_i','regression_d','check_c','proof_e','render_c','package_c','encode_c']:
 p=O/(n+'_worker.json');x=read(p);assert x['state']=='COMPLETE' and x['exit_code']==0;stages[n]={'state':x['state'],'exit_code':x['exit_code'],'start_utc':x['start_utc'],'end_utc':x['end_utc'],'worker_file':rel(p),'worker_sha256':sha(p)}
prior_counts={}
for label,p in [('rejected_R3',R/'art/varangian/review_tools/sword_alert_arm_guard_r3/REVIEW_RECEIPT.json'),('rejected_R2',R/'art/varangian/review_tools/sword_alert_point_up_r2/REVIEW_RECEIPT.json'),('original_G',R/'art/varangian/review_tools/sword_alert_idle_r1/REVIEW_RECEIPT.json')]:
 x=read(p)
 for n,d in x['files'].items():assert sha(R/n)==d,n
 prior_counts[label]=len(x['files'])
frozen={}
for p in H.glob('FAILED_*.json'):
 x=read(p);assert sha(R/x['raw_archive'])==x['raw_archive_sha256']
 for pin in x.get('archived_file_pins',{}).values():assert sha(R/pin['archive'])==pin['sha256']
 frozen[rel(p)]=sha(p)
approved={}
for p in [R/'art/varangian/review_tools/sword_weighted_sword_idle_r5/AUTHOR_SHIELD_APPROVAL_2026-10-10.json',R/'art/varangian/review_tools/sword_rear_cloak_review_r1/AUTHOR_SWORD_APPROVAL_2026-10-11.json',R/'tools/art_review_cleanup/sweep_20261011/AUTHOR_CLOAK_APPROVAL_2026-10-11.json']:
 x=read(p);assert sha(R/x.get('native_scene',x.get('candidate')))==x['candidate_sha256'];approved[rel(p)]=sha(p)
 for n,d in x.get('media',x.get('displayed_media',x.get('preview_files',{}))).items():
  if isinstance(d,str) and len(d)==64:assert sha(R/n)==d,n
progress.update(state='COMPLETE_SELF_REVIEW_AUTHOR_PENDING',author_review='PENDING',unique_native_frames_inspected=270,opened_bank_count=24);(O/'progress_c.json').write_text(json.dumps(progress,indent=2)+'\n')
ranges={key:[min(x['controls'][key] for x in m['rows']),max(x['controls'][key] for x in m['rows'])] for key in ['elbow_outward_m','flex_deg','swing_deg','twist_deg','forearm_roll_deg']};ranges['sword_elevation_deg']=[min(x['sword_elevation_deg'] for x in m['rows']),max(x['sword_elevation_deg'] for x in m['rows'])]
paths=[p for p in H.rglob('*') if p.is_file() and p.name!='REVIEW_RECEIPT.json' and p.suffix in ('.py','.md','.json','.txt')]+[O/'candidate_c.blend',O/'candidate_b.blend',O/'changes.md',O/'progress_c.json']
paths+=sorted(p for p in O.glob('*') if p.is_file() and p.suffix in ('.json','.log','.err','.mp4','.jpg'))+sorted((O/'proof_e').glob('*.png'))
receipt={'state':'PROPOSED_COMPLETE_NATIVE_NATURAL_ALERT_AUTHOR_PENDING','date_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_head':subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),'candidate':rel(O/b['candidate']),'candidate_sha256':b['candidate_sha256'],'source':b['source'],'source_sha256':b['source_sha256'],'native_sampled_poses':181,'native_guard_regression_tests':23,'native_rendered_and_inspected_frames':270,'native_opened_banks':24,'opened_phase_images':16,'motion_ranges':ranges,'failures':m['failures'],'stages':stages,'videos':videos,'visual_self_review':v,'check_limits':m['limits'],'prior_receipt_files_verified':prior_counts,'frozen_cases':frozen,'approved_sources_verified':approved,'deployment':'NONE; source preview, author pending; no sprites/export/install/runtime/game/desktop','files':{rel(p):sha(p) for p in sorted(set(paths))}}
(H/'REVIEW_RECEIPT.json').write_bytes((json.dumps(receipt,indent=2)+'\n').encode());print('NATURAL_C_RECEIPT_COMPLETE',b['candidate_sha256'],ranges,flush=True)
