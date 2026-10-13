"""Reconcile this already committed approval only, under an owned native index lock."""
import datetime,hashlib,json,os,shutil,subprocess,tempfile,time
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent
def git(*args,env=None,data=None):
 q=subprocess.run(['git','-C',str(R),*args],input=data,capture_output=True,env=env)
 if q.returncode:raise RuntimeError(q.stderr.decode(errors='replace'))
 return q.stdout
def edit(data,rows):
 nl=b'\r\n' if b'\r\n' in data else b'\n'
 for row in rows:
  for old,new in row.get('replace',[]):
   old=old.encode().replace(b'\r\n',b'\n').replace(b'\n',nl);new=new.encode().replace(b'\r\n',b'\n').replace(b'\n',nl)
   if data.count(old)==1 and data.count(new)==0:data=data.replace(old,new,1)
   else:assert data.count(old)==0 and data.count(new)==1,row['path']
  text=row['text'].encode().replace(b'\n',nl)
  if text:
   if data.count(text)==0:
    assert row.get('after') is None
    data+=(b'' if data.endswith(nl) else nl)+text+nl
   else:assert data.count(text)==1
 return data
def entries(env=None):
 return {x.split(b'\t',1)[1]:x.split(b'\t',1)[0] for x in git('ls-files','--stage','-z',env=env).split(b'\0') if x}

spec=json.loads((H/'spec.json').read_text());grouped={}
for row in spec['rows']:grouped.setdefault(row['path'],[]).append(row)
owned=set(spec['whole'])|set(grouped);head=git('rev-parse','HEAD').strip()
for path,rows in grouped.items():
 current=git('show','HEAD:'+path);assert edit(current,rows)==current,('HEAD approval missing',path)
gitdir=Path(git('rev-parse','--absolute-git-dir').decode().strip()).resolve();assert gitdir==R/'.git'
index=gitdir/'index';lock=gitdir/'index.lock';temporary=Path(tempfile.mkdtemp(prefix='varangian-owned-index-reconcile-'));private=temporary/'index';env=dict(os.environ,GIT_INDEX_FILE=str(private));owned_inode=None
for attempt in range(20):
 try:
  fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_RDWR);owned_inode=os.fstat(fd).st_ino;os.close(fd);break
 except FileExistsError:time.sleep(.25)
else:raise RuntimeError('Another session retains index lock; no lock removed or work changed')
try:
 shutil.copyfile(index,private);before=entries(env);working={};updated={}
 for path in spec['whole']:
  source=git('show','HEAD:'+path);assert (R/path).read_bytes().replace(b'\r\n',b'\n')==source
  blob=git('rev-parse','HEAD:'+path).decode().strip();git('update-index','--add','--cacheinfo',f'100644,{blob},{path}',env=env)
 for path,rows in grouped.items():
  staged=git('show',':'+path,env=env);new=edit(staged,rows);blob=git('hash-object','-w','--stdin','--path='+path,data=new).decode().strip();git('update-index','--cacheinfo',f'100644,{blob},{path}',env=env)
  working[path]=(R/path).read_bytes();updated[path]=edit(working[path],rows)
 after=entries(env);foreign=lambda x:{p:v for p,v in x.items() if p.decode() not in owned};assert foreign(before)==foreign(after),'Foreign index entries changed'
 assert git('rev-parse','HEAD').strip()==head,'HEAD moved; index transaction not published'
 for path,original in working.items():assert (R/path).read_bytes()==original,('Working rows changed concurrently',path)
 with lock.open('wb') as stream:stream.write(private.read_bytes());stream.flush();os.fsync(stream.fileno())
 os.replace(lock,index)
 for path,data in updated.items():
  assert (R/path).read_bytes()==working[path],('Working rows changed concurrently',path)
  (R/path).write_bytes(data)
 for path,rows in grouped.items():
  staged=git('show',':'+path);assert edit(staged,rows)==staged;data=(R/path).read_bytes();assert edit(data,rows)==data
 assert foreign(before)==foreign(entries()),'Foreign staged entries changed after publication'
 receipt={'state':'OWNED_APPROVAL_INDEX_WORKTREE_RECONCILED','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'head':head.decode(),'owned_paths':sorted(owned),'foreign_staged_entries_verified_unchanged':len(foreign(before)),'working_rows':'Only exact original approval replacements/appends; current foreign working bytes preserved','lock':'Created exclusively for transaction; no existing foreign lock removed','source_tool':'Shared rowcommit.py unchanged','self_audit':True}
 (H/'RECOVERY_RECEIPT.json').write_bytes((json.dumps(receipt,indent=2)+'\n').encode());print('OWNED_APPROVAL_ROWS_RECONCILED',len(foreign(before)),flush=True)
finally:
 # Remove only the lock inode this process created, if publication did not consume it.
 if lock.exists() and lock.stat().st_ino==owned_inode:lock.unlink()
