"""Private packed-native/review checkpoint; stream CRC and member SHA checks."""
from pathlib import Path
import json,hashlib,zipfile,shutil
H=Path(__file__).resolve().parent;S=json.loads((H/'scene_receipt.json').read_text());M=json.loads((H/'media_receipt.json').read_text());native=Path(S['scene']);review=Path(M['review']).parent;dest=native.parent/'Mameluke_R103_Native_Review_Backup.zip';assert not dest.exists()
def sha(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as stream:
  for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
 return h.hexdigest()
assert sha(native)==S['scene_sha256'];files={native:native.name}
for p in review.iterdir():
 if p.is_file():assert sha(p)==M['files'][p.name];files[p]='review/'+p.name
for name in ['README.md','CURRENT_REVIEW.json','fit_join.py','build_final.py','render_final.py','compose.py','cuff_fit.py','fixed_contact.py','run.ps1','scene_receipt.json','mesh_delta_final.json','render_receipt.json','SELF_REVIEW.json','media_receipt.json','intake.json','coat_intake.json','source_motion_cache.json']:
 p=H/name;assert p.is_file();files[p]='records/'+name
size=sum(p.stat().st_size for p in files);free=shutil.disk_usage(native.parent).free;assert free>size*2
expected={archive:sha(p) for p,archive in files.items()}
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as archive:
 for p,name in files.items():archive.write(p,name)
verified={}
with zipfile.ZipFile(dest) as archive:
 assert archive.testzip() is None
 for name in archive.namelist():
  h=hashlib.sha256()
  with archive.open(name) as stream:
   for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
  verified[name]=h.hexdigest()
assert verified==expected
(H/'backup_receipt.json').write_text(json.dumps({'archive':str(dest),'archive_sha256':sha(dest),'native_sha256':S['scene_sha256'],'uncompressed_input_bytes':size,'free_bytes_before':free,'archive_bytes':dest.stat().st_size,'crc_all_members_pass':True,'member_sha256':verified,'portable_packed_native_and_review':True,'source_reproduction':'Versioned private/shared recipe helpers and preserved R102 native are required to rebuild; this backup opens the current packed native directly.','author_review':'pending','installed':False},indent=2),encoding='utf-8');print('Private native/review backup CRC and member SHAs verified:',dest.stat().st_size)
