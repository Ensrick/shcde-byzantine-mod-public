"""Narrow root-granted current death build or read-only saved replay.

The prior exact-floor observer measured0.7s per half frame. These complete649
jobs add all-phase native critical BVHs and exact component/winding queries;
source full-topology timing measured1.545s in its conservative worst case.
Canonical original188action checks stay complete. Each has an explicit1800s
ceiling; no implicit retry/chunk/restart, no physics or rendering.
"""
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
    m=ProcessMemory();m.cb=ctypes.sizeof(m);ok=ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(int(child._handle)),ctypes.byref(m),m.cb)
    return dict(working=int(m.working),private=int(m.private),peak_working=int(m.peak_working)) if ok else dict(not_checked='Own process memory query failed')
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--resource-grant',required=True);ap.add_argument('--mode',choices=['build','audit'],required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--native',type=Path);ap.add_argument('--build-out',type=Path);ap.add_argument('--log',type=Path,required=True);args=ap.parse_args()
    assert args.resource_grant.strip() and not args.out.exists() and not args.log.exists()
    assert available()>=5*1024**3,('Full canonical collector5GiB initial gate',available())
    freeze=OWN/'DEATH_BUILD_V3_FREEZE.json';data=json.loads(freeze.read_text(encoding='utf-8'));dependencies=data['dependencies']
    for p,h in dependencies.items():assert sha(p)==h,('Frozen input drift',p)
    assert data['resource_policy']['max_seconds']==1800,'Explicit complete649 native budget changed'
    if args.mode=='build':
        assert args.native is not None and not args.native.exists() and args.build_out is None
        actor=SOURCE;script=OWN/'build_death_v3.py';payload=[str(args.out),str(args.native)]
    else:
        assert args.build_out is not None and args.native is None
        result=json.loads((args.build_out/'RESULT.json').read_text(encoding='utf-8'));actor=Path(result['candidate']);assert sha(actor)==result['candidate_sha256'];script=OWN/'audit_death_v3.py';payload=[str(args.build_out),str(args.out)]
    gate_started=time.monotonic();stable_started=gate_started;startup=[]
    while time.monotonic()-stable_started<15:
        now=time.monotonic();free=available();startup.append(dict(seconds=now-gate_started,available=free))
        if free<5*1024**3:stable_started=now
        assert now-gate_started<60,'Sustained5GiB gate unavailable within60s; no native child'
        time.sleep(.5)
    command=[BLENDER,'--background','-t','2','--factory-startup',str(actor),'--python-exit-code','1','--python',str(script),'--',*payload]
    args.log.parent.mkdir(parents=True,exist_ok=True);receipt=args.log.with_suffix('.json');trace=args.log.with_suffix('.memory.jsonl')
    state=dict(status='RUNNING',resource_grant=args.resource_grant,mode=args.mode,command=command,launch_floor_bytes=5*1024**3,live_reserve_bytes=2*1024**3,monitor_interval_s=.5,priority='BelowNormal',max_seconds=1800,startup_sustained_gate_seconds=15,startup_gate_samples=startup,dependencies=dependencies,freeze_sha256=sha(freeze),runner_sha256=sha(__file__))
    start=time.monotonic();reason=None
    with args.log.open('x',encoding='utf-8') as log,trace.open('x',encoding='utf-8') as stream:
        launch_sample=available();assert launch_sample>=5*1024**3,('Fresh native launch sample below5GiB',launch_sample)
        state['actual_pre_popen_available_bytes']=launch_sample
        child=subprocess.Popen(command,cwd=REPO,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS|subprocess.CREATE_NO_WINDOW)
        state['owned_pid']=child.pid;write(receipt,state);print(json.dumps(dict(status='NATIVE OWNED CHILD',pid=child.pid,command=command)),flush=True)
        while child.poll() is None:
            free=available();row=dict(seconds=time.monotonic()-start,available=free,child=child_memory(child));stream.write(json.dumps(row)+'\n');stream.flush()
            if free<2*1024**3:reason='Live2GiB reserve fell';break
            if time.monotonic()-start>1800:reason='Owned1800second bound';break
            time.sleep(.5)
        if reason:child.terminate();child.wait(timeout=20)
        state.update(status='FAILED '+reason if reason else ('COMPLETE' if child.returncode==0 else 'FAILED native exit'),exit_code=child.returncode,elapsed_s=time.monotonic()-start,memory_trace=str(trace),memory_trace_sha256=sha(trace))
    samples=[json.loads(line) for line in trace.read_text(encoding='utf-8').splitlines() if line.strip()];minimum=min([launch_sample]+[int(row['available']) for row in samples])
    error_lines=[line for line in args.log.read_text(encoding='utf-8',errors='replace').splitlines() if 'Traceback (most recent call last)' in line or 'Error: Python:' in line]
    refusal=[]
    if reason:refusal.append('Recorded own termination')
    if error_lines:refusal.append('Recorded native exception')
    if minimum<2*1024**3:refusal.append('Recorded live reserve violation')
    if state['elapsed_s']>1800:refusal.append('Observed owned bound exceeded')
    state.update(recorded_termination_reason=reason,minimum_available_bytes=minimum,recorded_native_error_lines=error_lines)
    if refusal:state['status']='FAILED completed-output guard';state['completion_refusal_reasons']=refusal
    changed=[p for p,h in dependencies.items() if sha(p)!=h]
    if changed:
        state['status']='FAILED completed-output guard';state.setdefault('completion_refusal_reasons',[]).append('Frozen input changed during own child');state['changed_frozen_inputs']=changed
    if state['status']=='COMPLETE':
        try:
            completed=args.out/'RESULT.json';assert completed.exists(),'Native exit0 without complete result'
            completed_data=json.loads(completed.read_text(encoding='utf-8'));count=completed_data['native_pre_key_frames'] if args.mode=='build' else completed_data['saved_phase_count'];assert count==649,'Exit0 without complete649phase proof'
            state['actual_result_sha256']=sha(completed)
        except Exception as error:
            state['status']='FAILED completed-output guard';state.setdefault('completion_refusal_reasons',[]).append(str(error));state['completed_output_exception_type']=type(error).__name__
    write(receipt,state);print(json.dumps(state),flush=True);assert state['status']=='COMPLETE',str(args.log)
if __name__=='__main__':main()
