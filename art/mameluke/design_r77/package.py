from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text(encoding='utf-8'));S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();assert (H/'visual_review.json').exists();assert sha(S['scene'])==S['scene_sha256']
case=json.loads((H/'case.json').read_text(encoding='utf-8'));assert case['status']=='READY FOR AUTHOR NATIVE REVIEW' and case['candidate_scene_sha256']==S['scene_sha256']
for p,h in case['dependency_hashes'].items():assert sha(p)==h,p
out=Path('C:/Users/danjo/Downloads/Mameluke_R77_Alert_Lance_Idle_Review_Final.zip');assert not out.exists()
# A package cannot include its own final hash receipt. Earlier attempts are
# already retained under clearly named failed-audit entries, not the root recipe.
files={p:'recipe/'+p.name for p in H.iterdir() if p.is_file() and p.name!='package_receipt.json'}
files[Path(S['scene'])]='native/'+Path(S['scene']).name
for p in (Path(I['output'])/'diagnostic').glob('*.png'):files[p]='diagnostic/'+p.name
for p in (Path(I['output'])/'review').rglob('*.png'):files[p]='native_png/'+str(p.relative_to(Path(I['output'])/'review')).replace('\\','/')
R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
for tag in ['mam_r77_inventory','mam_r77_probe','mam_r77_bake','mam_r77_visibility','mam_r77_shield','mam_r77_render']:
 for ext in ['log','err']:
  p=R/'art/varangian/_scratch/logs'/f'{tag}.{ext}'
  assert p.exists();files[p]='logs/'+p.name
for p in Path(I['output']).glob('*failed*'):
 if p.is_file():files[p]='retained_failed_audit/'+p.name
manifest={name:{'sha256':sha(p),'bytes':p.stat().st_size} for p,name in files.items()}
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p,name in files.items():z.write(p,name)
 z.writestr('MANIFEST.json',json.dumps({'entries':manifest,'limitations':'Local native checkpoint with external source assets/textures/helpers; not a standalone/public pack. Private detailed bow was rendered in memory only and is not redistributed.'},indent=2))
with zipfile.ZipFile(out) as z:
 assert z.testzip() is None
 for name,row in manifest.items():
  h=hashlib.sha256()
  with z.open(name) as f:
   while chunk:=f.read(1024*1024):h.update(chunk)
  assert h.hexdigest()==row['sha256'],name
(H/'package_receipt.json').write_text(json.dumps({'archive':str(out),'archive_sha256':sha(out),'bytes':out.stat().st_size,'entry_count':len(manifest),'crc_and_streamed_embedded_sha_verified':True,'scene_sha256':S['scene_sha256'],'native_review':'pending','installed':False},indent=2),encoding='utf-8');print('Verified native review backup:',out)
