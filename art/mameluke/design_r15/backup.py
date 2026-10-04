from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;m=json.loads((H/'manifest.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
candidate=Path(m['candidate']);source=Path(m['source']);assert sha(candidate)==m['candidate_sha256'] and sha(source)==m['source_sha256']
dest=Path.home()/'Downloads/Mameluke_Gold_Armor_Bindings_R15_2026-10-04.zip';assert not dest.exists()
baseline_receipt=json.loads((H.parent/'design_r14/backup_receipt.json').read_text())
baseline_archive=Path(baseline_receipt['path']);assert sha(baseline_archive)==baseline_receipt['sha256']
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 z.write(candidate,'Mameluke_Gold_Armor_Bindings_R15.blend')
 z.writestr('source/baseline_reference.json',json.dumps({'source':str(source),'source_sha256':m['source_sha256'],'already_preserved_in_verified_archive':baseline_receipt},indent=2))
 for p in H.iterdir():
  if p.is_file() and p.suffix in ('.py','.md','.json'):z.write(p,'recipe/'+p.name)
 for p in (H/'review').rglob('*'):
  if p.is_file():z.write(p,str(p.relative_to(H)))
with zipfile.ZipFile(dest) as z:assert z.testzip() is None
(H/'backup_receipt.json').write_text(json.dumps({'path':str(dest),'sha256':sha(dest),'candidate_sha256':m['candidate_sha256'],'zip_crc_verified':True,'source_baseline_archive':str(baseline_archive),'source_baseline_archive_sha256':baseline_receipt['sha256'],'source_not_duplicated_due_to_disk_space':True},indent=2));print(dest)
