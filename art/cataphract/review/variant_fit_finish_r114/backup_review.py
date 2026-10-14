"""Private fitting-native and complete review/failure evidence, verified readback."""
from pathlib import Path
import json,hashlib,shutil,zipfile
H=Path(__file__).resolve().parent;R=H.parents[3]
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert read(H/'self_review.json')['status']=='SELF-REVIEWED; AUTHOR VERDICT PENDING'
fit=read(H/'fit_receipt.json');assert sha(R/fit['scene'])==fit['scene_sha256']
out=Path('C:/CodexArtBackups/cataphract/variant_fit_finish_r114/3f2e72fba4062c57');out.mkdir(parents=True,exist_ok=True)
dest=out/'native_and_review.zip';assert not dest.exists(),'Preserve previous backup'
files=[p for p in H.rglob('*')if p.is_file()and p.name!='backup_manifest.json'and not any(x in['bin','obj','__pycache__','board_snapshot']for x in p.relative_to(H).parts)]
size=sum(p.stat().st_size for p in files);free=shutil.disk_usage(out).free;assert free>size*2+100_000_000
rows=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}for p in files]
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=4)as z:
 for p,row in zip(files,rows):z.write(p,row['path'])
with zipfile.ZipFile(dest)as z:
 assert len(z.namelist())==len(rows)
 for row in rows:
  b=z.read(row['path']);assert len(b)==row['bytes']and hashlib.sha256(b).hexdigest()==row['sha256']
(H/'backup_manifest.json').write_text(json.dumps({'date':'2026-10-14','zip':dest.as_posix(),'zip_bytes':dest.stat().st_size,'zip_sha256':sha(dest),'payload_bytes':size,'free_before_bytes':free,'all_entries_read_back':True,'native_candidate_sha256':fit['scene_sha256'],'entries':rows,'scope':'Owned R114 fitted native, model/material scripts, all source-matched review and raw masks/frames, checks and retained failed attempts. Original R111 and23 libraries untouched; existing backups retained.'},indent=2)+'\n',encoding='utf8')
print(f'R114 private native/raw backup verified: {len(rows)} entries, {size:,} payload bytes; {dest}')
