"""Finish rowcommit index/worktree synchronization after another Git lock.

The art commit already exists; never create a duplicate or remove shared locks.
Only exact owned rows and entirely owned paths may be synchronized.
"""
import json,subprocess,time
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
spec=json.loads((O/'commit_spec.json').read_bytes())
def git(*args,inp=None):
 p=subprocess.run(['git','-C',str(R),*args],input=inp,capture_output=True)
 if p.returncode:raise RuntimeError(p.stderr.decode(errors='replace'))
 return p.stdout
def edited(data,row):
 nl=b'\r\n' if b'\r\n' in data else b'\n'
 for old,new in row.get('replace',[]):
  old,new=[s.encode().replace(b'\r\n',b'\n').replace(b'\n',nl) for s in (old,new)]
  if data.count(new)==1:continue
  assert data.count(old)==1,(row['path'],'cannot safely synchronize owned replacement')
  data=data.replace(old,new)
 text=row['text'].encode().replace(b'\n',nl)
 if text and text.split(nl)[0] not in data:
  assert row.get('after') is None
  if not data.endswith(nl):data+=nl
  data+=text+nl
 return data
updates=[];wt=[]
for path in spec['whole']:
 committed=git('show','HEAD:'+path);actual=(R/path).read_bytes()
 attr=git('check-attr','text','--',path).decode().rsplit(': ',1)[-1].strip()
 if attr!='unset' and b'\0' not in actual[:8000]:actual=actual.replace(b'\r\n',b'\n')
 assert actual==committed,(path,'owned working data changed')
 blob=git('rev-parse','HEAD:'+path).decode().strip();updates.append('100644 '+blob+'\t'+path+'\n')
for row in spec['rows']:
 path=row['path'];head=git('show','HEAD:'+path);assert edited(head,row)==head,'HEAD does not already contain art commit'
 index=edited(git('show',':'+path),row);blob=git('hash-object','-w','--stdin','--path='+path,inp=index).decode().strip();updates.append('100644 '+blob+'\t'+path+'\n')
 full=R/path;data=full.read_bytes();wt.append((full,data,edited(data,row)))
for attempt in range(4):
 try:git('update-index','--index-info',inp=''.join(updates).encode());break
 except RuntimeError as e:
  if 'index.lock' not in str(e) or attempt==3:raise
  time.sleep(2)
for full,previous,data in wt:
 assert full.read_bytes()==previous,('Another edit arrived before owned-row synchronization',str(full))
 if data!=previous:full.write_bytes(data)
print('Synchronized exact owned paths/rows to existing art commit; other staged/working data retained.')
