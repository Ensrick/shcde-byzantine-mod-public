"""Verify a local review backup, not a standalone distributable or game export."""
from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());S=json.loads((H/'scene_receipt.json').read_text());M=json.loads((H/'media_receipt.json').read_text());V=json.loads((H/'review_receipt.json').read_text());O=Path(I['output']);R=H.parents[2];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(S['scene'])==S['scene_sha256']==V['scene_sha256'];assert V['self_review_complete'] and not json.loads((H/'saved_contacts.json').read_text())['failed']
dest=Path('C:/Users/danjo/Downloads/Mameluke_R82_Fitted_Walking_Barding_Review.zip');assert not dest.exists()
files={p:'review/'+p.relative_to(H).as_posix() for p in H.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='package_receipt.json'}
files[Path(S['scene'])]='native/'+Path(S['scene']).name
for p in (O/'review').rglob('*.png'):files[p]='native_frames/'+p.relative_to(O/'review').as_posix()
for p in (O/'proof').glob('*.png'):files[p]='proof_frames/'+p.name
for tag in ['mam_r82_diagnose','mam_r82_transfer_fixed','mam_r82_front','mam_r82_trim','mam_r82_check_final','mam_r82_proof','mam_r82_trim_audit','mam_r82_trim_material','mam_r82_proof_final','mam_r82_render']:
 for ext in ['log','err']:
  p=R.parent/'shcde-byzantine-mod/art/varangian/_scratch/logs'/f'{tag}.{ext}';assert p.is_file();files[p]='logs/'+p.name
assert len(set(files.values()))==len(files)
manifest={arc:dict(sha256=sha(p),bytes=p.stat().st_size) for p,arc in files.items()}
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as z:
 for p,arc in files.items():z.write(p,arc)
 z.writestr('MANIFEST.json',json.dumps(dict(files=manifest,scope='Local review backup; prior source scenes and repository dependencies required. Native physics donor not repackaged. Detailed private bow geometry is render-only, absent from saved native and this archive. Author approval/export/install pending.'),indent=2))
with zipfile.ZipFile(dest) as z:
 assert z.testzip() is None
 for arc,row in manifest.items():
  h=hashlib.sha256()
  with z.open(arc) as f:
   while b:=f.read(1024*1024):h.update(b)
  assert h.hexdigest()==row['sha256'],arc
(H/'package_receipt.json').write_text(json.dumps(dict(archive=str(dest),sha256=sha(dest),bytes=dest.stat().st_size,entries=len(manifest)+1,crc_and_all_entry_sha256_verified=True,scene_sha256=S['scene_sha256'],author_review='pending',installed=False),indent=2));print('## local native review backup verified',dest,len(manifest)+1)
