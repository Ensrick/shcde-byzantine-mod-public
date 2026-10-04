from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((H/'manifest.json').read_text());v=json.loads((H/'verified.json').read_text());candidate=Path(m['candidate']);assert sha(candidate)==m['candidate_sha256']==v['candidate_sha256']
base=json.loads((H.parent/'design_r21/backup_receipt.json').read_text());assert sha(Path(base['path']))==base['sha256']
dest=Path('D:/CodexArt/shcde-mameluke-design/design_r22/Mameluke_Pointed_Boots_R22_2026-10-04.zip');dest.parent.mkdir(parents=True,exist_ok=True);assert not dest.exists()
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 z.write(candidate,candidate.name);z.writestr('source/R21_baseline_reference.json',json.dumps(base,indent=2))
 for p in H.rglob('*'):
  if p.is_file() and '_work' not in p.parts and '__pycache__' not in p.parts and p.name!='backup_receipt.json':z.write(p,str(p.relative_to(H)))
with zipfile.ZipFile(dest) as z:
 assert z.testzip() is None
 assert hashlib.sha256(z.read(candidate.name)).hexdigest()==m['candidate_sha256']
(H/'backup_receipt.json').write_text(json.dumps({'path':str(dest),'sha256':sha(dest),'candidate_sha256':m['candidate_sha256'],'zip_crc_verified':True,'R21_baseline_archive_reference':base,'storage_reason':'C: space insufficient; prior C: scenes/backups unchanged'},indent=2));print(dest)
