from pathlib import Path
import json,hashlib,zipfile,shutil
H=Path(__file__).resolve().parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r112')
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
archive=O/'Mameluke_R112_Forward_Bow_Review_Backup.zip';assert not archive.exists();files={}
for base,label in [(O,'artifacts'),(H,'recipes_receipts_logs')]:
    for p in base.rglob('*'):
        if p.is_file() and p!=archive and '__pycache__' not in p.parts:files[label+'/'+p.relative_to(base).as_posix()]=p
for name in ['CURRENT_CHECKLIST.md','CODEX_HANDOFF_2026-10-07.md','TRACKER.md']:
    files['tracking/'+name]=H.parent/name
files['tracking/R111_AUTHOR_APPROVAL_2026-10-15.json']=H.parent/'design_r111/AUTHOR_APPROVAL_2026-10-15.json'
total=sum(p.stat().st_size for p in files.values());assert shutil.disk_usage(O).free>total*1.2+1024**3
manifest={n:{'sha256':sha(p),'bytes':p.stat().st_size} for n,p in files.items()}
with zipfile.ZipFile(archive,'w',allowZip64=True) as z:
    for n,p in files.items():z.write(p,n,compress_type=zipfile.ZIP_DEFLATED if p.suffix in ['.py','.ps1','.md','.json','.log','.err','.html'] else zipfile.ZIP_STORED,compresslevel=1)
    z.writestr('MANIFEST.json',json.dumps(manifest,indent=2))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for n,v in manifest.items():
        with z.open(n) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==v['sha256'],n
receipt={'archive':str(archive),'sha256':sha(archive),'bytes':archive.stat().st_size,'members':len(manifest)+1,'crc_verified':True,'every_member_sha256_verified':True,'scope':'Current review, native setups/caches, original and corrected sampling evidence, failed logs/input snapshots, recipes and tracking. Art review backup; game export and author acceptance remain separate.'}
(H/'backup_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
