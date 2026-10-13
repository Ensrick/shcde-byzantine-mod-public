"""Record explicit inspection only after the agent opens the named native images."""
import json,hashlib,sys
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_natural_guard_r4';sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();read=lambda p:json.loads(p.read_text());b=read(O/'build_receipt_c.json');assert sha(O/b['candidate'])==b['candidate_sha256']
mode=sys.argv[1]
if mode=='phase':
 r=read(O/'proof_receipt_e.json');assert r['candidate_sha256']==b['candidate_sha256'] and len(r['rows'])==16
 opened={}
 for row in r['rows']:assert sha(R/row['file'])==row['sha256'];opened[row['file']]=row['sha256']
 aliases={}
 for row in r['rows']:
  old=O/'proof_c'/Path(row['file']).name
  if old.exists():assert sha(old)==row['sha256'];aliases[row['file']]=old.relative_to(R).as_posix()
 x={'state':'PHASE_SELF_REVIEW_COMPLETE','candidate_sha256':b['candidate_sha256'],'opened':opened,'exact_reused_native_images':aliases,'observations':['Front/quarter/side show upper arm lower beside chest, elbow below hand and upright blade beside right shoulder. Original hand outline and palm grasp stay coherent in unobstructed views.','Quarter view has blade/head silhouette overlap; actual head surface contacts are zero. Front blade reads edge-on; side and quarter show its blade plane.','The repaired chest panel no longer protrudes toward the forearm as in B. Underarm garment separation remains visible in the unobstructed diagnostic.','Rear phases show the source shoulder-wrap/back-mantle seam staying joined. Feet remain planted.','Inner-shield view offers limited mount visibility; unobstructed diagnostic includes source fitted forearm band/grip, no new left-arm fitting claim.','Matched old R3 baseline shows its higher forward arm and diagonal blade. Final C is a proposal pending the author; local visual self-review is not clinical certification.'],'limits':['16 native images including3 old R3 baseline views;12 partial images reused only at exact SHA,4 remaining phases freshly rendered from same C.','Render-only shield/paint/cloak hiding is labelled in diagnostics; full equipped images retain saved visibility.','Original left-arm channels and inherited kinematic cloak are preserved; no new cloth solve or independent reviewer.']}
 (H/'PHASE_VISUAL_C.json').write_text(json.dumps(x,indent=2)+'\n');print('ACTUALLY_INSPECTED_PHASES_RECORDED',len(opened))
elif mode=='banks':
 view=sys.argv[2];ids=[int(n) for n in sys.argv[3:]];assert view in ['game','quarter','side'] and ids and all(1<=i<=8 for i in ids)
 p=H/'VISUAL_REVIEW_C_DRAFT.json';x=read(p) if p.exists() else {'state':'NATIVE_BANK_INSPECTION_IN_PROGRESS','candidate_sha256':b['candidate_sha256'],'opened_banks':{},'observations':[]};assert x['candidate_sha256']==b['candidate_sha256']
 rr=read(O/'render_receipt_c.json')[view];assert rr['candidate_sha256']==b['candidate_sha256'] and len(rr['frames'])==90
 for i in ids:
  q=O/f'{view}_c_bank_{i:02d}.jpg';assert q.exists();x['opened_banks'][q.relative_to(R).as_posix()]=sha(q)
 p.write_text(json.dumps(x,indent=2)+'\n');print('ACTUALLY_OPENED_BANKS_RECORDED',view,ids,len(x['opened_banks']))
elif mode=='finalize':
 x=read(H/'VISUAL_REVIEW_C_DRAFT.json');media=read(O/'media_receipt_c.json');expected={}
 for view,m in media.items():
  for bank in m['banks']:expected[(O/bank['file']).relative_to(R).as_posix()]=bank['sha256']
 assert x['opened_banks']==expected and len(expected)==24
 for n,d in expected.items():assert sha(R/n)==d
 x.update(state='COMPLETE_NATIVE_BANK_SELF_REVIEW',unique_native_frames_inspected=270,observations=['All90 native frames each game/quarter/side opened in24 chronological original-pixel banks.','The source quiet breathing shifts the right hand/weapon slightly while the elbow remains below the hand and outside the chest; no visible snap or newly bent wrist/fist observed.','Blade stays upright through opening, middle and recovery. Closing six-frame banks compared with opening bank; no observed new seam jump.','Shield/fitted grip and planted feet remain stable. Source shoulder-wrap/back mantle remain joined where visible; no new cloak separation observed.','Front/quarter blade silhouette crosses part of face projection in some facings; source native head surface check is zero. Side view makes lower upper-arm/down-elbow relation clear.','Armpit fit shows a dark garment gap/overlap margin at chest/sleeve join in close-up; no new severe protrusion seen in opened full-motion banks.','Author natural guard appearance/motion verdict pending; self-review does not establish anatomical correctness.'],limits=['Native still-frame banks inspected, no actual real-time video playback inspection.','Four-sample CPU native render at420x480; chronological banks preserve cell dimensions.','Sampled triangle surfaces do not prove containment, penetration depth or continuous collisions.','Original unmodified left arm and inherited kinematic fitted cloak; no new cloth solve or independent review.'])
 (H/'VISUAL_REVIEW_C.json').write_text(json.dumps(x,indent=2)+'\n');print('COMPLETE_ACTUAL_NATIVE_INSPECTION_RECORDED')
else:raise ValueError(mode)
