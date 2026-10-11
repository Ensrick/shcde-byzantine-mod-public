"""Freeze the author-review candidate after actual complete visual self-review."""
from pathlib import Path
import json,hashlib,zipfile,subprocess,sys,copy,shutil
H=Path(__file__).resolve().parent;R=H.parents[2];P=H.parent;shared=R.parent/'shcde-byzantine-mod'
def sha(p):
 q=hashlib.sha256()
 with Path(p).open('rb') as f:
  while b:=f.read(1024*1024):q.update(b)
 return q.hexdigest()
S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));M=json.loads((H/'media_receipt.json').read_text(encoding='utf-8'));A=json.loads((H/'regression.json').read_text(encoding='utf-8'));RR=json.loads((H/'render_scene_receipt.json').read_text(encoding='utf-8'))
assert sha(S['scene'])==S['scene_sha256']==M['scene_sha256']==RR['scene_sha256']
assert len(RR['rows'])==4 and {r['view'] for r in RR['rows']}=={1,'rider_0','rider_2','rider_4'} and A['rejected_RED'] and A['candidate_GREEN'] and A['current_scene_sha256']==S['scene_sha256']
for z in M['outputs']+RR['rows']:assert sha(z['file'])==z['sha256']
review=dict(scene_sha256=S['scene_sha256'],self_review='Four current native frames: complete mounted quarter and rider front/side/back, plus matched rejected/candidate front comparison opened and inspected. Whole donor outfit retained below original head, shin panels face forward, source-head neck continuation visible.',protected_originals=S['reopened_checks'],limits='Current static neck/outfit review. Five equipped idle phase preservation samples belong to the unchanged full-outfit source before neck correction. Not current eight-direction, all-action fit or finish/team/loadout propagation.',author_review='pending',installed=False)
(H/'review_receipt.json').write_text(json.dumps(review,indent=2),encoding='utf-8')
logs=H/'logs';logs.mkdir(exist_ok=True)
for tag in ['mam_r87_neck_outfit_probe','mam_r87_complete_nordwar_build','mam_r87_complete_nordwar_build_v1','mam_r87_saved_scope_audit','mam_r87_saved_scope_diagnostic','mam_r87_full_native_review','mam_r87_actual_neck_boundary','mam_r87b_actual_neck_correction','mam_r87b_authentic_neck_corrected','mam_r87b_saved_neck_named_guard','mam_r87b_quick_neck_views']:
 for ext in ['log','err']:
  p=shared/'art/varangian/_scratch/logs'/f'{tag}.{ext}';assert p.exists(),p;shutil.copy2(p,logs/p.name)
paths=[(p,'review/'+p.relative_to(H).as_posix()) for p in H.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='package_receipt.json']
paths+=[(Path(S['scene']),'native/'+Path(S['scene']).name)]
paths+=[(Path(z['file']),'native_frames/'+Path(z['file']).name) for z in RR['rows']]
archive=Path('C:/Users/danjo/Downloads/Mameluke_R87_Complete_Nordwar_Outfit_Neck_Review.zip');assert not archive.exists()
manifest=[dict(name=n,sha256=sha(p),bytes=p.stat().st_size) for p,n in paths]
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for p,n in paths:z.write(p,n)
 z.writestr('MANIFEST.json',json.dumps(dict(scene_sha256=S['scene_sha256'],source_sha256=S['source_sha256'],donor_sha256=S['donor_sha256'],files=manifest,author_review='pending',installed=False,scope='Private packed native review backup; original donor and R85/R86 preserved separately, including verified R86 Downloads backup. Inherited licenses remain; not a public game/assets package.'),indent=2))
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for row in manifest:
  q=hashlib.sha256()
  with z.open(row['name']) as f:
   while b:=f.read(1024*1024):q.update(b)
  assert q.hexdigest()==row['sha256'],row['name']
(H/'package_receipt.json').write_text(json.dumps(dict(archive=str(archive),sha256=sha(archive),bytes=archive.stat().st_size,entries=len(manifest)+1,all_member_crc_and_sha_verified=True,scene_sha256=S['scene_sha256'],author_review='pending',installed=False),indent=2),encoding='utf-8')
line='2026-10-10 Sol R87 COMPLETE NORDWAR OUTFIT native review candidate: author rejected R86c missing full outfit/leg armor/neck. Actual donor faces+Y by original helmet nasal opening and boot toes; R86 had fitted it backwards. R87 fits the whole Torso/boots with corrected facing, keeps all5994 torso vertices including belt/straps/medallion/lower coat/trousers, front-facing shin armor, and restores a62-face neck continuation derived from31 actual original head-neck boundary points and current skin material, original head unchanged. The first skin-painted tunic-collar trial is hidden and preserved separately. Donor Helm excluded, existing helmet/head/fists/grips/sash/equipment/horse/actions preserved. All original meshes/materials/actions and rig pose protected after current neck save/reopen; full outfit source separately passed5 original equipped idle phase preservation samples. Saved-native partial-versus-whole torso/orientation/neck RED GREEN;4 current native Cycles views (mounted quarter and rider front/side/back) and matched front comparison self-reviewed. Native '+S['scene_sha256']+'. Verified private Downloads review ZIP. Author verdict pending; fitting refinements/all actions/finish and team variants/gallery/bow audit/export/runtime/install remain OPEN. No game or desktop control; rejected R86 evidence preserved.'
for n in ['TRACKER.md','DESIGN.md','CODEX_HANDOFF_2026-10-07.md']:
 with (P/n).open('a',encoding='utf-8') as f:f.write('\n'+line+'\n')
with (shared/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n'+line+'\n')
def find(x):
 if isinstance(x,dict):
  if x.get('id')=='X-MAMELUKE-01':return x
  for v in x.values():
   z=find(v)
   if z:return z
 elif isinstance(x,list):
  for v in x:
   z=find(v)
   if z:return z
p=shared/'PROJECT_WORK_ITEMS.json';raw=p.read_bytes().decode('utf-8');before=json.loads(raw);row=find(before);assert row
start=raw.index('"id": "X-MAMELUKE-01"');pos=raw.index('"evidence": ',start)+len('"evidence": ');old,n=json.JSONDecoder().raw_decode(raw[pos:]);assert old==row['evidence']
new=raw[:pos]+json.dumps(old+' '+line,ensure_ascii=False)+raw[pos+n:];expected=copy.deepcopy(before);find(expected)['evidence']+=' '+line;assert json.loads(new)==expected;assert p.read_bytes().decode('utf-8')==raw,'Concurrent board edit';p.write_bytes(new.encode('utf-8'))
for args in [['--render'],[]]:subprocess.run([sys.executable,'-X','utf8',str(shared/'tools/project_work_items.py')]+args,cwd=shared,check=True)
print('R87 native/media/private ZIP verified',len(manifest)+1)
