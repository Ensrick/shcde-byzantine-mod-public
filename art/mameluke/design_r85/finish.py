"""After actual visual inspection, preserve and track the native scale candidate."""
from pathlib import Path
import json,hashlib,zipfile,subprocess,sys,copy
H=Path(__file__).resolve().parent;P=H.parent;R=H.parents[2];shared=R.parent/'shcde-byzantine-mod';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
I=json.loads((H/'intake.json').read_text());S=json.loads((H/'corrected_scene_receipt.json').read_text());M=json.loads((H/'media_receipt.json').read_text());O=Path(I['output'])
assert sha(S['scene'])==S['scene_sha256']==M['scene_sha256'];assert sha(I['source_scene'])==I['source_sha256'];assert M['native_frames']==20
assert S['reopened_checks']['selected_scale_faces']>100
for r in M['outputs']:assert sha(r['file'])==r['sha256']
V=dict(scene_sha256=S['scene_sha256'],reviewer='Sol, authoring agent; self-review only',opened_images=[r['file'] for r in M['outputs']],self_review_complete=True,observations='Actual complete eight-facing before/after sheets and close front/back reviewed. Rounded overlapping scale rows replace rectangular lamellar chest/back detail on the original silhouette; source team textile, sash, original gold perimeter and equipped gear remain. Entire model visible on all eight whole-model facings.',limitations='Only ruddy/gold/red-team/saber representative native rest pose. PBR scale relief on original fitted surface, not separate scale-edge geometry. No whole-unit action/variant/bank or in-game acceptance inferred.',author_review='pending',installed=False)
(H/'review_receipt.json').write_text(json.dumps(V,indent=2))
dest=Path('C:/Users/danjo/Downloads/Mameluke_R85_Scale_Mail_Review.zip');assert not dest.exists()
files={p:'review/'+p.relative_to(H).as_posix() for p in H.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='package_receipt.json'};files[Path(S['scene'])]='native/'+Path(S['scene']).name
files[Path(S['trim_correction_source'])]='rejected_native/'+Path(S['trim_correction_source']).name
for p in (O/'failed_trim_native_frames').rglob('*.png'):files[p]='rejected_frames/'+p.name
for p in O.glob('*_actual_material_mask.png'):files[p]='diagnostic_masks/'+p.name
for p in (O/'review').rglob('*.png'):files[p]='native_frames/'+p.relative_to(O/'review').as_posix()
for tag in ['mam_r85_build_corrected','mam_r85_state_regression','mam_r85_trim_corrected','mam_r85_render','mam_r85_render_corrected']:
 for ext in ['log','err']:
  p=shared/'art/varangian/_scratch/logs'/f'{tag}.{ext}';assert p.is_file();files[p]='logs/'+p.name
manifest={arc:dict(sha256=sha(p),bytes=p.stat().st_size) for p,arc in files.items()}
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as z:
 for p,arc in files.items():z.write(p,arc)
 z.writestr('MANIFEST.json',json.dumps(dict(files=manifest,scope='Local native review snapshot, not standalone public/game package. Prior source/repo dependencies required. Render-only detailed private bow absent from native/archive. Nordwar CC BY attribution included.'),indent=2))
with zipfile.ZipFile(dest) as z:
 assert z.testzip() is None
 for arc,row in manifest.items():
  h=hashlib.sha256()
  with z.open(arc) as f:
   while b:=f.read(1024*1024):h.update(b)
  assert h.hexdigest()==row['sha256'],arc
(H/'package_receipt.json').write_text(json.dumps(dict(archive=str(dest),sha256=sha(dest),bytes=dest.stat().st_size,entries=len(manifest)+1,crc_and_all_entry_sha256_verified=True,scene_sha256=S['scene_sha256'],installed=False),indent=2))
line='2026-10-10 Sol R85 SCALE-MAIL TORSO separate native candidate READY FOR AUTHOR REVIEW: original Nordwar scale PBR maps on original fitted rider chest/back, existing ruddy finish and actual original gold perimeter shader retained; original lamellar lacing replaced with scale fields. '+str(S['checks']['selected_scale_faces'])+' original faces use a new material slot; all original geometry/UVs/weights/shape keys/shaders/actions protected,5 complete equipped pose/surface phases verified after save/reopen. Exact source-only frame-mismatch audit failure reproduced RED/GREEN and corrected without tolerance change; rejected script/logs retained.20 matched native Cycles before/after review frames (10 original lamellar frames reused unchanged,10 corrected scale frames newly rendered), eight full-model facings plus close front/back, self-reviewed. Verified Downloads snapshot. PBR texture relief, unchanged silhouette; no horse-armor redesign. Author verdict pending; all-finish/loadout scale propagation, full variant/team/horse/loadout gallery and mounted bow audit remain OPEN. No sprites/runtime/install/game/desktop.'
for n in ['TRACKER.md','DESIGN.md','CODEX_HANDOFF_2026-10-07.md']:
 with (P/n).open('a',encoding='utf-8') as f:f.write('\n'+line+'\n')
with (shared/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n'+line+' Native SHA256 '+S['scene_sha256']+'.\n')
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
start=raw.index('"id": "X-MAMELUKE-01"');pos=raw.index('"evidence": ',start)+len('"evidence": ');old,n=json.JSONDecoder().raw_decode(raw[pos:]);assert old==row['evidence'];add=' R84 shown saber gallop approved by exact native/media hashes. '+line
new=raw[:pos]+json.dumps(old+add,ensure_ascii=False)+raw[pos+n:];expected=copy.deepcopy(before);find(expected)['evidence']+=add;assert json.loads(new)==expected;assert p.read_bytes().decode('utf-8')==raw,'Concurrent board edit';p.write_bytes(new.encode('utf-8'))
for args in [['--render'],[]]:subprocess.run([sys.executable,str(shared/'tools/project_work_items.py')]+args,cwd=shared,check=True)
print('R85 native scale candidate and complete local snapshot verified',len(manifest)+1)
