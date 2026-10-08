"""Verify actual conditional-carry review, preserve earlier review archives."""
from pathlib import Path
import json,hashlib,zipfile
from PIL import Image
H=Path(__file__).resolve().parent;O=Path('D:/CodexArt/shcde-mameluke-design/design_r61')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((H/'review_receipt.json').read_text());mount=r['mount']
assert all(sha(p)==h for p,h in json.loads((H/'recipe_inputs.json').read_text()).items())
assert len(r['checks'])==208 and len(r['frames'])==160
assert all(q['lance_visible_for_lance'] and q['lance_hidden_for_sabre'] and max(q['mount_error'],q['shield_mount_error'])<2e-6 for q in r['checks'])
assert all(sha(p)==h for p,h in mount['source_hashes'].items())
assert all(sha(p)==h for p,h in r['frames'].items())
previews=[]
for mode in ('stationary','riding'):
    p=O/f'under_shield_{mode}.gif'
    with Image.open(p) as im:
        total=0
        for i in range(im.n_frames):im.seek(i);total+=im.info.get('duration',0)
        assert total==4000
        previews.append(dict(path=str(p),frames=im.n_frames,duration_ms=total))
names=sorted({n for q in r['checks'] for n in q['contacts']})
contacts={n:dict(samples=sum(n in q['contacts'] for q in r['checks']),max_triangle_pairs=max(q['contacts'].get(n,0) for q in r['checks'])) for n in names}
horse=json.loads((H/'saved_pose_horse_audit.json').read_text())
verification=dict(loadout_mount_samples=208,native_frames=160,previews=previews,contact_diagnostics=contacts,saved_initial_pose_horse_audit=horse,contact_free=False,minor_contacts_author_tolerated=True,protected_sources=len(mount['source_hashes']),author_review='pending',installed=False)
(H/'verification.json').write_text(json.dumps(verification,indent=2))
files={}
for d in (H,H.parent/'design_r60',H.parent/'design_r59',H.parent/'design_r58',H.parent/'design_r57'):
    for p in d.iterdir():
        if p.is_file() and p.name!='package_receipt.json':files['recipes/'+d.name+'/'+p.name]=p
for pattern in ('*.gif','*.jpg'):
    for p in O.glob(pattern):files['review/'+p.name]=p
for p in (O/'proof').glob('*.png'):files['review/proof/'+p.name]=p
files['review/Mameluke_R61_Lance_Under_Shield.blend']=O/'Mameluke_R61_Lance_Under_Shield.blend'
for name in ('bow_motion_basis.npz','bow_motion_basis.json'):files['inputs/'+name]=O.parent/'design_r57'/name
for name in ('TRACKER.md','DESIGN_BRIEF.md','CODEX_HANDOFF_2026-10-07.md'):files['notes/'+name]=H.parent/name
manifest={n:sha(p) for n,p in files.items()}
dest=Path('C:/Users/danjo/Downloads/Mameluke_R61_Lance_Under_Shield.zip')
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for n,p in files.items():z.write(p,n)
    z.writestr('manifest.json',json.dumps(manifest,indent=2))
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None
    assert all(hashlib.sha256(z.read(n)).hexdigest()==h for n,h in manifest.items())
assert all(sha(p)==manifest[n] for n,p in files.items()),'Review inputs changed during packaging'
receipt=dict(path=str(dest),sha256=sha(dest),bytes=dest.stat().st_size,entries=len(manifest),verified=True,installed=False)
(H/'package_receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt,indent=2))
