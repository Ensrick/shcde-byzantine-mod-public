"""Seal actually inspected review media and verify a private native/evidence backup."""
from pathlib import Path
import json,hashlib,zipfile,shutil
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rec=read(H/'scene_receipt.json');check=read(H/'saved_checks_A.json');review=read(H/'agent_visual_review.json');media=read(H/'media_receipt.json')
assert sha(R/rec['scene'])==rec['scene_sha256']==check['candidate_sha256']==media['candidate_sha256']
assert sha(R/rec['source'])==rec['source_sha256']==check['source_sha256']
assert check['native_half_phases']==257 and check['maximum_rim_wrist_distance_m']<.010 and check['maximum_fist_crossings']==0 and check['maximum_lance_crossings']==0
assert check['full_original_rider_horse_pose_error']<3e-6 and check['approved_grip_error_m']<3e-6 and check['original_secondary_and_barding_maximum_world_error_m']<3e-6
assert review['status']=='SELF-REVIEWED; AUTHOR VERDICT PENDING'
seen={row['path'] for row in review['inspected_artifacts']}
for row in review['inspected_artifacts']:assert sha(R/row['path'])==row['sha256']
for name,item in media['media'].items():
 assert sha(H/name)==item['sha256']
 for path in item.get('audit_pages',[]):assert path in seen,path
 native_loop=read(H/'loop_render_receipt_A.json')
for receipt in ['proof_receipt_A.json','arm_proof_receipt_A.json','loop_render_receipt_A.json']:
 for row in read(H/receipt)['native_frames']:assert sha(R/row['path'])==row['sha256']
proofs=sum(len(read(H/f)['native_frames']) for f in ['proof_receipt_A.json','arm_proof_receipt_A.json'])
(H/'self_review.json').write_text(json.dumps({'reviewer':'Codex','date':'2026-10-13','status':review['status'],
 'native_candidate_sha256':rec['scene_sha256'],'actual_inspection':'agent_visual_review.json','whole_action_phases':257,
 'native_motion_images':len(native_loop['native_frames']),'native_proof_images':proofs,'decoded_composite_frames':192,
 'maximum_fitted_rim_distance_m':check['maximum_rim_wrist_distance_m'],'maximum_fist_or_lance_crossings':0,
 'full_rider_horse_pose_error':check['full_original_rider_horse_pose_error'],'grip_error_m':check['approved_grip_error_m'],
 'protected_secondary_geometry_error_m':check['original_secondary_and_barding_maximum_world_error_m'],
 'limitations':[check['limits'],'Shown scale/steel/lance/small-round/Black only. Other shields/coats/outfits/finishes and lance canter/rest still need source-specific checks.','No sprite export, runtime changes, game installation or acceptance.'],
 'installed':False},indent=2)+'\n',encoding='utf8')
(H/'changes.md').write_text('Lance carry fitted to the approved complete walking gait.\nOriginal fist/arm motion and source-matched R111 wrist/cuffs preserved; approved brighter helmet carried forward.\n257 saved half phases checked, plus complete native multi-angle/wrist/game-camera playback.\nOriginal horse, shield, barding, cape and plume retained; no new physics solve.\nAuthor review, lance canter/rest, variant coverage and single-gait sprite cadence remain separate; no install.\n',encoding='utf8')
with (H/'README.md').open('a',encoding='utf8') as f:
 f.write('\n## Completed review package\n\n**SELF-REVIEWED; AUTHOR VERDICT PENDING.** The saved candidate and grip/fit authority are in `scene_receipt.json`; whole-action checks are in `saved_checks_A.json`. `agent_visual_review.json` identifies the actual opened proofs and all decoded phases. The full walking clip, separate close wrist loop and 30° game-camera view retain source128-frame/40fps speed. Front, true side, quarter and unsaved unobstructed arm views were inspected at phases0/64/126. No sprites/install or whole-unit approval.\n')
paths={p.relative_to(H).as_posix():p for p in H.iterdir() if p.is_file() and p.name!='backup_manifest.json'}
for p in W.rglob('*'):
 if p.is_file() and not any(part in ['delivery_record','board_snapshot','__pycache__'] for part in p.parts):paths[p.relative_to(H).as_posix()]=p
dest=Path('C:/CodexArtBackups/cataphract/lance_walk_r112')/rec['scene_sha256'][:16];dest.mkdir(parents=True,exist_ok=True);archive=dest/'native_and_review.zip';assert not archive.exists()
estimate=sum(p.stat().st_size for p in paths.values());available=shutil.disk_usage(dest).free;assert available>estimate+1024**3
rows=[]
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_STORED) as z:
 for name,p in sorted(paths.items()):z.write(p,name);rows.append({'entry':name,'sha256':sha(p),'bytes':p.stat().st_size})
with zipfile.ZipFile(archive) as z:
 for row in rows:
  digest=hashlib.sha256()
  with z.open(row['entry']) as f:
   while chunk:=f.read(1024*1024):digest.update(chunk)
  assert digest.hexdigest()==row['sha256']
assert all(sha(paths[row['entry']])==row['sha256'] for row in rows)
(H/'backup_manifest.json').write_text(json.dumps({'archive':archive.as_posix(),'archive_sha256':sha(archive),'entries':rows,
 'all_entries_read_back':True,'estimated_payload_bytes':estimate,'available_bytes_before':available,
 'candidate_sha256':rec['scene_sha256'],'approved_source_unchanged':sha(R/rec['source'])==rec['source_sha256'],
 'scope':'Owned native/proof/full-review/reproduction evidence only. Original approved R92/R93/R108/R111 sources remain in their original locations; references are pinned, not overwritten. No Downloads scratch.'},indent=2)+'\n',encoding='utf8')
print('R112 exact native/evidence backup verified',len(rows),'entries',estimate,'payload bytes')
