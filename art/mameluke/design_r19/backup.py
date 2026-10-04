from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((H/'manifest.json').read_text());v=json.loads((H/'verified.json').read_text());candidate=Path(m['candidate']);assert sha(candidate)==m['candidate_sha256']==v['candidate_sha256']
baseline=json.loads((H.parent/'design_r18/backup_receipt.json').read_text());assert sha(Path(baseline['path']))==baseline['sha256']
dest=Path.home()/'Downloads/Mameluke_Natural_Left_Elbow_R19_2026-10-04.zip';assert not dest.exists()
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 z.write(candidate,candidate.name);z.writestr('source/R18_baseline_reference.json',json.dumps(baseline,indent=2))
 helper=Path(m['controls_helper']);assert sha(helper)==m['controls_helper_sha256'];z.write(helper,'source/controls.py')
 for p in H.rglob('*'):
  if p.is_file() and '_work' not in p.parts and '__pycache__' not in p.parts and p.name!='backup_receipt.json':z.write(p,str(p.relative_to(H)))
with zipfile.ZipFile(dest) as z:
 assert z.testzip() is None
 assert hashlib.sha256(z.read(candidate.name)).hexdigest()==m['candidate_sha256']
(H/'backup_receipt.json').write_text(json.dumps({'path':str(dest),'sha256':sha(dest),'candidate_sha256':m['candidate_sha256'],'zip_crc_verified':True,'R18_baseline_archive_reference':baseline},indent=2));print(dest)
