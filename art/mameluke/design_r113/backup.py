"""Streaming native/media/source backup; refuses an existing archive."""
from pathlib import Path
import json,hashlib,zipfile,shutil,time
H=Path(__file__).resolve().parent;O=Path(json.loads((H/'TASK.json').read_text())['output'])
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert (H/'CURRENT_REVIEW.json').exists() and (H/'SELF_REVIEW.json').exists()
dest=O/'Mameluke_R113_Border_Rider_Carry_Backup.zip';assert not dest.exists();entries={}
for p in O.rglob('*'):
    if p.is_file() and p!=dest and p.suffix!='.zip':entries['outputs/'+p.relative_to(O).as_posix()]=p
for p in H.iterdir():
    if p.is_file():entries['recipes/current/'+p.name]=p
for p in [H.parent/'design_r112/outfit.py',H.parent/'design_r112/CURRENT_REVIEW.json',H.parent/'design_r112/AUTHOR_APPROVAL_2026-10-15.json']:
    entries['recipes/previous/'+p.parent.name+'/'+p.name]=p
for row in json.loads((H/'CURRENT_REVIEW.json').read_text())['native_setups']:
    a=row['current_source'];b=row['selected_border_rider']
    for p in [Path(a['cache']),Path(b['cache'])]:entries['outputs/fitted/deps/'+p.name]=p
total=sum(p.stat().st_size for p in entries.values());assert shutil.disk_usage(O).free>total*1.2+2_000_000_000
manifest={name:{'bytes':p.stat().st_size,'sha256':sha(p)} for name,p in entries.items()}
with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1,allowZip64=True) as z:
    for name,p in entries.items():z.write(p,name)
    z.writestr('MANIFEST.json',json.dumps(manifest,indent=2)+'\n')
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None
    for name,row in manifest.items():
        with z.open(name) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==row['sha256'],name
record={'archive':str(dest),'sha256':sha(dest),'bytes':dest.stat().st_size,'members':len(entries)+1,'CRC_and_all_member_SHA_verified':True,'source_bytes':total,'scope':'Selected packed native setups, source caches, native media, raw failed copy evidence, all per-job source snapshots, recipes and receipts. Restore into repository layout with the preserved R112 helper; native_replay.py uses deps cache fallback. No game installation.'};(H/'backup_receipt.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record))
