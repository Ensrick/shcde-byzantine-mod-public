"""Keep exact local logs privately and publish sanitized bounded diagnostics."""
import json,hashlib,shutil
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
private=O/'_work/exact_logs';public=O/'diagnostics';private.mkdir(exist_ok=True);public.mkdir(exist_ok=True)
records=[]
paths=list((R/'art/varangian/_scratch/logs').glob('br_r144*'))
paths += [p for d in ('rejected_fit_v2','rejected_fit_b') for p in (O/d).iterdir() if p.suffix in ('.log','.err')]
for p in paths:
 if p.suffix not in ('.log','.err'):continue
 prefix=p.parent.name+'_';name=prefix+p.name;exact=private/name
 before=sha(p);shutil.copyfile(p,exact);after=sha(p);assert before==after==sha(exact),'Diagnostic log changed during collection'
 text=exact.read_text(encoding='utf-8',errors='replace').replace(str(R),'<repo>').replace(R.as_posix(),'<repo>').replace('C:\\Users\\danjo','<user>').replace('C:/Users/danjo','<user>')
 dest=public/name;dest.write_text(text,encoding='utf-8',newline='\n')
 if p.parent.name in ('rejected_fit_v2','rejected_fit_b'):p.write_text(text,encoding='utf-8',newline='\n')
 records.append({'original':p.relative_to(R).as_posix(),'exact_private_copy':exact.relative_to(O).as_posix(),'exact_original_sha256':before,'public_sanitized_copy':dest.relative_to(O).as_posix(),'public_sha256':sha(dest),'stable_during_collection':True})
failure=O/'rejected_fit_v2/failure.json';data=json.loads(failure.read_bytes())
for row in data['files']:
 p=O/row['preserved']
 if p.suffix in ('.log','.err'):
  row['exact_original_sha256']=row['sha256'];row['sha256']=sha(p);row['public_log_sanitized']=True
failure.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8',newline='\n')
(O/'diagnostics_manifest.json').write_text(json.dumps({'schema':'r144-local-log-preservation/1','records':records,'installed_state':'No R144 install; R138 incident snapshot remains authoritative','game_or_desktop_used':False},indent=2)+'\n',encoding='utf-8',newline='\n')
print('Preserved',len(records),'exact local logs; sanitized published diagnostics')
