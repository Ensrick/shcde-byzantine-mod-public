"""Verified local native review checkpoint; licensed bow model excluded."""
from pathlib import Path
import json,hashlib,zipfile,subprocess
H=Path(__file__).resolve().parent;S=json.loads((H/'scene_receipt.json').read_text());I=json.loads((H/'intake.json').read_text());M=json.loads((H/'media_receipt.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(S['scene'])==S['sha256'] and sha(M['gif'])==M['gif_sha256']
for who in ['donor','recipient']:assert sha(I[who]['path'])==I[who]['sha256']
out=Path('C:/Users/danjo/Downloads/Mameluke_R70_Ordinary_Death_Review.zip');files={}
for p in H.iterdir():
    if p.is_file() and p.name!='archive_receipt.json':files['review/'+p.name]=p
files['native/'+Path(S['scene']).name]=Path(S['scene'])
files['capture/donor_motion.npz']=Path(I['donor_samples']);gear=json.loads((H/'gear_capture.json').read_text());files['capture/donor_gear.npz']=Path(gear['path'])
root=H.parent
for p in [root/'TRACKER.md',root/'CODEX_HANDOFF_2026-10-07.md']:files['handoff/'+p.name]=p
manifest={'scope':'Local checkpoint of ordinary saber/shield native review, not standalone redistribution; external source shaders/textures/helpers remain required; private licensed bow model excluded','scene_sha256':S['sha256'],'author_review':'pending','installed':False,'files':{name:sha(p) for name,p in files.items()}}
with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
    for name,p in files.items():z.write(p,name)
    z.writestr('manifest.json',json.dumps(manifest,indent=2))
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None
    for name,expected in manifest['files'].items():assert hashlib.sha256(z.read(name)).hexdigest()==expected,name
(H/'archive_receipt.json').write_text(json.dumps({'archive':str(out),'archive_sha256':sha(out),'bytes':out.stat().st_size,'files_verified':len(files),'crc_verified':True,'embedded_sha256_verified':True,'native_scene_sha256':S['sha256'],'author_review':'pending','installed':False},indent=2))
print('Verified local review checkpoint:',out)
