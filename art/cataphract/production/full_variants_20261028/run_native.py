"""One bounded owned headless Blender job. Never opens the user's desktop."""
from pathlib import Path
import argparse,ctypes,json,os,subprocess,time
H=Path(__file__).resolve().parent;R=H.parents[3];W=R/'_work/cataphract-full-variants-20261028'
p=argparse.ArgumentParser();p.add_argument('--script',choices=['probe','transport_proof','gallery_native','contact_audit','batch_probe','tile_probe','depth_probe'],required=True);p.add_argument('--attempt',type=int,required=True);p.add_argument('--only');p.add_argument('--native',action='store_true');a=p.parse_args()
class Memory(ctypes.Structure):
    _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(k,ctypes.c_ulonglong) for k in ['totalPhysical','availablePhysical','totalPage','availablePage','totalVirtual','availableVirtual','extended']]
def available():
    m=Memory();m.length=ctypes.sizeof(m);assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m));return m.availablePhysical,m.availablePage
tag=f'{a.script}_{a.attempt}';log=W/(tag+'.log');err=W/(tag+'.err');record=W/(tag+'.job.json')
assert not log.exists() and not record.exists(),'Preserve old job output'
for job in W.glob('*.job.json'):
    v=json.loads(job.read_text());assert 'finished' in v,('Unclosed owned job; inspect its live process before launching',str(job))
physical,commit=available();assert physical>7*2**30 and commit>8*2**30,('Admission',physical,commit)
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='2',DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',DOTNET_GENERATE_ASPNET_CERTIFICATE='false')
command=['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--background','--factory-startup','-t','2','--python-exit-code','1','--python',str(H/(a.script+'.py'))]
if a.script in ['transport_proof','gallery_native','contact_audit','batch_probe','tile_probe','depth_probe']:command+=['--','--attempt',str(a.attempt)]
if a.only:
    assert (a.script in ['contact_audit','batch_probe','tile_probe'] and a.only in ['deaths']+[v['action'] for v in json.loads((H/'inputs.json').read_text())['actions']]) or (a.script=='gallery_native' and a.only=='yellow')
    command+=['--only',a.only]
if a.native:
    assert a.script in ['depth_probe','tile_probe'];command+=['--native']
timeout=1800 if a.script=='contact_audit' else 1200
start=time.monotonic();v={'command':command,'started':time.time(),'timeout_seconds':timeout,'minimum_available_physical_bytes':physical,'minimum_available_commit_bytes':commit}
with log.open('wb') as out,err.open('wb') as error:
    child=subprocess.Popen(command,cwd=R,env=env,stdout=out,stderr=error,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
    v['pid']=child.pid;record.write_text(json.dumps(v,indent=2)+'\n')
    k=ctypes.windll.kernel32;handle=k.OpenProcess(0x0200|0x0400,False,child.pid)
    if handle:k.SetProcessAffinityMask(handle,ctypes.c_size_t(49152 if os.cpu_count()>=16 else 3));k.CloseHandle(handle)
    failure=None
    try:
        while child.poll() is None:
            physical,commit=available();v['minimum_available_physical_bytes']=min(v['minimum_available_physical_bytes'],physical);v['minimum_available_commit_bytes']=min(v['minimum_available_commit_bytes'],commit)
            if physical<4*2**30 or commit<4*2**30 or time.monotonic()-start>timeout:raise RuntimeError('Owned Blender resource/time guard; logs retained')
            time.sleep(1)
    except BaseException as e:failure=repr(e);raise
    finally:
        if child.poll() is None:child.terminate()
        v.update(exit_code=child.wait(timeout=30),finished=time.time(),failure=failure);record.write_text(json.dumps(v,indent=2)+'\n')
    if v['exit_code']:raise SystemExit('Blender failed; inspect '+str(log)+' and '+str(err))
print('Closed',tag,'exit',v['exit_code'],'seconds',round(time.monotonic()-start,2),flush=True)
