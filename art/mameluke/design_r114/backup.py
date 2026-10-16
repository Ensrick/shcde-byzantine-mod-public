"""Verified archive of native banks, exact replay caches, media and recipes."""
from pathlib import Path
import json,hashlib,zipfile,shutil
H=Path(__file__).resolve().parent;O=Path(json.loads((H/'TASK.json').read_text())['output'])
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
current=json.loads((H/'CURRENT_REVIEW.json').read_text());dest=O/'Mameluke_R114_All_Shooting_Directions_Backup.zip';assert not dest.exists();entries={}
for p in O.rglob('*'):
    if p.is_file() and p!=dest and p.suffix!='.zip':entries['outputs/'+p.relative_to(O).as_posix()]=p
for p in H.iterdir():
    if p.is_file():entries['art/mameluke/design_r114/'+p.name]=p
for p in [H.parent/'design_r112/outfit.py',H.parent/'design_r113/CURRENT_REVIEW.json',H.parent/'design_r113/AUTHOR_APPROVAL_2026-10-15.json']:
    entries['art/mameluke/'+p.parent.name+'/'+p.name]=p
for row in current['native_banks']:
    src=Path(row['source']['current_source']['cache']);entries['deps/'+src.name]=src
total=sum(p.stat().st_size for p in entries.values());assert shutil.disk_usage(O).free>total*1.2+2_000_000_000;manifest={name:{'bytes':p.stat().st_size,'sha256':sha(p)} for name,p in entries.items()}
with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1,allowZip64=True) as z:
    for name,p in entries.items():z.write(p,name)
    z.writestr('MANIFEST.json',json.dumps(manifest,indent=2)+'\n')
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None
    for name,row in manifest.items():
        with z.open(name) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==row['sha256'],name
record={'archive':str(dest),'sha256':sha(dest),'bytes':dest.stat().st_size,'members':len(entries)+1,'CRC_and_all_member_SHA_verified':True,'source_bytes':total,'scope':'Four packed native banks,14 original action captures,14 actual donor carry captures, unchanged base movement caches, native media, input snapshots, recipes, failure logs and receipts. For archive replay preserve art/mameluke layout and point TASK.output at extracted outputs; native/action/donor/base caches have hash-checked archive-relative fallbacks. Rendering also requires pinned companion/shared render helpers; replay uses the included R112 apply helper and R113 authority metadata. No game installation.'};(H/'backup_receipt.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record))
