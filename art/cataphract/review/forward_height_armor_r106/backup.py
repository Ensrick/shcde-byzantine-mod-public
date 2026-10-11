"""Exact private backup of native candidate, references and full review evidence."""
from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
rec=json.loads((H/'scene_receipt.json').read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files=[p for p in H.rglob('*') if p.is_file() and p.suffix not in ['.index','.pyc'] and p.name not in ['backup_manifest.json'] and '__pycache__' not in p.parts]
extras=[R/rec['source'],R/'art/shared_humanoid/assets/UAL1_Standard.glb',R/'art/shared_humanoid/assets/LICENSE_AnimationLibrary.txt']
lam=json.loads((H.parent/'border_lance_r66/author_approval.json').read_text(encoding='utf8'));extras.append(Path(lam['candidate_scene']))
paths={p.relative_to(H).as_posix():p for p in files};paths.update({'references/'+p.name:p for p in extras})
dest=Path('C:/CodexArtBackups/cataphract/forward_height_armor_r106')/rec['scene_sha256'][:16];dest.mkdir(parents=True,exist_ok=True);zpath=dest/'native_and_review.zip';assert not zpath.exists()
rows=[]
with zipfile.ZipFile(zpath,'w',compression=zipfile.ZIP_STORED) as z:
    for name,p in sorted(paths.items()):
        h=sha(p);z.write(p,name);rows.append({'entry':name,'sha256':h,'bytes':p.stat().st_size})
with zipfile.ZipFile(zpath) as z:
    for row in rows:
        with z.open(row['entry']) as f:
            h=hashlib.sha256()
            while chunk:=f.read(1024*1024):h.update(chunk)
        assert h.hexdigest()==row['sha256'],row['entry']
assert all(sha(paths[x['entry']])==x['sha256'] for x in rows)
(H/'backup_manifest.json').write_text(json.dumps({'archive':zpath.as_posix(),'archive_sha256':sha(zpath),'entries':rows,'all_entries_read_back':True,'source_inputs_unchanged_at_capture':True,'candidate_sha256':rec['scene_sha256']},indent=2)+'\n',encoding='utf8')
print('Exact native/evidence backup verified:',len(rows),'entries.')
