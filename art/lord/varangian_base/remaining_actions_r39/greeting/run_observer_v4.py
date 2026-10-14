"""Root-granted lightweight red observer, 6 GiB sustained 15 s launch and 2 GiB live reserve."""
from pathlib import Path
import argparse,ctypes,json,subprocess,time,hashlib
OWN=Path(__file__).resolve().parent
REPO=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
class Memory(ctypes.Structure):
    _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong),('total_phys',ctypes.c_ulonglong),('avail_phys',ctypes.c_ulonglong),
              ('total_page',ctypes.c_ulonglong),('avail_page',ctypes.c_ulonglong),('total_virtual',ctypes.c_ulonglong),
              ('avail_virtual',ctypes.c_ulonglong),('extended',ctypes.c_ulonglong)]
def available():
    value=Memory();value.length=ctypes.sizeof(value)
    assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(value))
    return int(value.avail_phys)
class ProcessMemory(ctypes.Structure):
    _fields_=[('cb',ctypes.c_ulong),('faults',ctypes.c_ulong),('peak_working',ctypes.c_size_t),('working',ctypes.c_size_t),
              ('quota_peak_paged',ctypes.c_size_t),('quota_paged',ctypes.c_size_t),('quota_peak_nonpaged',ctypes.c_size_t),
              ('quota_nonpaged',ctypes.c_size_t),('pagefile',ctypes.c_size_t),('peak_pagefile',ctypes.c_size_t),('private',ctypes.c_size_t)]
def own_memory(child):
    value=ProcessMemory();value.cb=ctypes.sizeof(value)
    ok=ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(int(child._handle)),ctypes.byref(value),value.cb)
    return dict(working=int(value.working),private=int(value.private),peak_working=int(value.peak_working)) if ok else {'not_checked':'GetProcessMemoryInfo failed'}
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--resource-grant',required=True)
    parser.add_argument('--work',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();assert args.resource_grant.strip() and not args.work.exists() and not args.out.exists()
    args.work.mkdir(parents=True,exist_ok=False)
    gate=dict(status='RUNNING sustained resource gate',resource_grant=args.resource_grant,
              launch_floor_bytes=6*1024**3,sustain_seconds=15,monitor_seconds=.5,
              runner_sha256=sha(__file__),samples=[],child_launched=False)
    started_gate=time.monotonic()
    while True:
        free=available();gate['samples'].append(dict(seconds=time.monotonic()-started_gate,available=free))
        if free<6*1024**3:
            gate['status']='REFUSED before child launch: 6 GiB sustained gate'
            (args.work/'GATE.json').write_text(json.dumps(gate,indent=2),encoding='utf-8')
            raise RuntimeError((gate['status'],free))
        if time.monotonic()-started_gate>=15:break
        time.sleep(.5)
    gate['status']='PASS sustained 6 GiB 15 s'
    (args.work/'GATE.json').write_text(json.dumps(gate,indent=2),encoding='utf-8')
    freeze_path=OWN/'OBSERVER_V3_FREEZE.json';freeze=json.loads(freeze_path.read_text(encoding='utf-8'))
    assert all(sha(p)==h for p,h in freeze['sha256'].items()),'Frozen observer inputs changed'
    command=['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--background','--factory-startup','-t','2',
             'C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend',
             '--python-exit-code','1','--python',str(OWN/'observe_contacts_v3.py'),'--',str(args.out)]
    state=dict(status='RUNNING',resource_grant=args.resource_grant,command=command,launch_free_bytes=free,
               launch_floor_bytes=6*1024**3,sustain_seconds=15,live_reserve_bytes=2*1024**3,monitor_interval_s=.5,
               priority='BelowNormal',freeze_sha256=sha(freeze_path),runner_sha256=sha(__file__))
    started=time.monotonic();reason=None
    with (args.work/'blender.log').open('w',encoding='utf-8') as log,(args.work/'memory.jsonl').open('w',encoding='utf-8') as metrics:
        child=subprocess.Popen(command,cwd=REPO,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        state['pid']=child.pid;(args.work/'RUN.json').write_text(json.dumps(state,indent=2),encoding='utf-8')
        print('Greeting observer owned Blender PID',child.pid,flush=True)
        while child.poll() is None:
            free=available();metrics.write(json.dumps(dict(seconds=time.monotonic()-started,available=free,child=own_memory(child)))+'\n');metrics.flush()
            if free<2*1024**3:reason='Live 2 GiB user reserve fell';break
            if time.monotonic()-started>600:reason='Owned 600 s bound';break
            time.sleep(.5)
        if reason:child.terminate();child.wait(timeout=20)
        state.update(status='FAILED '+reason if reason else ('COMPLETE' if child.returncode==0 else 'FAILED native exit'),
                     exit_code=child.returncode,elapsed_seconds=time.monotonic()-started)
    state['frozen_inputs_unchanged']=all(sha(p)==h for p,h in freeze['sha256'].items())
    (args.work/'COMPLETE.json').write_text(json.dumps(state,indent=2),encoding='utf-8')
    print(json.dumps(state),flush=True)
    assert state['status']=='COMPLETE' and state['frozen_inputs_unchanged'],str(args.work/'blender.log')
if __name__=='__main__':main()
