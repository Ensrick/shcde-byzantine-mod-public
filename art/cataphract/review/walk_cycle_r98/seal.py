"""Verify reviewed diagnostic outputs and preserve the isolated native evidence."""
from pathlib import Path
import json,hashlib,ast,zipfile
from PIL import Image
H=Path(__file__).resolve().parent;R=H.parents[3];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
review=json.loads((H/'self_review.json').read_text());assert review['status']=='DIAGNOSTIC self-reviewed; production seam BLOCKED' and review['walk_sprite_poses_inspected']==256 and review['seam_native_views_inspected']==32
f=json.loads((H/'finish_receipt.json').read_text());render=json.loads((H/'render_receipt.json').read_text());assert f['frames']==256 and render['sprite_frames']==256 and render['source_unchanged']
for row in f['files']:
    p=R/row['path'];assert sha(p)==row['sha256'];assert sha(p.with_name(p.stem+'_m.png'))==row['mask_sha256']
for n,s in f['review_media'].items():assert sha(H/n)==s
gif=Image.open(H/'walk_all_facings.gif');total=0
for i in range(gif.n_frames):gif.seek(i);total+=gif.info['duration']
assert gif.n_frames==32 and total==800
seam=json.loads((H/'seam_receipt.json').read_text());assert seam['native_phases']==129 and all(w['rig_basis_endpoint_max_error']==0 for w in seam['windows'])
assert max(x['endpoint_distance_m'] for x in seam['full128_endpoint'])<4e-6
spec=json.loads((H/'recipe_sources.json').read_text())['source'];assert sha(R/spec['scene'])==spec['sha256']
for p in H.glob('*.py'):ast.parse(p.read_text())
(H/'recipe_manifest.json').write_text(json.dumps({'recipes':{p.name:sha(p) for p in H.iterdir() if p.suffix in ['.py','.ps1']},'source':spec,'gif_frames':32,'gif_total_ms':800,'complete_walk_facings':8,'production_promotion':False},indent=2)+'\n')
progress={'stage':'single_gait_self_reviewed_seam_blocked','job':None,'completed':['129 native phases/all37 visible surfaces and bones audited','256 source-frozen one-gait sprites/masks/shadows checked and visually inspected','32 actual native seam views inspected;800ms review timing verified'],'pending':['Preserve full3.2second native secondary-motion cycle through an explicitly reviewed production route, or obtain approval for a new one-gait secondary solve','R97 rest fitting author verdict/physics/contact gaps','Complete source/loadout/atlas and author game QA'],'limits':'Read-only original source diagnostic; no new approved motion or runtime/deployment. Source physics unchanged.'}
(H/'progress.json').write_text(json.dumps(progress,indent=2)+'\n')
dest=Path('C:/CodexArtBackups/cataphract/walk_cycle_r98')/spec['sha256'][:16]/'single_gait_diagnostic.zip';dest.parent.mkdir(parents=True,exist_ok=True);assert not dest.exists()
files=[p for p in H.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='backup_manifest.json' and p.suffix!='.index'];rows=[{'path':p.relative_to(H).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size} for p in files]
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_STORED) as z:
    for p in files:z.write(p,p.relative_to(H).as_posix())
with zipfile.ZipFile(dest) as z:
    assert len(z.infolist())==len(rows)
    for row in rows:assert hashlib.sha256(z.read(row['path'])).hexdigest()==row['sha256']
(H/'backup_manifest.json').write_text(json.dumps({'zip':str(dest),'sha256':sha(dest),'verified_entries':len(rows),'all_entries_read_back':True,'files':rows,'scope':'Owned R98 diagnostic only; no source .blend copy or new source approval. Later commit evidence separate.'},indent=2)+'\n')
print('R98 diagnostic sealed, GIF800ms and source unchanged; verified backup entries',len(rows))
