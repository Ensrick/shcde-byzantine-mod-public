from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();m=json.loads((H/'manifest.json').read_text());v=json.loads((H/'verified.json').read_text());candidate=Path(m['candidate']);assert sha(candidate)==m['candidate_sha256']==v['candidate_sha256'];base=json.loads((H.parent/'design_r27/backup_receipt.json').read_text());assert sha(Path(base['path']))==base['sha256'];archive=Path(m['source_archive_receipt']['archive']);assert sha(archive)==m['source_archive_receipt']['sha256'];prepared=Path(m['shield_import_probe']['prepared'])
dest=candidate.parent/'Mameluke_Seljuk_Eagle_Shield_R28_2026-10-04.zip';assert not dest.exists()
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 z.write(candidate,candidate.name);z.write(archive,'source/'+archive.name);z.write(prepared,'source/prepared_shield.blend');z.writestr('source/R27_baseline_reference.json',json.dumps(base,indent=2))
 for p in H.rglob('*'):
  if p.is_file() and '__pycache__' not in p.parts and p.name!='backup_receipt.json':z.write(p,str(p.relative_to(H)))
 for p in Path(m['review_directory']).glob('*'):
  if p.is_file():z.write(p,'review/'+p.name)
with zipfile.ZipFile(dest) as z:assert z.testzip() is None;assert hashlib.sha256(z.read(candidate.name)).hexdigest()==m['candidate_sha256'];assert hashlib.sha256(z.read('source/'+archive.name)).hexdigest()==m['source_archive_receipt']['sha256']
(H/'backup_receipt.json').write_text(json.dumps({'path':str(dest),'sha256':sha(dest),'candidate_sha256':m['candidate_sha256'],'zip_crc_and_embedded_sha_verified':True,'R27_baseline_reference':base},indent=2));print(dest)
