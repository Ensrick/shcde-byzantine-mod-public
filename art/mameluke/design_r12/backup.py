from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;m=json.loads((H/'manifest.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
candidate=Path(m['candidate']);source=Path(m['source']);assert sha(candidate)==m['candidate_sha256'] and sha(source)==m['source_sha256']
dest=Path.home()/'Downloads/Mameluke_Helmet_Clearance_Darker_Skin_R12_2026-10-03.zip';assert not dest.exists()
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_STORED) as z:
 z.write(candidate,'Mameluke_Helmet_Clearance_Darker_Skin_R12.blend');z.write(source,'source/R11_face_beard_baseline.blend')
 for p in H.iterdir():
  if p.is_file() and p.suffix in ('.py','.md','.json'):z.write(p,'recipe/'+p.name)
 for p in (H/'review').rglob('*'):
  if p.is_file():z.write(p,str(p.relative_to(H)))
with zipfile.ZipFile(dest) as z:assert z.testzip() is None
(H/'backup_receipt.json').write_text(json.dumps({'path':str(dest),'sha256':sha(dest),'candidate_sha256':m['candidate_sha256'],'zip_crc_verified':True},indent=2));print(dest)
