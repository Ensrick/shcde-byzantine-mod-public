"""Record inspected native review and verify a local snapshot."""
from pathlib import Path
import json,hashlib,zipfile,copy,subprocess,sys
H=Path(__file__).resolve().parent;P=H.parent;R=H.parents[2];shared=R.parent/'shcde-byzantine-mod'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
S=json.loads((H/'scene_receipt.json').read_text());M=json.loads((H/'media_receipt.json').read_text());C=json.loads((H/'saved_contacts.json').read_text());O=Path(json.loads((H/'intake.json').read_text())['output'])
assert sha(S['scene'])==S['scene_sha256']==M['scene_sha256']==C['scene_sha256'];assert not C['failed']
assert len(M['inspection_sheets'])==6 and len(M['native_png_sha256'])==96
assert not json.loads((H/'render_bow_checks.json').read_text())['failed_samples']
V=dict(scene_sha256=S['scene_sha256'],reviewer='Sol, authoring agent; self-review only',self_review_complete=True,opened_images=M['inspection_sheets']+[str(H/f'mameluke_slow_walk_saber_r83_frame{f:02d}.png') for f in [0,8,16,24,63]],observations='Complete game/right/front sheets reviewed: horse and walking garments follow the protected original cycle; drawn saber remains in the original approved palm mount, inclined upward in its carrying pose, without visible jumping. Entire horse and sword visible. No palette or body texture edits. Decoded GIF phases reviewed; no interactive playback claimed.',limitations='Only representative ruddy armor/gold trim/red team/saber appearance, three review cameras. Finite sampled crossings do not prove continuous clearance/containment. Not eight-facing export, other appearances, bank/layer or in-game acceptance.',author_review='pending',installed=False)
(H/'review_receipt.json').write_text(json.dumps(V,indent=2))
dest=Path('C:/Users/danjo/Downloads/Mameluke_R83_Saber_Slow_Walk_Review.zip');assert not dest.exists()
files={p:'review/'+p.relative_to(H).as_posix() for p in H.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='package_receipt.json'}
files[Path(S['scene'])]='native/'+Path(S['scene']).name
for p in (O/'review').rglob('*.png'):files[p]='native_frames/'+p.relative_to(O/'review').as_posix()
for tag in ['mam_r83_build','mam_r83_recover_saved','mam_r83_check','mam_r83_render']:
 for ext in ['log','err']:
  p=shared/'art/varangian/_scratch/logs'/f'{tag}.{ext}';assert p.is_file();files[p]='logs/'+p.name
manifest={arc:dict(sha256=sha(p),bytes=p.stat().st_size) for p,arc in files.items()}
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as z:
 for p,arc in files.items():z.write(p,arc)
 z.writestr('MANIFEST.json',json.dumps(dict(files=manifest,scope='Local native review snapshot, not a standalone public package/game export. Prior source/repo dependencies required. Render-only detailed private bow absent from native/archive.'),indent=2))
with zipfile.ZipFile(dest) as z:
 assert z.testzip() is None
 for arc,row in manifest.items():
  h=hashlib.sha256()
  with z.open(arc) as f:
   while b:=f.read(1024*1024):h.update(b)
  assert h.hexdigest()==row['sha256'],arc
(H/'package_receipt.json').write_text(json.dumps(dict(archive=str(dest),sha256=sha(dest),bytes=dest.stat().st_size,entries=len(manifest)+1,crc_and_all_entry_sha256_verified=True,scene_sha256=S['scene_sha256'],installed=False),indent=2))
line='2026-10-10 Sol R83 SABER SLOW WALK ready for author native review: approved R74 intact seated saber posture/grip and original40 fingers on unchanged R82 horse/fitted walking garments.65 saved/reopened pose, equipped saber and actual shield/garment/leg samples pass; original meshes/shaders/source actions preserved. Complete32-phase40fps walk rendered96 actual Cycles frames across game/right/front, full64-frame two-cycle GIF self-reviewed. Verified Downloads snapshot. Only shown representative palette/loadout reviewed; no export/runtime/install/game. Next author verdict, then saber gallop. Full variant/team/horse/loadout eight-facing gallery and mounted bow independent aim/gait/layer audit remain OPEN.'
for n in ['TRACKER.md','DESIGN.md','CODEX_HANDOFF_2026-10-07.md']:
 with (P/n).open('a',encoding='utf-8') as f:f.write('\n'+line+'\n')
with (P/'TRACKER.md').open('a',encoding='utf-8') as f:
 f.write('\n## Remaining movement and pre-integration review checklist (R83)\n\n| Step | Current state |\n|---|---|\n| Lance slow walk | Shown representative native action author approved, R82 |\n| Saber slow walk | Complete native candidate ready; author verdict pending, R83 |\n| Lance full-speed gait | Shown native action author approved, R76 |\n| Saber full-speed gait | Open; next native action after R83 verdict |\n| All appearance / trim / horse / loadout / team combinations, eight facings | Open; requested local review gallery |\n| Mounted bow, independent aim / horse phase / layer ownership | Open; Mameluke-specific audit against recent Border Rider defects |\n| Freeze, sprite export, runtime integration and author in-game QA | Not started; depends on requested native reviews |\n')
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
start=raw.index('"id": "X-MAMELUKE-01"');pos=raw.index('"evidence": ',start)+len('"evidence": ');old,n=json.JSONDecoder().raw_decode(raw[pos:]);assert old==row['evidence']
add=' R82 shown native lance walk/armor author approved by exact scene/media hashes in design_r82/AUTHOR_APPROVAL_2026-10-10.json. '+line
new=raw[:pos]+json.dumps(old+add,ensure_ascii=False)+raw[pos+n:];expected=copy.deepcopy(before);find(expected)['evidence']+=add;assert json.loads(new)==expected;assert p.read_bytes().decode('utf-8')==raw,'Concurrent board edit';p.write_bytes(new.encode('utf-8'))
for args in [['--render'],[]]:subprocess.run([sys.executable,str(shared/'tools/project_work_items.py')]+args,cwd=shared,check=True)
print('R83 local native review snapshot verified; pending author verdict',len(manifest)+1)
