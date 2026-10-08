"""Verify R59 visibility-only review and save a self-checked archive."""
from pathlib import Path
import json,hashlib,zipfile
from PIL import Image
H=Path(__file__).resolve().parent;O=Path('D:/CodexArt/shcde-mameluke-design/design_r59')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((H/'review_receipt.json').read_text())
assert len(r['checks'])==736 and len(r['frames'])==640
assert all(q['baseline_lance_visible'] and not q['candidate_lance_visible'] and q['transforms_unchanged'] for q in r['checks'])
assert all(set(q['changed_visibility']).issubset(r['hidden_objects']) for q in r['checks'])
assert all(sha(p)==h for p,h in r['source_hashes'].items())
assert all(sha(p)==h for p,h in r['frames'].items())
previews=[]
for mode in ('stationary','riding'):
    for stem in [f'mameluke_{mode}_eight_aims']+[f'{mode}_{a}' for a in ('forward','front_right','right','rear_right','rear','rear_left','left','front_left')]:
        p=O/(stem+'.gif')
        with Image.open(p) as im:
            total=0
            for i in range(im.n_frames):im.seek(i);total+=im.info.get('duration',0)
            assert total==4000
            previews.append(dict(path=str(p),duration_ms=total,frames=im.n_frames))
(H/'verification.json').write_text(json.dumps(dict(visibility_samples=len(r['checks']),frames_verified=len(r['frames']),protected_source_files=len(r['source_hashes']),hidden_objects=r['hidden_objects'],previews=previews,corrected_visibility_author_review='pending',installed=False),indent=2))
files={}
for d in (H,H.parent/'design_r58',H.parent/'design_r57'):
    for p in d.iterdir():
        if p.is_file() and p.name!='package_receipt.json':files['recipes/'+d.name+'/'+p.name]=p
for pattern in ('*.gif','*.jpg'):
    for p in O.glob(pattern):files['review/'+p.name]=p
files['review/Mameluke_R59_Bow_Lance_Hidden.blend']=O/'Mameluke_R59_Bow_Lance_Hidden.blend'
for name in ('bow_motion_basis.npz','bow_motion_basis.json'):
    files['inputs/'+name]=O.parent/'design_r57'/name
manifest={name:sha(p) for name,p in files.items()}
dest=Path('C:/Users/danjo/Downloads/Mameluke_R59_Bow_Lance_Hidden.zip')
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for name,p in files.items():z.write(p,name)
    z.writestr('manifest.json',json.dumps(manifest,indent=2))
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None
    assert all(hashlib.sha256(z.read(name)).hexdigest()==h for name,h in manifest.items())
assert all(sha(p)==manifest[name] for name,p in files.items()),'Review files changed while packaging'
receipt=dict(path=str(dest),sha256=sha(dest),bytes=dest.stat().st_size,entries=len(manifest),verified=True,installed=False)
(H/'package_receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt,indent=2))
