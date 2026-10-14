"""Bounded exclusive canonical body job; no run until root grants the slot."""
import argparse,ctypes,json,subprocess,time,hashlib
from pathlib import Path
OWN=Path(__file__).resolve().parent
REPO=Path('${REPO_FWD}')
SOURCE=Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')
BLENDER='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,v):Path(p).write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8')
class Memory(ctypes.Structure):
    _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong),('total_phys',ctypes.c_ulonglong),('avail_phys',ctypes.c_ulonglong),('total_page',ctypes.c_ulonglong),('avail_page',ctypes.c_ulonglong),('total_virtual',ctypes.c_ulonglong),('avail_virtual',ctypes.c_ulonglong),('extended',ctypes.c_ulonglong)]
def available():
    m=Memory();m.length=ctypes.sizeof(m);assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m));return int(m.avail_phys)
class ProcessMemory(ctypes.Structure):
    _fields_=[('cb',ctypes.c_ulong),('faults',ctypes.c_ulong),('peak_working',ctypes.c_size_t),('working',ctypes.c_size_t),('quota_peak_paged',ctypes.c_size_t),('quota_paged',ctypes.c_size_t),('quota_peak_nonpaged',ctypes.c_size_t),('quota_nonpaged',ctypes.c_size_t),('pagefile',ctypes.c_size_t),('peak_pagefile',ctypes.c_size_t),('private',ctypes.c_size_t)]
def child_memory(child):
    m=ProcessMemory();m.cb=ctypes.sizeof(m)
    ok=ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(int(child._handle)),ctypes.byref(m),m.cb)
    return dict(working=int(m.working),private=int(m.private),peak_working=int(m.peak_working)) if ok else dict(not_checked='Own process memory query failed')
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--resource-grant',required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--native',type=Path,required=True);ap.add_argument('--log',type=Path,required=True);args=ap.parse_args()
    assert args.resource_grant.strip() and not args.out.exists() and not args.native.exists() and not args.log.exists()
    assert available()>=5*1024**3,('Original canonical full-collector5GiB launch floor',available())
    freeze=OWN/'DEATH_BUILD_V1_FREEZE.json';data=json.loads(freeze.read_text(encoding='utf-8'));dependencies=data['dependencies']
    for p,h in dependencies.items():assert sha(p)==h,('Frozen input drift',p)
    command=[BLENDER,'--background','-t','2','--factory-startup',str(SOURCE),'--python-exit-code','1','--python',str(OWN/'build_death_v1.py'),'--',str(args.out),str(args.native)]
    args.log.parent.mkdir(parents=True,exist_ok=True);receipt=args.log.with_suffix('.json');trace=args.log.with_suffix('.memory.jsonl')
    state=dict(status='RUNNING',resource_grant=args.resource_grant,command=command,launch_free_bytes=available(),launch_floor_bytes=5*1024**3,live_reserve_bytes=2*1024**3,monitor_interval_s=.5,priority='BelowNormal',max_seconds=600,dependencies=dependencies,freeze_sha256=sha(freeze),runner_sha256=sha(__file__))
    start=time.monotonic();reason=None
    with args.log.open('x',encoding='utf-8') as log,trace.open('x',encoding='utf-8') as stream:
        child=subprocess.Popen(command,cwd=REPO,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS|subprocess.CREATE_NO_WINDOW)
        state['owned_pid']=child.pid;write(receipt,state)
        while child.poll() is None:
            free=available();row=dict(seconds=time.monotonic()-start,available=free,child=child_memory(child));stream.write(json.dumps(row)+'\n');stream.flush()
            if free<2*1024**3:reason='Live2GiB reserve fell';break
            if time.monotonic()-start>600:reason='Owned600-second bound';break
            time.sleep(.5)
        if reason:child.terminate();child.wait(timeout=20)
        state.update(status='FAILED '+reason if reason else ('COMPLETE' if child.returncode==0 else 'FAILED native exit'),exit_code=child.returncode,elapsed_s=time.monotonic()-start,memory_trace=str(trace),memory_trace_sha256=sha(trace))
    for p,h in dependencies.items():assert sha(p)==h,('Protected input changed during own job',p)
    write(receipt,state);print(json.dumps(state),flush=True);assert state['status']=='COMPLETE',str(args.log)
if __name__=='__main__':main()
