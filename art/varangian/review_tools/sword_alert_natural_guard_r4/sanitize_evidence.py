"""Retain exact local failures; commit concise sanitized maps and stable LF helpers."""
import json,hashlib,re
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_natural_guard_r4';A=O/'failed_inputs';A.mkdir(exist_ok=True)
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def clean(x):
 if isinstance(x,str):return re.sub(r'C:[\\/]+Users[\\/]+danjo','<USER_HOME>',x,flags=re.I)
 if isinstance(x,list):return [clean(v) for v in x]
 if isinstance(x,dict):return {clean(k):clean(v) for k,v in x.items()}
 return x
for p in sorted(H.glob('FAILED_*.json')):
 x=json.loads(p.read_text());raw=A/(p.stem+'_original.json')
 if raw.exists():assert sha(raw)==x.get('raw_archive_sha256',sha(raw));continue
 raw.write_bytes(p.read_bytes());pins={}
 for field in ['files','evidence']:
  for n,item in x.get(field,{}).items():
   digest=item.get('sha256') if isinstance(item,dict) else item
   q=R/n
   if not isinstance(digest,str) or len(digest)!=64:continue
   if q.is_file() and sha(q)==digest:
    target=A/(digest+q.suffix) if q.is_relative_to(H) else q
    if not target.exists():target.write_bytes(q.read_bytes())
    assert sha(target)==digest;pins[n]={'sha256':digest,'archive':target.relative_to(R).as_posix()}
   elif isinstance(item,dict) and 'text' in item:
    target=A/(digest+q.suffix);data=item['text'].encode('utf-8')
    if hashlib.sha256(data).hexdigest()!=digest:data=data.replace(b'\n',b'\r\n')
    if hashlib.sha256(data).hexdigest()==digest:
     if not target.exists():target.write_bytes(data)
     pins[n]={'sha256':digest,'archive':target.relative_to(R).as_posix()}
   elif q.name=='geometry.py' and (H/'geometry_v1.py').exists() and sha(H/'geometry_v1.py')==digest:
    target=A/(digest+'.py');target.write_bytes((H/'geometry_v1.py').read_bytes());pins[n]={'sha256':digest,'archive':target.relative_to(R).as_posix()}
  if field in x:x[field]={n:(dict((k,v) for k,v in item.items() if k!='text') if isinstance(item,dict) else item) for n,item in x[field].items()}
 x=clean(x);x.update(raw_archive=raw.relative_to(R).as_posix(),raw_archive_sha256=sha(raw),archived_file_pins=pins)
 p.write_text(json.dumps(x,indent=2)+'\n')
for p in H.rglob('*'):
 if p.is_file() and p.suffix in ['.py','.json','.md','.txt']:
  data=p.read_bytes().replace(b'\r\n',b'\n')
  if p.suffix=='.txt':data=clean(data.decode('utf-8')).encode('utf-8')
  p.write_bytes(data)
print('EXACT_LOCAL_FAILURES_PRESERVED_SANITIZED_HELPERS_READY')
