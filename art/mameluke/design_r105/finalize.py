"""Verify native in its existing archive; back up the new review without duplication."""
from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r105');O.mkdir(parents=True,exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as stream:
  for chunk in iter(lambda:stream.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()
S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));assert sha(S['scene'])==S['scene_sha256'];M=json.loads((H/'media_receipt.json').read_text(encoding='utf-8'));review=O/'review'
for n,digest in M['files'].items():assert sha(review/n)==digest
source=json.loads((H.parent/'design_r103/backup_receipt.json').read_text(encoding='utf-8'));assert sha(source['archive'])==source['archive_sha256']
with zipfile.ZipFile(source['archive']) as z:
 names=[n for n in z.namelist() if Path(n).name==Path(S['scene']).name];assert len(names)==1;digest=hashlib.sha256()
 with z.open(names[0]) as stream:
  for chunk in iter(lambda:stream.read(1024*1024),b''):digest.update(chunk)
 assert digest.hexdigest()==S['scene_sha256']
checkpoint={'native':S['scene'],'native_sha256':S['scene_sha256'],'existing_native_archive':source['archive'],'existing_native_archive_sha256':source['archive_sha256'],'native_member_SHA_freshly_verified':True,'reason':'The attentive native is the exact existing R103 asset; no duplicate model or source archive needed.'}
(H/'source_checkpoint.json').write_text(json.dumps(checkpoint,indent=2),encoding='utf-8')
(H/'LOCAL_EVIDENCE.json').write_text(json.dumps({'local_ignored_logs':{p.name:sha(p) for p in H.iterdir() if p.suffix in ['.log','.err']},'source_native_sha256':S['scene_sha256']},indent=2),encoding='utf-8')
archive=O/'Mameluke_R105_Attentive_Review_Backup.zip';assert not archive.exists()
files=[(p,'review/'+p.name) for p in review.iterdir() if p.is_file()]+[(p,'recipe/'+p.name) for p in H.iterdir() if p.is_file() and p.suffix not in ['.log','.err'] and p.name!='backup_receipt.json']
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
 for p,n in files:z.write(p,n)
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for p,n in files:assert hashlib.sha256(z.read(n)).hexdigest()==sha(p)
(H/'backup_receipt.json').write_text(json.dumps({'archive':str(archive),'archive_sha256':sha(archive),'bytes':archive.stat().st_size,'crc_verified':True,'all_member_sha_verified':True,'members':len(files),'source_checkpoint':'source_checkpoint.json','scope':'New complete review/recipes backed up; unchanged native freshly verified within existing R103 archive. No duplicate model, no game installation.','author_review':'pending'},indent=2),encoding='utf-8');print('Review backup verified; original native verified within existing checkpoint.')
