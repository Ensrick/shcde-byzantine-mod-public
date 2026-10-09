"""Verified local checkpoint; external licensed render assets excluded."""
from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent
S=json.loads((H/'scene_receipt.json').read_text());M=json.loads((H/'media_receipt.json').read_text());C=json.loads((H/'saved_checks.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(S['scene'])==S['sha256'] and sha(M['gif'])==M['gif_sha256'] and not C['failed_samples']
out=Path('C:/Users/danjo/Downloads/Mameluke_R71_Arrow_Death_Review.zip');assert not out.exists()
files={'review/'+p.name:p for p in H.iterdir() if p.is_file() and p.name!='archive_receipt.json'}
files['native/'+Path(S['scene']).name]=Path(S['scene'])
for p in [H.parent/'TRACKER.md',H.parent/'CODEX_HANDOFF_2026-10-07.md',H.parent/'design_r70/AUTHOR_APPROVAL_2026-10-09.json']:
 files['handoff/'+p.name]=p
manifest={'scope':'Local native arrow-death checkpoint; not standalone redistribution. Original source shader/texture/helper dependencies remain required; private licensed render-only bow model excluded.',
 'scene_sha256':S['sha256'],'author_review':'pending','installed':False,'files':{n:sha(p) for n,p in files.items()}}
with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
 for n,p in files.items():z.write(p,n)
 z.writestr('manifest.json',json.dumps(manifest,indent=2))
with zipfile.ZipFile(out) as z:
 assert z.testzip() is None
 for n,h in manifest['files'].items():assert hashlib.sha256(z.read(n)).hexdigest()==h,n
(H/'archive_receipt.json').write_text(json.dumps({'archive':str(out),'archive_sha256':sha(out),'bytes':out.stat().st_size,'files_verified':len(files),'crc_verified':True,'embedded_sha256_verified':True,'native_scene_sha256':S['sha256'],'author_review':'pending','installed':False},indent=2))
print('Verified Downloads native arrow review:',out)
