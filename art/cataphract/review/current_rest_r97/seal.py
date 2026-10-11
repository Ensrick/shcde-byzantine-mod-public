from pathlib import Path
import json,hashlib,ast,zipfile
H=Path(__file__).resolve().parent;R=H.parents[3]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for p in H.glob('*.py'):ast.parse(p.read_text())
actions=[];opened=[]
for mode,count in [('head_turn',24),('head_shake',39)]:
    rec=json.loads((H/(mode+'_scene_receipt.json')).read_text());assert sha(R/rec['scene'])==rec['scene_sha256']
    checks=json.loads((H/(mode+'_saved_checks.json')).read_text());media=json.loads((H/(mode+'_media_receipt.json')).read_text());render=json.loads((H/(mode+'_render_receipt.json')).read_text())
    assert checks['scene_sha256']==media['scene_sha256']==render['scene_sha256']==rec['scene_sha256']
    assert len(checks['native_phases'])==145 and len(checks['contact_phases'])==25 and media['native_distinct_frames']==count and media['decoded_movie_frames']==72 and media['duration_ms']==3600
    for m,v in media['media'].items():assert sha(H/m)==v
    for frame in render['frames']:assert sha(R/frame['path'])==frame['sha256']
    contacts={name:max(row['cape'][name] for row in checks['contact_phases']) for name in checks['contact_phases'][0]['cape']}
    maxima={k:max(abs(row[k]) for row in checks['native_phases']) for k in ['horse_basis','native_head_world','rider_world','rider_changed_basis','protected_bases','cape_expected_m','cape255_free_source_m','shield_mount_m']}
    opened+=media['audit_pages']+[mode+'_rider_closeups.jpg']
    actions.append({'action':mode,'native':rec['scene'],'sha256':rec['scene_sha256'],'native_phases':145,'equipped_contacts':25,'distinct_native_views_inspected':count*3,'cloth_contact_maxima':contacts,'fidelity_maxima':maxima,'author_status':'PENDING'})
reg=json.loads((H/'source_regression.json').read_text());assert all(x['native_head_world_max_error']==0 for x in reg['actions'])
contact_baseline=json.loads((H/'source_contact_comparison.json').read_text());assert contact_baseline['tail_counts_identical'] and len(contact_baseline['samples'])==25
review={'status':'PROPOSED limited source fitting; author review and physics gaps remain OPEN','reviewer':'Sol, same-agent visual self-review; no independent/author verdict','actions':actions,'native_distinct_view_frames_inspected':189,'closeup_views_inspected':8,'opened_pages':opened,'observations':'All six audit pages inspected at original resolution through gentle loop, shake lift/both lateral extremes/lowering/settling and quiet recovery, in three fixed native views; both four-angle rider sheets inspected. Extra carrier surface removed, current metallic outfit and helmet present, mounted round shield and mace remain attached through the shown motions. Source 3.6s clips decode completely. No assertion of interactive playback.','limits':['Original native cached cape replay with30-point shoulder fit; nonzero source/current torso seam contacts remain','Original skin-following idle horse armor; current-shell/secondary-motion comparison pending','Rigid current plume for these legacy rest sources; fresh idle plume physics pending','R81 approved handle offset preserved; positive grip and general anatomy not proven','Other armor/loadout/shield combinations, all-eight sprite facing export, carrier timing, runtime rare selection and author/game QA remain OPEN'],'sources':reg,'installed':False}
(H/'self_review.json').write_text(json.dumps(review,indent=2)+'\n')
review['limits'].insert(1,'Cape/upper-tail closure up to186 triangle pairs: actual original gentle-rest counts identical at25 phases; unresolved inherited contact omitted by old receipts. Rare-shake baseline not separately compared.')
review['limits'].insert(2,'Current scale torso up to183 cape/torso pairs versus16 on original torso; different surfaces, no equivalent-clearance proof. Production collision/contact gate remains blocked.')
review['source_contact_comparison']=contact_baseline
(H/'self_review.json').write_text(json.dumps(review,indent=2)+'\n')
progress={'owner':'Cataphract Codex R97','stage':'rest_outfit_fitting_self_reviewed_author_pending','job':None,'job_receipt':'_work/job.json','completed':['R96 walking pilot remains preserved','Two native145-sample rest captures, original72+72 head-matrix comparison exact','Current scale body/helmet/R81 shield assembly fitted to both original motions','Actual Blender library/visibility regression checks pass; failures preserved','189 distinct native view frames and8 closeups visually self-reviewed; both3.6second media read back'],'pending':review['limits'],'approval':'No new author approval; preserve R46/R48 and R92-R95 approvals','next':'Do not promote new fit without author verdict. Independent idle physics/current-shell, lance/shield coverage and R96 timing preparation remain authorized.'}
(H/'progress.json').write_text(json.dumps(progress,indent=2)+'\n')
recipes={p.name:sha(p) for p in H.iterdir() if p.is_file() and p.suffix in ['.py','.ps1']}
(H/'recipe_manifest.json').write_text(json.dumps({'recipes':recipes,'sources':{'primary_appearance':json.loads((H/'head_turn_scene_receipt.json').read_text())['appearance_sha256'],'protected_actor':json.loads((H/'head_turn_scene_receipt.json').read_text())['native_source']},'captures':json.loads((H/'preflight.json').read_text())['actions']},indent=2)+'\n')
key=actions[0]['sha256'][:16];dest=Path('C:/CodexArtBackups/cataphract/current_rest_r97')/key/'native_review_package_v2.zip';dest.parent.mkdir(parents=True,exist_ok=True);assert not dest.exists()
files=[p for p in H.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='native_backup_manifest.json' and p.suffix!='.index'];rows=[{'path':p.relative_to(H).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size} for p in files]
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_STORED) as z:
    for p in files:z.write(p,p.relative_to(H).as_posix())
with zipfile.ZipFile(dest) as z:
    assert len(z.infolist())==len(rows)
    for r in rows:assert hashlib.sha256(z.read(r['path'])).hexdigest()==r['sha256']
(H/'native_backup_manifest.json').write_text(json.dumps({'zip':str(dest),'sha256':sha(dest),'verified_entries':len(rows),'all_entries_read_back_and_match':True,'files':rows,'scope':'Owned R97 native candidates, complete review media/evidence and failed attempts only. Does not replace/publish protected source actors. Commit/tracking evidence written later is separate.'},indent=2)+'\n');print('R97 sealed limited fitting review / verified backup',len(rows),dest)
