"""Archive this correction with its evidence; verify bytes and zip integrity."""
from pathlib import Path
import hashlib,json,zipfile
H=Path(__file__).resolve().parent;D=Path('D:/CodexArt/shcde-mameluke-design/design_r52');dest=D.parent/'backups'/'Mameluke_R52_tail_trim_2026-10-07.zip';dest.parent.mkdir(exist_ok=True)
items=[(p,'recipe/'+p.name) for p in H.iterdir() if p.is_file() and p.name!='backup_receipt.json']
items += [(p,'outputs/'+str(p.relative_to(D)).replace('\\','/')) for p in D.rglob('*') if p.is_file()]
manifest=[]
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for p,name in items:
  z.write(p,name);manifest.append({'entry':name,'size':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
 z.writestr('manifest.json',json.dumps(manifest,indent=2))
with zipfile.ZipFile(dest) as z:
 assert z.testzip() is None
 for row in manifest:assert hashlib.sha256(z.read(row['entry'])).hexdigest()==row['sha256'],row['entry']
receipt={'path':str(dest),'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'files':len(manifest),'verified':'CRC and every archived file SHA-256 match','coverage':'R52 recipes, source hashes, measurements, cached coordinates, review media; unchanged external source scenes are referenced by case.json, not duplicated'}
(H/'backup_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
