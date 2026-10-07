"""Back up recipes, caches and proof media; large duplicate diagnostic scenes are reproducible."""
from pathlib import Path
import hashlib,json,zipfile
H=Path(__file__).resolve().parent;root=H.parent.parent.parent
O=Path('D:/CodexArt/shcde-mameluke-design/design_r55');B=O.parent/'backups';B.mkdir(parents=True,exist_ok=True)
target=B/'Mameluke_R55_reset_diagnostics_2026-10-07.zip'
assert not target.exists(),target
inputs=[(p,'recipe/'+p.name) for p in H.iterdir() if p.is_file()]
inputs += [(root/'art/mameluke'/n,'context/'+n) for n in ('TRACKER.md','DESIGN_BRIEF.md','CODEX_HANDOFF_2026-10-07.md')]
inputs += [(p,'outputs/'+p.relative_to(O).as_posix()) for p in O.rglob('*') if p.is_file() and p.suffix.lower() in ('.npz','.json','.png','.gif','.jpg')]
manifest={name:{'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p,name in inputs}
with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as z:
 for p,name in inputs:z.write(p,name)
 z.writestr('manifest.json',json.dumps(manifest,indent=2))
with zipfile.ZipFile(target) as z:
 assert z.testzip() is None
 for name,v in manifest.items():assert hashlib.sha256(z.read(name)).hexdigest()==v['sha256'],name
receipt={'path':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'verified_files':len(manifest),'crc_and_every_file_sha256_verified':True,'duplicate_large_blends_excluded':True,'source_r42_preserved_sha256':'3b1bed2fff23489a4a84f8f170de594da59de4ed63fa76466a1e2cf4160a5dcc'}
(H/'backup_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
print(json.dumps(receipt,indent=2))
