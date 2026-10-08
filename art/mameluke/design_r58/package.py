"""Verify scoped correction evidence and preserve the review for the author."""
from pathlib import Path
import json,hashlib,zipfile
from PIL import Image
H=Path(__file__).resolve().parent
O=Path('D:/CodexArt/shcde-mameluke-design/design_r58')
OLD=Path('D:/CodexArt/shcde-mameluke-design/design_r57')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
receipt=json.loads((H/'review_receipt.json').read_text())
assert len(receipt['checks'])==736 and len(receipt['frames'])==640
assert all(not r['donor']['failures'] and not any(r['lance_contacts'].values()) and not r['shield_lance_pairs'] for r in receipt['checks'])
assert all(sha(Path(p))==h for p,h in receipt['frames'].items())
preview_checks=[]
for mode in ('stationary','riding'):
    names=[f'mameluke_{mode}_eight_aims']+[f'{mode}_{aim}' for aim in ('forward','front_right','right','rear_right','rear','rear_left','left','front_left')]
    for name in names:
        path=O/(name+'.gif')
        with Image.open(path) as im:
            duration=0
            for i in range(im.n_frames):
                im.seek(i);duration+=im.info.get('duration',0)
            assert duration==4000,(path,duration)
            preview_checks.append(dict(path=str(path),frames=im.n_frames,duration_ms=duration))
(H/'preview_checks.json').write_text(json.dumps(preview_checks,indent=2))
baseline=json.loads((H.parent/'design_r56/source_preservation.json').read_text())
protected=[]
for r in baseline['checks']:
    actual=sha(Path(r['path']));protected.append(dict(path=r['path'],expected=r['expected'],actual=actual,unchanged=actual==r['expected']))
assert all(r['unchanged'] for r in protected)
donor=json.loads((H.parent/'design_r57/bank_receipt.json').read_text())['source_hashes']
dependency_checks=[]
for path,expected in donor.items():
    actual=sha(Path(path));dependency_checks.append(dict(path=path,expected=expected,actual=actual,unchanged=actual==expected))
assert all(r['unchanged'] for r in dependency_checks),'Protected action dependency changed'
sources=[H/'review.py',H.parent/'design_r57/scene.py',OLD/'bow_motion_basis.npz',OLD/'bow_motion_basis.json']
(H/'source_preservation.json').write_text(json.dumps(dict(protected_baseline=protected,protected_action_dependencies=dependency_checks,current_recipe_hashes={str(p):sha(p) for p in sources}),indent=2))
items={}
for directory in (H,H.parent/'design_r57'):
    for p in directory.glob('*'):
        if p.is_file() and p.name!='package_receipt.json':items['recipes/'+directory.name+'/'+p.name]=p
for pattern in ('*.gif','*.jpg'):
    for p in O.glob(pattern):items['review/'+p.name]=p
items['review/Mameluke_R58_Live_Review_Setup.blend']=O/'Mameluke_R58_Live_Review_Setup.blend'
for p in sources[-2:]:items['inputs/'+p.name]=p
manifest={n:sha(p) for n,p in items.items()}
dest=Path('C:/Users/danjo/Downloads/Mameluke_R58_Bow_Review.zip')
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for n,p in items.items():z.write(p,n)
    z.writestr('manifest.json',json.dumps(manifest,indent=2))
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None
    assert all(hashlib.sha256(z.read(n)).hexdigest()==h for n,h in manifest.items())
result=dict(path=str(dest),sha256=sha(dest),bytes=dest.stat().st_size,entries=len(manifest),verified=True,author_review='pending',installed=False)
(H/'package_receipt.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
