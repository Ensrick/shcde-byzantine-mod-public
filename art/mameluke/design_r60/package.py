"""Verify native case-fit review and write a CRC/SHA checked Downloads backup."""
from pathlib import Path
import hashlib,json,zipfile
from PIL import Image
H=Path(__file__).resolve().parent;O=Path('D:/CodexArt/shcde-mameluke-design/design_r60')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
c=json.loads((H/'candidate_receipt.json').read_text());r=json.loads((H/'review_receipt.json').read_text())
assert c['shift_mm']==r['shift_mm'] and 0<r['shift_mm']<=60
assert len(c['checks'])==128 and len(r['checks'])==114 and len(r['frames'])==160
for row in c['checks']+r['checks']:
    assert not {n:k for n,k in row['after']['contacts'].items() if k>row['before']['contacts'].get(n,0)},row
assert all(all(q.values()) for q in r['protection'])
assert all(sha(p)==h for p,h in r['protected_sources'].items())
assert all(sha(p)==h for p,h in r['frames'].items())
previews=[]
for mode in ('stationary','riding'):
    p=O/f'bow_case_{mode}.gif'
    with Image.open(p) as im:
        duration=0
        for j in range(im.n_frames):im.seek(j);duration+=im.info.get('duration',0)
        assert duration==4000
        previews.append(dict(path=str(p),frames=im.n_frames,duration_ms=duration))
verification=dict(shift_mm=r['shift_mm'],finite_pose_samples=242,native_animation_frames=160,protected_source_files=len(r['protected_sources']),before_contact_samples=sum(bool(q['before']['contacts']) for q in c['checks']+r['checks']),after_contact_samples=sum(bool(q['after']['contacts']) for q in c['checks']+r['checks']),previews=previews,author_review='pending',installed=False)
(H/'verification.json').write_text(json.dumps(verification,indent=2))
files={}
for d in (H,H.parent/'design_r59',H.parent/'design_r58',H.parent/'design_r57'):
    for p in d.iterdir():
        if p.is_file() and p.name!='package_receipt.json':files['recipes/'+d.name+'/'+p.name]=p
for pattern in ('*.jpg','*.gif'):
    for p in O.glob(pattern):files['review/'+p.name]=p
for sub in ('before','after'):
    for p in (O/sub).glob('*.png'):files['review/'+sub+'/'+p.name]=p
files['review/Mameluke_R60_Bow_Case_Flank.blend']=O/'Mameluke_R60_Bow_Case_Flank.blend'
for name in ('bow_motion_basis.npz','bow_motion_basis.json'):files['inputs/'+name]=O.parent/'design_r57'/name
for name in ('TRACKER.md','DESIGN_BRIEF.md','CODEX_HANDOFF_2026-10-07.md'):files['notes/'+name]=H.parent/name
manifest={name:sha(p) for name,p in files.items()}
dest=Path('C:/Users/danjo/Downloads/Mameluke_R60_Bow_Case_Closer.zip')
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for name,p in files.items():z.write(p,name)
    z.writestr('manifest.json',json.dumps(manifest,indent=2))
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None
    assert all(hashlib.sha256(z.read(name)).hexdigest()==h for name,h in manifest.items())
assert all(sha(p)==manifest[name] for name,p in files.items()),'Files changed during packaging'
receipt=dict(path=str(dest),sha256=sha(dest),bytes=dest.stat().st_size,entries=len(manifest),verified=True,installed=False)
(H/'package_receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt,indent=2))
