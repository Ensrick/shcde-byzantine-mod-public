"""Archive the validated unit update and verify every archived file byte-for-byte."""
from pathlib import Path
import json,hashlib,zipfile
HERE=Path(__file__).resolve().parent;root=HERE/'out/package'
sha=lambda data:hashlib.sha256(data).hexdigest()
receipt=json.loads((root/'receipt.json').read_text(encoding='utf-8'))
checks=json.loads((root/'checks.json').read_text(encoding='utf-8'))
assert receipt['runtime_checks']=='ALL CHECKS PASSED'
assert checks['frames']==receipt['total_frames']==29540 and checks['appearances']==14 and not checks['partial']
files={p.relative_to(root).as_posix():sha(p.read_bytes()) for p in sorted(root.rglob('*')) if p.is_file()}
archive=HERE/'out/Hoplite-game-ready-2026-10-01.zip'
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for name in files:z.write(root/name,name)
with zipfile.ZipFile(archive) as z:
    assert set(z.namelist())==set(files)
    for name,digest in files.items():assert sha(z.read(name))==digest==sha((root/name).read_bytes()),name
digest=sha(archive.read_bytes())
archive.with_suffix('.zip.sha256').write_text(digest+'  '+archive.name+'\n',encoding='utf-8')
record={'schema':'hoplite_archive_checks/1','archive':archive.name,'sha256':digest,'bytes':archive.stat().st_size,'files':len(files),'every_archived_file_byte_identical':True,'package_receipt_sha256':files['receipt.json']}
(HERE/'archive_checks.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
print(json.dumps(record,indent=2))
