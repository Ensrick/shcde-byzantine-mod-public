from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();m=json.loads((H/'manifest.json').read_text());v=json.loads((H/'verified.json').read_text());candidate=Path(m['candidate']);source=Path(m['source']);assert sha(candidate)==m['candidate_sha256']==v['candidate_sha256'];assert sha(source)==m['source_sha256'];base=json.loads((H.parent/'design_r24/backup_receipt.json').read_text());assert sha(Path(base['path']))==base['sha256']
dest=candidate.parent/'Mameluke_Fitted_Team_Wrap_Smaller_Helmet_R26_2026-10-04.zip';assert not dest.exists()
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 z.write(candidate,candidate.name);z.write(source,'source/'+source.name);z.writestr('source/R24_baseline_reference.json',json.dumps(base,indent=2))
 for root,prefix in [(H,''),(H.parent/'design_r25','source/design_r25/')]:
  for p in root.rglob('*'):
   if p.is_file() and '__pycache__' not in p.parts and p.name!='backup_receipt.json':z.write(p,prefix+str(p.relative_to(root)))
with zipfile.ZipFile(dest) as z:
 assert z.testzip() is None;assert hashlib.sha256(z.read(candidate.name)).hexdigest()==m['candidate_sha256'];assert hashlib.sha256(z.read('source/'+source.name)).hexdigest()==m['source_sha256']
(H/'backup_receipt.json').write_text(json.dumps({'path':str(dest),'sha256':sha(dest),'candidate_sha256':m['candidate_sha256'],'zip_crc_verified':True,'R25_source_scene_recipes_included':True,'R24_baseline_reference':base},indent=2));print(dest)
