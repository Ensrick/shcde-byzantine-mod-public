from pathlib import Path
import json,hashlib,zipfile,ast
H=Path(__file__).resolve().parent;R=H.parents[3];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
review=json.loads((H/'self_review.json').read_text(encoding='utf8'));assert review['decoded_sprite_poses_inspected']==256
finish=json.loads((H/'finish_receipt.json').read_text(encoding='utf8'));render=json.loads((H/'render_receipt.json').read_text(encoding='utf8'));raw=(R/render['raw_manifest']).parent;frames=H/'_work/frames/walk'
for f in finish['files']:
 p=R/f['path'];assert sha(p)==f['sha256'];assert sha(p.with_name(p.stem+'_m.png'))==f['mask_sha256']
for spec in json.loads((H/'approved_sources.json').read_text(encoding='utf8'))['actions']:
 assert sha(R/spec['scene'])==spec['sha256'];assert sha(R/spec['receipt'])==spec['receipt_sha256'];assert sha(R/spec['author_approval'])==spec['approval_sha256']
recipes=['render.py','finish.py','facing_regression.py','timing_probe.py','timing_probe_surfaces.py','commit_regression.py','inventory.py','team_nodes.py','setup.py','seal.py','record.py','run.ps1','sprite_config.json','approved_sources.json']
dependencies=[H/n for n in recipes]+[R/'art/hoplite/sprites/render_sprites.py',R/'art/hoplite/sprites/finish_sprites.py',R/'art/tools/gear_kit.py',R/'art/cataphract/candidates/rear_trim_r7/common.py']
(H/'recipe_manifest.json').write_text(json.dumps({'hashes':{p.relative_to(R).as_posix():sha(p) for p in dependencies},'scope':'Exact local exporter and actual imported helpers; native source hashes separate.'},indent=2)+'\n',encoding='utf8')
for p in H.glob('*.py'):ast.parse(p.read_text(encoding='utf8'))
files=list(raw.iterdir())+list(frames.iterdir())+[H/n for n in recipes]+[H/n for n in ['render_receipt.json','finish_receipt.json','self_review.json','facing_regression.json','timing_probe.json','timing_probe_surfaces.json','commit_regression.json','routing_audit.json','rest_source_preflight.json','recipe_manifest.json','README.md','INCIDENT.md','NEXT_ACTIONS.md','walk_all_facings.gif','walk_all_facings.png','team_mask_check.png']]
files=[p for p in files if p.is_file()];content_hash=hashlib.sha256('\n'.join(sorted(p.relative_to(H).as_posix()+' '+sha(p) for p in files)).encode()).hexdigest()
dest=Path('C:/CodexArtBackups/cataphract/sprite_pilot_r96')/content_hash[:16]/'walk_pilot.zip';dest.parent.mkdir(parents=True,exist_ok=True)
assert not dest.exists(),'Preserve an existing archive instead of overwriting'
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in files:z.write(p,p.relative_to(H).as_posix())
with zipfile.ZipFile(dest) as z:
 for p in files:assert hashlib.sha256(z.read(p.relative_to(H).as_posix())).hexdigest()==sha(p)
(H/'backup_receipt.json').write_text(json.dumps({'backup':str(dest),'archive_sha256':sha(dest),'files':len(files),'content_hash':content_hash,'every_entry_verified_equal':True,'scope':'Private offline raw/finished walk pilot and exact recipe, not complete unit/atlas or source-model distribution.'},indent=2)+'\n');print('Verified private pilot archive:',len(files),'entries')
