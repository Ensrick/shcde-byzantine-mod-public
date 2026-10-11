from pathlib import Path
import json,hashlib,shutil,sys,ast
H=Path(__file__).resolve().parent;R=H.parents[3];assert '--visually-reviewed' in sys.argv,'Inspect all decoded-frame sheets and opposite phases first'
visibility=json.loads((H/'arrow_visibility_receipt.json').read_text())
for a,visible in [('death',False),('arrow',True)]:
 rec=json.loads((H/(a+'_scene_receipt.json')).read_text());v=visibility['actions'][a]
 assert v['scene_sha256']==rec['scene_sha256'] and v['integer_frames']==193 and v['arrow_visible']==visible
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();media=json.loads((H/'media_receipt.json').read_text());backup=[];observations=[]
for a in ['mace_cheer','lance_cheer','death','arrow']:
 rec=json.loads((H/(a+'_scene_receipt.json')).read_text());p=R/rec['scene'];assert sha(p)==rec['scene_sha256'];assert sha(Path(rec['motion_source']))==rec['motion_sha256'];assert sha(R/rec['appearance_source'])==rec['appearance_sha256'];check=json.loads((H/(a+'_checks.json')).read_text());assert check['scene_sha256']==rec['scene_sha256'];assert max(check['max_fidelity_error'].values())<3e-6
 render=json.loads((H/(a+'_render_receipt.json')).read_text());assert render['scene_sha256']==rec['scene_sha256']
 for f in render['frames']:assert sha(R/f['path'])==f['sha256']
 dest=Path('C:/CodexArtBackups/cataphract/scale_finish_r95/candidate')/rec['scene_sha256'][:16]/p.name;dest.parent.mkdir(parents=True,exist_ok=True)
 if not dest.exists():shutil.copy2(p,dest)
 assert sha(dest)==rec['scene_sha256'];backup.append({'action':a,'scene':rec['scene'],'sha256':rec['scene_sha256'],'backup':str(dest),'verified_equal':True})
 observations.append({'action':a,'integer_samples':check['integer_samples'],'contact_samples':check['contact_samples'],'native_source_flagged_phases':len(check['native_source_flags']),'native_control_samples':check.get('native_control_samples',check['integer_samples']),'rest_envelope_scope':check.get('rest_envelope_scope','Standing action rest-profile observations; raised-elbow style flags retained'),'maximum_weapon_contacts':{n:max(x['weapon_contacts'][n] for x in check['contacts']) for n in check['contacts'][0]['weapon_contacts']},'maximum_shield_contacts':{n:max(x['shield_contacts'][n] for x in check['contacts']) for n in check['contacts'][0]['shield_contacts']}})
for clip in media['clips']:
 for n,digest in clip['sha256'].items():assert sha(H/n)==digest
 for p in clip['audit_sheets']:assert Path(p).exists()
review=json.loads((H/'visual_review_progress.json').read_text())
assert set(review['actions'])==set(['mace_cheer','lance_cheer','death','arrow'])
assert sum(x['decoded_frames_inspected'] for x in review['actions'].values())==1122
for o in observations:
 check=json.loads((H/(o['action']+'_checks.json')).read_text())
 o['cape_armor_observations']={n:{'candidate_maximum':max(x['cape_armor_contacts'][n] for x in check['contacts']),'source_maximum':max(x['original_cape_armor_contacts'][n] for x in check['contacts']),'changed_sample_counts':sum(x['cape_armor_contacts'][n]!=x['original_cape_armor_contacts'][n] for x in check['contacts'])} for n in check['contacts'][0]['cape_armor_contacts']}
dependencies=[H/n for n in ['build.py','check.py','render.py','reference.py','compose.py','finalize_media.py','seal_review.py','verify_arrow_visibility.py','run.ps1','sources.json']]+[R/'art/cataphract/review/scale_movement_r92/native_keys.py',R/'art/cataphract/review/scale_movement_r92/shield_mount_reference.json',R/'art/cataphract/candidates/right_arm_guard_r1/controls.py',R/'art/cataphract/candidates/right_arm_guard_r1/guard.py',R/'art/cataphract/candidates/rear_trim_r7/common.py',R/'art/tools/gear_kit.py',R/'art/hoplite/sprites/sprite_config.json']
(H/'recipe_manifest.json').write_text(json.dumps({'dependencies':{p.relative_to(R).as_posix():sha(p) for p in dependencies},'scope':'Actual frozen recipe/helper hashes at review sealing; protected sources are separately pinned by scene receipts.'},indent=2)+'\n')
for p in H.glob('*.py'):ast.parse(p.read_text())
(H/'native_backup_manifest.json').write_text(json.dumps({'backups':backup,'sources_also_backed_up_before_mutation':True},indent=2)+'\n')
(H/'self_review.json').write_text(json.dumps({'status':'PROPOSED author review','reviewer':'Codex agent self-review; not independent or author acceptance','decoded_frames_visually_inspected':sum(x['decoded_frames'] for x in media['clips']),'opposite_phases_visually_inspected':36,'native_observations':observations,'review_scope':'Three complete native views/finish clips for each action, all decoded frames plus nine opposite phases. Steel/gilded full scale outfit and matching horse armor. Existing source contact/guard observations are recorded separately.','limits':'Finite saved-pose checks do not establish general anatomy, continuous collision or game readiness. Other shield/coat/loadout combinations, export/install and user verdict remain separate.'},indent=2)+'\n');print('Sealed four-action review; backup equality verified, author verdict pending')
