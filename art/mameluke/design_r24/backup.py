from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();m=json.loads((H/'manifest.json').read_text());v=json.loads((H/'verified.json').read_text());candidate=Path(m['candidate']);assert sha(candidate)==m['candidate_sha256']==v['candidate_sha256'];base=json.loads((H.parent/'design_r23/backup_receipt.json').read_text());assert sha(Path(base['path']))==base['sha256'];donor=Path(m['donor']);assert sha(donor)==m['donor_sha256'];archive=Path(m['donor_archive']);assert sha(archive)==m['donor_archive_sha256']
dest=candidate.parent/'Mameluke_Helmet_Rim_Turban_R24_2026-10-04.zip';assert not dest.exists()
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 z.write(candidate,candidate.name);z.write(donor,'source/'+donor.name);z.write(archive,'source/turban.zip');z.writestr('source/R23_baseline_reference.json',json.dumps(base,indent=2))
 for p in H.rglob('*'):
  if p.is_file() and '__pycache__' not in p.parts and p.name!='backup_receipt.json':z.write(p,str(p.relative_to(H)))
with zipfile.ZipFile(dest) as z:
 assert z.testzip() is None;assert hashlib.sha256(z.read(candidate.name)).hexdigest()==m['candidate_sha256']
(H/'backup_receipt.json').write_text(json.dumps({'path':str(dest),'sha256':sha(dest),'candidate_sha256':m['candidate_sha256'],'zip_crc_verified':True,'source_fbx_and_archive_included':True,'R23_baseline_reference':base},indent=2));print(dest)
