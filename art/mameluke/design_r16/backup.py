from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;m=json.loads((H/'manifest.json').read_text());probe=json.loads((H/'probe.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files=[(Path(m['candidate']),'Mameluke_Corrected_Hand_Round_Shield_R16.blend',m['candidate_sha256']),(Path(m['cataphract_reference']),'source/Cataphract_Accepted_Static_Carry_R35.blend',m['cataphract_reference_sha256']),(Path(probe['shield']['prepared']),'source/Original_S2_Packed_Shield.blend',probe['shield']['prepared_sha256'])]
for p,n,s in files:assert sha(p)==s
old=json.loads((H.parent/'design_r15/backup_receipt.json').read_text());assert sha(Path(old['path']))==old['sha256']
dest=Path.home()/'Downloads/Mameluke_Corrected_Hand_Round_Shield_R16_2026-10-04.zip';assert not dest.exists()
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p,n,s in files:z.write(p,n)
 z.writestr('source/R15_baseline_reference.json',json.dumps(old,indent=2))
 for p in H.iterdir():
  if p.is_file() and p.suffix in ('.py','.md','.json'):z.write(p,'recipe/'+p.name)
 for p in (H/'review').rglob('*'):
  if p.is_file():z.write(p,str(p.relative_to(H)))
with zipfile.ZipFile(dest) as z:assert z.testzip() is None
(H/'backup_receipt.json').write_text(json.dumps({'path':str(dest),'sha256':sha(dest),'candidate_sha256':m['candidate_sha256'],'zip_crc_verified':True,'R15_baseline_archive_reference':old},indent=2));print(dest)
