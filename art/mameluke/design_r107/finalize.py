from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r107')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()
S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));M=json.loads((H/'media_receipt.json').read_text(encoding='utf-8'));assert sha(S['scene'])==S['scene_sha256'];review=O/'review'
for n,digest in M['files'].items():assert sha(review/n)==digest
archive=O/'Mameluke_R107_Native_Review_Backup.zip';assert not archive.exists()
files=[(Path(S['scene']),'native/'+Path(S['scene']).name)]+[(p,'review/'+p.name) for p in review.iterdir() if p.is_file()]+[(p,'recipe/'+p.name) for p in H.iterdir() if p.is_file() and p.suffix not in ['.log','.err'] and p.name!='backup_receipt.json']
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
 for p,n in files:z.write(p,n)
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for p,n in files:
  h=hashlib.sha256()
  with z.open(n) as f:
   for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
  assert h.hexdigest()==sha(p),n
(H/'backup_receipt.json').write_text(json.dumps({'archive':str(archive),'archive_sha256':sha(archive),'bytes':archive.stat().st_size,'native_scene_sha256':S['scene_sha256'],'crc_verified':True,'all_member_SHA_verified':True,'members':len(files),'scope':'Separate new complete native action, compact full review and recipes. Original approved sources/natives/checkpoints retained; raw render frames stay in owned ignored work area. No Downloads duplicate or game change.','author_review':'pending'},indent=2),encoding='utf-8');print('Native, review and recipe backup verified.')
