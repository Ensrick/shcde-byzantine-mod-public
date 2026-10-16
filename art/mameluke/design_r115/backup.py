from pathlib import Path
import json,hashlib,zipfile,shutil
H=Path(__file__).parent;O=Path(json.loads((H/'TASK.json').read_text())['output'])
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
dest=O/'Mameluke_R115_Belt_Under_Shield_Delta_Backup.zip';assert not dest.exists();entries={};prior=[]
for rev in ['design_r113','design_r114']:
 r=json.loads((H.parent/rev/'backup_receipt.json').read_text());assert sha(r['archive'])==r['sha256'];prior.append({'receipt':str(H.parent/rev/'backup_receipt.json'),'archive':r['archive'],'sha256':r['sha256']});entries['dependencies/'+rev+'_backup_receipt.json']=H.parent/rev/'backup_receipt.json'
for p in O.rglob('*'):
 if p.is_file() and p!=dest and p.suffix!='.zip':entries['outputs/'+p.relative_to(O).as_posix()]=p
for p in H.iterdir():
 if p.is_file():entries['art/mameluke/design_r115/'+p.name]=p
approval=H.parent/'design_r114/AUTHOR_APPROVAL_BELT_CORRECTION_2026-10-15.json';entries['art/mameluke/design_r114/'+approval.name]=approval
total=sum(p.stat().st_size for p in entries.values());assert shutil.disk_usage(O).free>total*1.2+2_000_000_000;manifest={name:{'bytes':p.stat().st_size,'sha256':sha(p)} for name,p in entries.items()}
with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1,allowZip64=True) as z:
 for name,p in entries.items():z.write(p,name)
 z.writestr('MANIFEST.json',json.dumps(manifest,indent=2)+'\n');z.writestr('PRIOR_DEPENDENCIES.json',json.dumps(prior,indent=2)+'\n')
with zipfile.ZipFile(dest) as z:
 assert z.testzip() is None
 for name,row in manifest.items():
  with z.open(name) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==row['sha256'],name
record={'archive':str(dest),'sha256':sha(dest),'bytes':dest.stat().st_size,'members':len(entries)+2,'CRC_and_all_member_SHA_verified':True,'source_bytes':total,'prior_dependencies':prior,'scope':'Verified delta: new/partial native banks, exact support caches, native previews, input snapshots, scripts, incident evidence and receipts. Unchanged body/horse/motion dependencies require prior R113/R114 verified archives and repository layout. Not standalone all-history backup.'};(H/'backup_receipt.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record))
