"""Verify and package native media, recipes and scoped review evidence."""
from pathlib import Path
import hashlib,json,zipfile
H=Path(__file__).resolve().parent
O=Path('D:/CodexArt/shcde-mameluke-design/design_r57')
dest=Path('C:/Users/danjo/Downloads/Mameluke_R57_Bow_Review.zip')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
receipt=json.loads((H/'bank_receipt.json').read_text())
assert len(receipt['checks'])==736
assert len(receipt['frames'])==640
assert not receipt['kinematic_failures']
assert all(sha(Path(p))==h for p,h in receipt['frames'].items())
assert all(sha(Path(p))==h for p,h in receipt['source_hashes'].items())
for mode in ('stationary','riding'):
    assert (O/f'mameluke_{mode}_eight_aims.gif').exists()
items={}
for p in H.glob('*'):
    if p.is_file() and p.name!='package_receipt.json':items['recipes/'+p.name]=p
for pattern in ('*.gif','*.jpg','bow_motion_basis.*'):
    for p in O.glob(pattern):items['review/'+p.name]=p
# This .blend is a live setup pose, not a baked playback library. Recreate
# action playback with the documented scene.py / bank.py callback and cache.
p=O/'Mameluke_R57_Live_Review_Setup.blend'
items['review/'+p.name]=p
manifest={n:sha(p) for n,p in items.items()}
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for n,p in items.items():z.write(p,n)
    z.writestr('manifest.json',json.dumps(manifest,indent=2))
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None
    assert all(hashlib.sha256(z.read(n)).hexdigest()==h for n,h in manifest.items())
result=dict(path=str(dest),sha256=sha(dest),bytes=dest.stat().st_size,entries=len(manifest),crc_and_entry_sha256_verified=True,author_review='pending',installed=False)
(H/'package_receipt.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
