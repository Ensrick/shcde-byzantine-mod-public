"""Append only the owned Mameluke evidence token; preserve concurrent rows/bytes."""
from pathlib import Path
import json,copy
R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
p=R/'PROJECT_WORK_ITEMS.json';raw=p.read_bytes();text=raw.decode('utf-8-sig');data=json.loads(text);before=copy.deepcopy(data);found=[]
def visit(x):
 if isinstance(x,dict):
  if x.get('id')=='X-MAMELUKE-01':found.append(x)
  for v in x.values():visit(v)
 elif isinstance(x,list):
  for v in x:visit(v)
visit(data);assert len(found)==1;row=found[0];assert row['status']=='open';old=row['evidence']
addition=(' 2026-10-13 AUTHOR REJECTS R100 trim-only wrist candidate: "The hand is still leaving a gaping hole in the sleeve and it\'s not on". R101 investigation in ../shcde-mameluke-design/art/mameluke/design_r101/INCIDENT.md; cuff-to-actual-wrist fit open. R100 zero-crossing checks did not establish a fitted opening. Immutable R99 and R100 sources retained; no export, registry promotion or game install.')
assert addition not in old;token=json.dumps(old,ensure_ascii=False)
if text.count(token)!=1:token=json.dumps(old,ensure_ascii=True)
assert text.count(token)==1
row['evidence']=old+addition;new=text.replace(token,json.dumps(row['evidence'],ensure_ascii=False),1);assert json.loads(new)==data
row['evidence']=old;assert data==before
prefix=b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b''
assert p.read_bytes()==raw;p.write_bytes(prefix+new.encode('utf-8'))
print('R100 author rejection recorded; owned issue stays open.')
