from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text(encoding='utf-8'));O=Path(I['output']);C=json.loads((H/'case.json').read_text(encoding='utf-8'))
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
assert sha(C['scene'])==C['scene_sha256'];files=[]
for p in sorted(H.iterdir()):
 if p.is_file() and p.name!='archive_receipt.json' and p.suffix not in ['.log','.err']:files.append((p,'recipe/'+p.name))
files.append((Path(C['scene']),'native/'+Path(C['scene']).name))
for p in sorted((O/'review').rglob('*')):
 if p.is_file():files.append((p,'native_review/'+p.relative_to(O/'review').as_posix()))
for p in sorted((O/'logs').rglob('*')):
 if p.is_file():files.append((p,'logs/'+p.name))
for n in ['inventory_failed_name.py','bake_failed_preservation.py','motion_failed_signature.py']:
 p=O/n;files.append((p,'failed_recipes/'+n))
manifest=[{'entry':n,'sha256':sha(p),'bytes':p.stat().st_size} for p,n in files]
dest=Path('C:/Users/danjo/Downloads/Mameluke_R76_Riding_Balance_Review.zip');assert not dest.exists()
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3,allowZip64=True) as z:
 for p,n in files:z.write(p,n)
 z.writestr('MANIFEST.json',json.dumps({'files':manifest,'scope':'Local native checkpoint; source textures/caches/helpers external hash-pinned. Private detailed bow not saved or bundled. No sprites/runtime.'},indent=2))
with zipfile.ZipFile(dest) as z:
 for row in manifest:
  h=hashlib.sha256();length=0
  with z.open(row['entry']) as f:
   for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b);length+=len(b)
  assert h.hexdigest()==row['sha256'] and length==row['bytes']
(H/'archive_receipt.json').write_text(json.dumps({'zip':str(dest),'sha256':sha(dest),'bytes':dest.stat().st_size,'files':len(manifest),'all_zip_crc_and_sha256_verified':True,'scene_sha256':C['scene_sha256'],'external_sources_not_bundled':True,'private_detailed_bow_excluded':True,'author_review':'pending','installed':False},indent=2),encoding='utf-8');print('Verified native riding-balance checkpoint',len(manifest),'files')
