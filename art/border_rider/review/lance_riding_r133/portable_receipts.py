"""Normalize generated review paths after all checks, before publishing receipts."""
import json,hashlib
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
def convert(v):
 if isinstance(v,str):
  prefixes=[str(R)+'\\',R.as_posix()+'/']
  for prefix in prefixes:
   if v.startswith(prefix):return v[len(prefix):].replace('\\','/')
  return v
 if isinstance(v,list):return [convert(x) for x in v]
 if isinstance(v,dict):return {convert(k):convert(x) for k,x in v.items()}
 return v
for p in O.glob('*.json'):
 value=json.loads(p.read_text());converted=convert(value)
 if converted!=value:p.write_text(json.dumps(converted,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
raw=O/'riding_shot_receipt.json';loop=O/'riding_loop_receipt.json'
if raw.exists() and loop.exists():
 r=json.loads(loop.read_text());h=hashlib.sha256(raw.read_bytes()).hexdigest()
 if r['source_physics_receipt_sha256']!=h:
  r['source_physics_receipt_sha256']=h
  loop.write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
