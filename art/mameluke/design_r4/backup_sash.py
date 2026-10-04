"""Local editable backup, including frozen source needed to reproduce the fit."""
from pathlib import Path
import hashlib,json,zipfile
HERE=Path(__file__).resolve().parent
manifest=json.loads((HERE/'sash_manifest.json').read_text())
checks=json.loads((HERE/'sash_saved_checks.json').read_text())
assert checks['candidate_sha256']==manifest['candidate_sha256']
candidate=Path(manifest['candidate']);source=HERE/'_source/baseline.blend'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(candidate)==manifest['candidate_sha256'] and sha(source)==manifest['source_sha256']
dest=Path.home()/'Downloads/Mameluke_Sash_R4_2026-10-03.zip'
if dest.exists():
    prior=json.loads((HERE/'sash_backup_receipt.json').read_text())
    assert str(dest)==prior['path'] and sha(dest)==prior['sha256'], 'Never overwrite an unrelated archive'
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_STORED) as z:
    z.write(candidate,'Mameluke_Fitted_Sash_R4.blend')
    z.write(source,'source/R3_baseline.blend')
    for p in HERE.iterdir():
        if p.is_file() and p.suffix in ('.py','.json','.md'):z.write(p,'recipe/'+p.name)
    for p in (HERE/'review').iterdir():
        if p.is_file():z.write(p,'review/'+p.name)
with zipfile.ZipFile(dest) as z:assert z.testzip() is None
(HERE/'sash_backup_receipt.json').write_text(json.dumps({'path':str(dest),'sha256':sha(dest),'bytes':dest.stat().st_size,
    'candidate_sha256':manifest['candidate_sha256'],'source_sha256':manifest['source_sha256'],'zip_crc_verified':True},indent=2))
print(str(dest))
