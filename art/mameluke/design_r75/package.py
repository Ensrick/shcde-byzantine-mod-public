"""Verified local native checkpoint; no licensed detailed bow/source pack."""
from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());O=Path(I['output']);C=json.loads((H/'case.json').read_text())
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
assert sha(C['scene'])==C['scene_sha256'] and sha(C['gif'])==C['gif_sha256']
files=[]
for p in sorted(H.iterdir()):
 if p.is_file() and p.name!='archive_receipt.json' and p.suffix not in ['.log','.err']:files.append((p,'recipe/'+p.name))
files.append((Path(C['scene']),'native/'+Path(C['scene']).name))
for p in sorted((O/'review').rglob('*')):
 if p.is_file():files.append((p,'native_review/'+p.relative_to(O/'review').as_posix()))
for folder in ['logs','failure_gait_clock','failure_material_orphan','failure_material_import','failure_material_diagnostic']:
 for p in sorted((O/folder).rglob('*')):
  if p.is_file():files.append((p,folder+'/'+p.relative_to(O/folder).as_posix()))
files.append((H.parent/'design_r74/AUTHOR_APPROVAL_2026-10-09.json','approval/R74_AUTHOR_APPROVAL_2026-10-09.json'))
manifest=[{'entry':n,'sha256':sha(p),'bytes':p.stat().st_size} for p,n in files]
dest=Path('C:/Users/danjo/Downloads/Mameluke_R75_Forward_Lance_Gallop_Review_v2.zip');assert not dest.exists()
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3,allowZip64=True) as z:
 for p,n in files:z.write(p,n)
 z.writestr('MANIFEST.json',json.dumps({'files':manifest,'external_sources':'Textures/helpers/source caches are not bundled; exact paths/hashes in recipe_dependencies.json. Native scene is a local checkpoint. Private detailed bow remains render-only and excluded.'},indent=2))
with zipfile.ZipFile(dest) as z:
 for row in manifest:
  h=hashlib.sha256();length=0
  with z.open(row['entry']) as f:
   for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b);length+=len(b)
  assert h.hexdigest()==row['sha256'] and length==row['bytes'],row['entry']
(H/'archive_receipt.json').write_text(json.dumps({'zip':str(dest),'sha256':sha(dest),'bytes':dest.stat().st_size,'files':len(manifest),'all_zip_crc_and_sha256_verified':True,'private_bow_model_excluded':True,'native_scene_sha256':C['scene_sha256'],'external_sources_not_bundled':True,'author_review':'pending','installed':False},indent=2),encoding='utf-8');print('Verified native gallop checkpoint:',dest.stat().st_size,'bytes',len(manifest),'files')
