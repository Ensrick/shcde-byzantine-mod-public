"""Private, read-back-verified native/review/failure checkpoint; no Downloads scratch."""
from pathlib import Path
import json,hashlib,zipfile,sys,shutil
H=Path(__file__).resolve().parent;R=H.parents[4];sys.path.insert(0,str(H.parent))
from cpu_guard import bound_current_process
bound_current_process();read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rec=read(H/'candidate_receipt.json');assert read(H/'self_review.json')['status']=='SELF-REVIEWED; author verdict pending'
dest=Path('C:/CodexArtBackups/cataphract/production_r115')/rec['scene_sha256'][:16];dest.mkdir(parents=True,exist_ok=True);out=dest/'shoulder_follow_native_review_and_failures.zip';assert not out.exists()
paths=[p for p in H.rglob('*') if p.is_file() and not any(x in p.parts for x in ['__pycache__','record']) and p.name!='backup_receipt.json']
paths+=list((H.parent/'_work').glob('shoulder_*.log'))+list((H.parent/'_work').glob('shoulder_*.err'))
total=sum(p.stat().st_size for p in paths);assert shutil.disk_usage(dest).free>total*2
manifest=[{'path':p.relative_to(R).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted(set(paths))]
with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_STORED,allowZip64=True) as z:
 for row in manifest:z.write(R/row['path'],row['path'])
 z.writestr('BACKUP_MANIFEST.json',json.dumps(manifest,indent=2)+'\n')
with zipfile.ZipFile(out) as z:
 for row in manifest:assert hashlib.sha256(z.read(row['path'])).hexdigest()==row['sha256']
result={'path':str(out),'zip_sha256':sha(out),'payload_bytes':total,'files':len(manifest),'all_entries_read_back':True,'candidate_scene_sha256':rec['scene_sha256'],'source_preservation':'Exact D source/media already in prior R115 verified forward-cuff backup; this checkpoint adds F, rejected E, retained failed recipes/logs, raw/decoded review and current checks. No game installation.'}
(H/'backup_receipt.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps(result))
