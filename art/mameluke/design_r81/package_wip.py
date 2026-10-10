"""Verified WIP diagnostic snapshot, explicitly NOT a promoted action package."""
from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;R=H.parents[2];I=json.loads((H/'intake.json').read_text());S=json.loads((H/'scene_receipt.json').read_text());M=json.loads((H/'wip_media_receipt.json').read_text());V=json.loads((H/'wip_review_receipt.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();dest=Path('C:/Users/danjo/Downloads/Mameluke_R81_Slow_Walk_Lance_WIP.zip');assert not dest.exists();assert V['equipment_gate']=='FAILED'
files={p:'review/'+p.name for p in H.iterdir() if p.is_file() and p.name not in ['package_receipt.json','wip_package_receipt.json']}
for d in H.glob('failed_*'):
 if d.is_dir():
  for p in d.rglob('*'):
   if p.is_file():files[p]='review/'+d.name+'/'+p.name
files[Path(S['scene'])]='native/'+Path(S['scene']).name
for p in (Path(I['output'])/'wip_review').rglob('*.png'):files[p]='native_frames/'+str(p.relative_to(Path(I['output'])/'wip_review')).replace('\\','/')
for p in I['dependency_hashes']:files[Path(p)]='source_dependencies/'+str(Path(p).relative_to(R.parent)).replace('\\','/')
for p in json.loads((H/'wip_render_receipt.json').read_text())['resolved_helpers']:files[Path(p)]='source_dependencies/'+str(Path(p).relative_to(R.parent)).replace('\\','/')
for tag in ['mam_r81_inventory','mam_r81_probe_source_carry','mam_r81_carry_profile','mam_r81_bake','mam_r81_contacts','mam_r81_rear_source_audit','mam_r81_hind_surface_trial','mam_r81_hind_native_walk_parsed','mam_r81_render_wip']:
 for ext in ['log','err']:
  p=R.parent/'shcde-byzantine-mod/art/varangian/_scratch/logs'/f'{tag}.{ext}';assert p.is_file();files[p]='logs/'+p.name
assert len(set(files.values()))==len(files)
manifest={arc:dict(sha256=sha(p),bytes=p.stat().st_size) for p,arc in files.items()}
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as z:
 for p,arc in files.items():z.write(p,arc)
 z.writestr('MANIFEST.json',json.dumps(dict(files=manifest,state='WIP DIAGNOSTIC ONLY; rear barding/leg contact gate FAILED; not approved/exported/installed.',scope='Local review snapshot, not standalone/public. Existing original source scenes/repository needed to reproduce. Detailed private bow used only in rendered pixels, not saved/distributed.'),indent=2))
with zipfile.ZipFile(dest) as z:
 assert z.testzip() is None
 for arc,row in manifest.items():
  h=hashlib.sha256()
  with z.open(arc) as f:
   while b:=f.read(1024*1024):h.update(b)
  assert h.hexdigest()==row['sha256'],arc
(H/'wip_package_receipt.json').write_text(json.dumps(dict(archive=str(dest),sha256=sha(dest),bytes=dest.stat().st_size,entries=len(manifest)+1,crc_and_all_entry_sha256_verified=True,scene_sha256=S['scene_sha256'],state='WIP only; equipment gate FAILED, source review pending, no export/install'),indent=2));print('## WIP diagnostic ZIP verified',dest,len(manifest)+1,flush=True)
