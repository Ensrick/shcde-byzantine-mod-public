"""Run actual shared rowcommit using an owned index transaction; foreign entries frozen."""
import os,shutil,subprocess,tempfile,time,json
from pathlib import Path
def commit(root,spec,message):
 root=Path(root);directory=Path(tempfile.mkdtemp(prefix='varangian-axe-idle-record-'));private=directory/'index';sp=directory/'spec.json';msg=directory/'message.txt';sp.write_text(json.dumps(spec,indent=2));msg.write_text(message)
 def git(*args,env=None):return subprocess.check_output(['git','-C',str(root),*args],env=env)
 gd=Path(git('rev-parse','--absolute-git-dir').decode().strip()).resolve();assert gd==root/'.git';index=gd/'index';lock=gd/'index.lock';inode=None
 for _ in range(40):
  try:fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_RDWR);inode=os.fstat(fd).st_ino;os.close(fd);break
  except FileExistsError:time.sleep(.25)
 else:raise RuntimeError('Foreign index lock retained; no lock removed or mutation attempted')
 try:
  shutil.copyfile(index,private);env=dict(os.environ,GIT_INDEX_FILE=str(private),GIT_OPTIONAL_LOCKS='0');owned=set(spec.get('whole',[]))|{q['path'] for q in spec.get('rows',[])}
  def foreign():return {q.split(b'\t',1)[1]:q.split(b'\t',1)[0] for q in git('ls-files','--stage','-z',env=env).split(b'\0') if q and q.split(b'\t',1)[1].decode() not in owned}
  before=foreign();subprocess.run([os.sys.executable,str(root/'tools/git/rowcommit.py'),str(root),str(sp),str(msg)],check=True,env=env);assert before==foreign(),'Foreign staged entries changed'
  with lock.open('wb') as stream:stream.write(private.read_bytes());stream.flush();os.fsync(stream.fileno())
  os.replace(lock,index);print('OWNED_ROWS_INDEX_TRANSACTION',len(before),'foreign entries preserved',flush=True)
 finally:
  if lock.exists() and lock.stat().st_ino==inode:lock.unlink()
 return git('rev-parse','HEAD').decode().strip()
