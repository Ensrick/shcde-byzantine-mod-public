"""Exact new candidate/evidence backup; reuse the protected R106 archive."""
from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;R=H.parents[3]
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rec=read(H/'scene_receipt.json')
assert sha(R/rec['scene'])==rec['scene_sha256'] and sha(R/rec['source'])==rec['source_sha256']
prior=read(H.parent/'forward_height_armor_r106/backup_manifest.json')
assert Path(prior['archive']).exists() and prior['all_entries_read_back']
assert any(e['sha256']==rec['source_sha256'] for e in prior['entries'])
paths={p.relative_to(H).as_posix():p for p in H.rglob('*') if p.is_file() and p.suffix not in ['.index','.pyc'] and p.name!='backup_manifest.json' and '__pycache__' not in p.parts}
dest=Path('C:/CodexArtBackups/cataphract/helmet_steel_r107')/rec['scene_sha256'][:16];dest.mkdir(parents=True,exist_ok=True)
archive=dest/'native_and_review.zip';assert not archive.exists();rows=[]
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_STORED) as z:
    for name,p in sorted(paths.items()):
        digest=sha(p);z.write(p,name);rows.append({'entry':name,'sha256':digest,'bytes':p.stat().st_size})
with zipfile.ZipFile(archive) as z:
    for row in rows:
        digest=hashlib.sha256()
        with z.open(row['entry']) as f:
            while chunk:=f.read(1024*1024):digest.update(chunk)
        assert digest.hexdigest()==row['sha256'],row['entry']
assert all(sha(paths[x['entry']])==x['sha256'] for x in rows)
(H/'backup_manifest.json').write_text(json.dumps({'archive':archive.as_posix(),'archive_sha256':sha(archive),'entries':rows,
 'all_entries_read_back':True,'source_inputs_unchanged_at_capture':True,'candidate_sha256':rec['scene_sha256'],
 'protected_source_backup':{'archive':prior['archive'],'archive_sha256':prior['archive_sha256'],'source_sha256':rec['source_sha256']}},indent=2)+'\n',encoding='utf8')
print('R107 exact native/evidence backup verified:',len(rows),'entries; protected R106 archive reused.')
