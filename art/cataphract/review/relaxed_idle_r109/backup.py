"""Verified exact owned native/evidence archive; no source or shared writes."""
from pathlib import Path
import json, hashlib, zipfile, shutil
H=Path(__file__).resolve().parent;R=H.parents[3]
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
recs={mode:read(H/f'{mode}_scene_receipt.json') for mode in ['head_turn','head_shake']}
for rec in recs.values():
    assert sha(R/rec['scene'])==rec['scene_sha256']
    assert sha(R/rec['source'])==rec['source_sha256']
# Archive the final native work and the evidence needed to review/reproduce it.
# Failed scenes and raw cycles stay preserved in the owned work area with a
# hash inventory; they are not repeatedly duplicated into every final backup.
paths={p.relative_to(H).as_posix():p for p in H.iterdir() if p.is_file()
       and p.suffix not in ['.index','.pyc'] and p.name!='backup_manifest.json'}
required=['head_turn_protected.json','head_shake_protected.json',
          'head_turn_fitted_preserved_cloth_N.npz','head_shake_fitted_preserved_cloth_N.npz',
          'head_turn_plume_A.npz','head_turn_input_A.npz','head_shake_input_A.npz',
          'check_exact_triangles_failed_N.py','check_exact_static_seam_N.py']
required += [Path(r['scene']).name for r in recs.values()]
for name in required:
    p=H/'_work'/name;assert p.is_file(),p;paths[p.relative_to(H).as_posix()]=p
for p in (H/'_work').glob('*.log'):
    paths[p.relative_to(H).as_posix()]=p
for p in (H/'_work').glob('*.err'):
    paths[p.relative_to(H).as_posix()]=p
for folder in ['audit','diagnostics','fit_N_diagnostic']:
    for p in (H/'_work'/folder).rglob('*'):
        if p.is_file():paths[p.relative_to(H).as_posix()]=p
excluded=[]
for p in (H/'_work').rglob('*'):
    if p.is_file() and p.suffix in ['.blend','.npz'] and p.relative_to(H).as_posix() not in paths:
        excluded.append({'path':p.relative_to(H).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size})
(H/'failed_native_preservation.json').write_text(json.dumps({'status':'Preserved local inputs/failures, not final backup payload','files':excluded},indent=2)+'\n',encoding='utf8')
paths['failed_native_preservation.json']=H/'failed_native_preservation.json'
dest=Path('C:/CodexArtBackups/cataphract/relaxed_idle_r109')/recs['head_turn']['scene_sha256'][:16]
dest.mkdir(parents=True,exist_ok=True);archive=dest/'native_and_review.zip'
assert not archive.exists();rows=[]
estimated=sum(p.stat().st_size for p in paths.values());free=shutil.disk_usage(dest).free
assert free>estimated+1024**3,('Insufficient safe backup space',estimated,free)
print('R109 backup estimated bytes:',estimated,'available:',free)
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_STORED) as z:
    for name,p in sorted(paths.items()):
        digest=sha(p);z.write(p,name)
        rows.append({'entry':name,'sha256':digest,'bytes':p.stat().st_size})
with zipfile.ZipFile(archive) as z:
    for row in rows:
        digest=hashlib.sha256()
        with z.open(row['entry']) as f:
            while chunk:=f.read(1024*1024):digest.update(chunk)
        assert digest.hexdigest()==row['sha256'],row['entry']
assert all(sha(paths[r['entry']])==r['sha256'] for r in rows)
sources={mode:{'scene':rec['source'],'sha256':rec['source_sha256']} for mode,rec in recs.items()}
sources['helmet']=read(H.parent/'helmet_steel_r108/author_approval.json')
(H/'backup_manifest.json').write_text(json.dumps({'archive':archive.as_posix(),
    'archive_sha256':sha(archive),'entries':rows,'all_entries_read_back':True,
    'estimated_payload_bytes':estimated,'available_bytes_before':free,
    'source_inputs_unchanged_at_capture':True,'protected_sources':sources,
    'candidate_sha256':{mode:rec['scene_sha256'] for mode,rec in recs.items()}},indent=2)+'\n',encoding='utf8')
print('R109 exact native/review backup verified:',len(rows),'entries')
