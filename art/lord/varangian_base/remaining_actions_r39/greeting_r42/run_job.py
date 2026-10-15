"""One root-owned headless R42 Blender child; do not control other jobs."""
import argparse,ctypes,hashlib,json,os,shutil,subprocess,time
from pathlib import Path

OWN=Path(__file__).resolve().parent;REPO=OWN.parents[4]
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for chunk in iter(lambda:f.read(4*1024*1024),b''):h.update(chunk)
 return h.hexdigest()
def ram():
 class Mem(ctypes.Structure):
  _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(k,ctypes.c_ulonglong) for k in ('total','available','page','pagefree','virtual','virtualfree','ext')]
 m=Mem();m.length=ctypes.sizeof(m);assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m));return m.available/2**30
def write(p,x):Path(p).write_text(json.dumps(x,indent=2)+'\n',encoding='utf-8')

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--scene',type=Path,required=True);p.add_argument('--scene-sha',required=True)
 p.add_argument('--script',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--job',type=Path,required=True)
 p.add_argument('--dependencies',type=Path,help='Explicit path-to-SHA map of the action-specific transitive recipe inputs')
 p.add_argument('--entry-ram-gib',type=float,default=5,help='May strengthen, never lower, the5GiB entry reserve')
 p.add_argument('--max-seconds',type=int,default=600);a=p.parse_args()
 assert a.script.resolve().is_relative_to(OWN) and 30<=a.max_seconds<=1500
 assert 5<=a.entry_ram_gib<=16
 assert sha(a.scene)==a.scene_sha and a.script.is_file() and not a.job.exists() and not a.output.exists()
 assert not a.job.resolve().is_relative_to(REPO) and not a.output.resolve().is_relative_to(REPO)
 assert shutil.disk_usage(a.job.anchor).free/2**30>=6
 a.job.mkdir(parents=True);env=dict(os.environ)
 native=Path('C:/Program Files/Blender Foundation/Blender 4.4/blender.exe')
 dependencies={str(x.resolve()):sha(x) for x in [a.script,OWN/'CASE.json',Path(__file__)]}
 if a.dependencies:
  supplied=json.loads(a.dependencies.read_text(encoding='utf-8'))
  assert supplied and all(sha(k)==v for k,v in supplied.items()),'Action-specific frozen dependencies changed'
  dependencies.update(supplied);dependencies[str(a.dependencies.resolve())]=sha(a.dependencies)
 spec=dict(scene=str(a.scene.resolve()),scene_sha256=a.scene_sha,script=str(a.script.resolve()),script_sha256=sha(a.script),
    output=str(a.output.resolve()),native_sha256=sha(native),source_map=dependencies,entry_ram_gib=a.entry_ram_gib,entry_sustained_seconds=15,
    live_reserve_gib=2,cpu_threads=2,priority='BELOW_NORMAL',seconds=a.max_seconds,other_jobs_controlled=False)
 write(a.job/'FREEZE.json',spec);deadline=time.monotonic()+900;ready=None;last=-30
 while True:
  now=time.monotonic();available=ram()
  ready=(ready if ready is not None else now) if available>=a.entry_ram_gib else None
  if ready is not None and now-ready>=15:break
  if now>=deadline:write(a.job/'COMPLETED.json',dict(status='WAIT_EXPIRED_NO_NATIVE',available_gib=available));return
  if now-last>=30:print('R42 waiting for',a.entry_ram_gib,'GiB memory; all other jobs remain running',round(available,2),flush=True);last=now
  time.sleep(3)
 assert all(sha(k)==v for k,v in dependencies.items()) and sha(a.scene)==a.scene_sha
 command=[str(native),'--factory-startup','-b',str(a.scene.resolve()),'-t','2','--python-exit-code','1','--python',str(a.script.resolve()),'--',str(a.output.resolve())]
 start=time.monotonic();minimum=ram();reason=None
 with (a.job/'stdout.log').open('wb') as out,(a.job/'stderr.log').open('wb') as err:
  child=subprocess.Popen(command,cwd=REPO,env=env,stdout=out,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
  write(a.job/'STARTED.json',dict(pid=child.pid,command=command,available_gib=minimum,freeze_sha256=sha(a.job/'FREEZE.json')))
  print('R42 native started',child.pid,flush=True)
  while child.poll() is None:
   available=ram();minimum=min(minimum,available)
   if available<2:reason='Own child stopped below2GiB RAM reserve';child.kill();break
   if time.monotonic()-start>a.max_seconds:reason='Own child exceeded bounded wall time';child.kill();break
   try:child.wait(timeout=3)
   except subprocess.TimeoutExpired:pass
  code=child.wait()
 record=dict(status='COMPLETED' if code==0 and reason is None else 'FAILED_PRESERVED',pid=child.pid,exit_code=code,
    reason=reason,seconds=time.monotonic()-start,minimum_available_gib=minimum,freeze_sha256=sha(a.job/'FREEZE.json'),
    source_unchanged=sha(a.scene)==a.scene_sha,source_dependencies_unchanged=all(sha(k)==v for k,v in dependencies.items()),
    other_jobs_controlled=False,game_or_desktop=False)
 write(a.job/'COMPLETED.json',record);print(json.dumps(record),flush=True)
 assert code==0 and reason is None and record['source_unchanged'] and record['source_dependencies_unchanged']

if __name__=='__main__':main()
