"""CRC/SHA-verified local checkpoint; no private bow source bundled."""
from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;C=json.loads((H/'case.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
out=Path('C:/Users/danjo/Downloads/Mameluke_R74_Relaxed_Mounted_Idles_Review.zip')
files={'review/'+p.name:p for p in H.iterdir() if p.is_file() and p.name!='archive_receipt.json'}
for k,v in C['loadouts'].items():
 assert sha(v['scene'])==v['scene_sha256'];files['native/'+Path(v['scene']).name]=Path(v['scene'])
 for p in (Path(v['scene']).parent/'review').rglob('*.png'):files['native_renders/'+k+'/'+str(p.relative_to(Path(v['scene']).parent/'review')).replace('\\','/')]=p
for p in [H.parent/'TRACKER.md',H.parent/'CODEX_HANDOFF_2026-10-07.md',H.parent/'design_r73/AUTHOR_APPROVAL_2026-10-09.json']:files['handoff/'+p.parent.name+'/'+p.name]=p
manifest={'scope':'Local native review checkpoint, not standalone redistribution. External textures/helpers not bundled; private detailed bow model excluded.','files':{n:sha(p) for n,p in files.items()},'author_review':'pending','installed':False}
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
 for n,p in files.items():z.write(p,n)
 z.writestr('manifest.json',json.dumps(manifest,indent=2))
with zipfile.ZipFile(out) as z:
 assert z.testzip() is None
 for n,h in manifest['files'].items():assert hashlib.sha256(z.read(n)).hexdigest()==h,n
(H/'archive_receipt.json').write_text(json.dumps({'archive':str(out),'archive_sha256':sha(out),'bytes':out.stat().st_size,'files_verified':len(files),'crc_and_embedded_sha256_verified':True,'author_review':'pending','installed':False},indent=2))
print('Verified local native checkpoint',out)
