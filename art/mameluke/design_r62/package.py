"""Verify diagonal regression, finite native review and archive hashes."""
from pathlib import Path
import json,hashlib,zipfile
from PIL import Image
H=Path(__file__).resolve().parent;O=Path('D:/CodexArt/shcde-mameluke-design/design_r62')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
first=json.loads((H/'first_receipt.json').read_text());r=json.loads((H/'review_receipt.json').read_text());mount=r['mount']
assert first['rejected_by_diagonal_guard'] and first['baseline']['angle_from_shield_up_deg']<35
assert first['unrelated_transforms_unchanged']
assert abs(first['candidate']['angle_from_shield_up_deg']-45)<.001
assert abs(first['candidate']['axis_normal_dot'])<1e-5
assert len(r['checks'])==208 and len(r['frames'])==160
assert all(q['lance_visible_for_lance'] and q['lance_hidden_for_sabre'] and all(a['max_world_vertex_error_m']<=5e-5 for a in q['attachments']) and 35<=q['diagonal']['angle_from_shield_up_deg']<=55 and abs(q['diagonal']['axis_normal_dot'])<1e-5 for q in r['checks'])
assert all(q['rejected'] for q in json.loads((H/'attachment_regression.json').read_text()))
assert all(sha(p)==h for p,h in mount['source_hashes'].items())
assert all(sha(p)==h for p,h in json.loads((H/'recipe_inputs.json').read_text()).items())
assert all(sha(p)==h for p,h in r['frames'].items())
previews=[]
for mode in ('stationary','riding'):
    p=O/f'under_shield_{mode}.gif'
    with Image.open(p) as im:
        duration=0
        for i in range(im.n_frames):im.seek(i);duration+=im.info.get('duration',0)
        assert duration==4000
        previews.append(dict(path=str(p),frames=im.n_frames,duration_ms=duration))
names=sorted({n for q in r['checks'] for n in q['contacts']})
contacts={n:dict(samples=sum(n in q['contacts'] for q in r['checks']),max_triangle_pairs=max(q['contacts'].get(n,0) for q in r['checks'])) for n in names}
angles=[q['diagonal']['angle_from_shield_up_deg'] for q in r['checks']]
verification=dict(diagonal_regression='Actual saved R61 RED; R62 GREEN',samples=208,native_frames=160,angle_range_deg=[min(angles),max(angles)],contact_diagnostics=contacts,previews=previews,protected_sources=len(mount['source_hashes']),minor_clipping_allowed=True,author_review='pending',installed=False)
(H/'verification.json').write_text(json.dumps(verification,indent=2))
files={}
for d in (H,H.parent/'design_r61',H.parent/'design_r60',H.parent/'design_r59',H.parent/'design_r58',H.parent/'design_r57'):
    for p in d.iterdir():
        if p.is_file() and p.name!='package_receipt.json':files['recipes/'+d.name+'/'+p.name]=p
for pattern in ('*.gif','*.jpg','first_*.png'):
    for p in O.glob(pattern):files['review/'+p.name]=p
for p in (O/'proof').glob('*.png'):files['review/proof/'+p.name]=p
files['review/Mameluke_R62_Diagonal_Lance_Under_Shield.blend']=O/'Mameluke_R62_Diagonal_Lance_Under_Shield.blend'
for name in ('bow_motion_basis.npz','bow_motion_basis.json'):files['inputs/'+name]=O.parent/'design_r57'/name
for name in ('TRACKER.md','DESIGN_BRIEF.md','CODEX_HANDOFF_2026-10-07.md'):files['notes/'+name]=H.parent/name
manifest={n:sha(p) for n,p in files.items()}
dest=Path('C:/Users/danjo/Downloads/Mameluke_R62_Diagonal_Lance.zip')
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for n,p in files.items():z.write(p,n)
    z.writestr('manifest.json',json.dumps(manifest,indent=2))
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None
    assert all(hashlib.sha256(z.read(n)).hexdigest()==h for n,h in manifest.items())
assert all(sha(p)==manifest[n] for n,p in files.items())
receipt=dict(path=str(dest),sha256=sha(dest),bytes=dest.stat().st_size,entries=len(manifest),verified=True,installed=False)
(H/'package_receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt,indent=2))
