"""Freeze actual self-reviewed full outfit and verify every private backup member."""
from pathlib import Path
import json,hashlib,zipfile,subprocess,sys,copy,shutil
H=Path(__file__).resolve().parent;R=H.parents[2];P=H.parent;shared=R.parent/'shcde-byzantine-mod'
def sha(p):
 q=hashlib.sha256()
 with Path(p).open('rb') as f:
  while b:=f.read(1024*1024):q.update(b)
 return q.hexdigest()
S=json.loads((H/'final_scene_receipt.json').read_text(encoding='utf-8'));M=json.loads((H/'media_receipt.json').read_text(encoding='utf-8'));A=json.loads((H/'size_skin_regression.json').read_text(encoding='utf-8'));RR=json.loads((H/'render_final_scene_receipt.json').read_text(encoding='utf-8'))
assert sha(S['scene'])==S['scene_sha256']==M['scene_sha256']==RR['scene_sha256']
assert len(RR['rows'])==12 and A['green_scale_uv_weights_packed_maps']
for z in M['outputs']+RR['rows']:assert sha(z['file'])==z['sha256']
review=dict(scene_sha256=S['scene_sha256'],self_review='Six final composed images opened and inspected: entire new below-head outfit, front/side/back, eight mounted directions. Fragment on old wrong arm-region candidate corrected in real native garment skinning and re-reviewed.',original_head_hands_rig_and_equipment_protected=S['reopened_checks'],limits='Static native design + five numeric relaxed-idle phases. Not all-action intersection, all-finish/team/loadout or final game certification.',author_review='pending',installed=False)
(H/'review_receipt.json').write_text(json.dumps(review,indent=2),encoding='utf-8')
logs=H/'logs';logs.mkdir(exist_ok=True)
for tag in ['mam_r86_probe_correct_path','mam_r86_donor_review','mam_r86c_resolved_garment_regions','mam_r86c_final_native_audit','mam_r86c_full_eight_facings','mam_r86b_fragment_actual_camera']:
 for ext in ['log','err']:
  p=shared/'art/varangian/_scratch/logs'/f'{tag}.{ext}'
  assert p.exists(),p;shutil.copy2(p,logs/p.name)
paths=[(p,'review/'+p.relative_to(H).as_posix()) for p in H.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='package_receipt.json']
paths+=[(Path(S['scene']),'native/'+Path(S['scene']).name),(Path(S['donor_scene']),'source/Fantasy_Scaled_Armor_H9_Original_Prepared.blend')]
paths+=[(Path(z['file']),'native_frames/'+Path(z['file']).name) for z in RR['rows']]
archive=Path('C:/Users/danjo/Downloads/Mameluke_R86_Full_Scale_Outfit_Review.zip');assert not archive.exists()
manifest=[dict(name=n,sha256=sha(p),bytes=p.stat().st_size) for p,n in paths]
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for p,n in paths:z.write(p,n)
 z.writestr('MANIFEST.json',json.dumps(dict(scene_sha256=S['scene_sha256'],source_sha256=S['source_sha256'],donor_sha256=S['donor_sha256'],files=manifest,author_review='pending',installed=False,scope='Private native review backup, not standalone game/community distributable. Earlier source native and inherited asset dependencies retain separate records.'),indent=2))
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for row in manifest:
  q=hashlib.sha256()
  with z.open(row['name']) as f:
   while b:=f.read(1024*1024):q.update(b)
  assert q.hexdigest()==row['sha256'],row['name']
(H/'package_receipt.json').write_text(json.dumps(dict(archive=str(archive),sha256=sha(archive),bytes=archive.stat().st_size,entries=len(manifest)+1,all_member_crc_and_sha_verified=True,scene_sha256=S['scene_sha256'],author_review='pending',installed=False),indent=2),encoding='utf-8')
line='2026-10-10 Sol R86c FULL SCALE OUTFIT READY FOR AUTHOR NATIVE REVIEW: replaces the whole below-head Mameluke body outfit with fitted/skinned actual Nordwar Fantasy scaled armor Torso/boots, original authored UV/PBR maps; old lamellar body/limbs/mail liner hidden. Current head/face/beard/helmet/turban, hands/fingers, sash, shield/weapons/quivers, horse/tack, all original mesh/shader/action state protected after save/reopen and5 native idle phase samples. Full8 mounted views +4 unobscured rider views self-reviewed. R85 torso-only rejected; failed oversized import and R86b misclassified hem fragment retained. Actual saved-native size and component56 skin-weight RED/GREEN passed. Verified private Downloads zip. Final native '+S['scene_sha256']+'. Native author approval pending; other finishes/teams/loadouts, all-action garment fit, variant gallery, bow bank audit and game integration still open. No sprites/runtime/game/desktop/install.'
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
start=raw.index('"id": "X-MAMELUKE-01"');pos=raw.index('"evidence": ',start)+len('"evidence": ');old,n=json.JSONDecoder().raw_decode(raw[pos:]);assert old==row['evidence'];add=' '+line
new=raw[:pos]+json.dumps(old+add,ensure_ascii=False)+raw[pos+n:];expected=copy.deepcopy(before);find(expected)['evidence']+=add;assert json.loads(new)==expected;assert p.read_bytes().decode('utf-8')==raw,'Concurrent board edit';p.write_bytes(new.encode('utf-8'))
for args in [['--render'],[]]:subprocess.run([sys.executable,'-X','utf8',str(shared/'tools/project_work_items.py')]+args,cwd=shared,check=True)
print('R86c full outfit native/media/private archive verified',len(manifest)+1)
