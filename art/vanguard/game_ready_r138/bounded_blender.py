"""Run only our own created headless child with a measured private-memory cap.

This does not change the original R13520GiB gate or touch other processes. A
small scene-load experiment stops at4GiB private memory or3GiB remaining commit.
Keep the child's log and actual peak samples on every outcome.
"""
import argparse,ctypes,json,subprocess,time
from pathlib import Path
import sys
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path.insert(0,str(H.parent/'game_ready_r135'));import resources
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--script',type=Path,required=True);ap.add_argument('--private-gib',type=float,default=4);ap.add_argument('args',nargs=argparse.REMAINDER);a=ap.parse_args()
a.out.mkdir(exist_ok=False,parents=True);resources.require(a.out,minimum_commit=8*2**30,minimum_disk=2**30)
child_args=a.args[1:] if a.args[:1]==['--'] else a.args
command=['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--factory-startup','-b','-t','2','--python-exit-code','1','--python',str(a.script.resolve()),'--',*child_args]
api=ctypes.windll.kernel32;api.OpenProcess.argtypes=[ctypes.c_ulong,ctypes.c_bool,ctypes.c_ulong];api.OpenProcess.restype=ctypes.c_void_p;api.CloseHandle.argtypes=[ctypes.c_void_p]
get=ctypes.windll.psapi.GetProcessMemoryInfo;get.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_ulong]
peak=0;minimum=None;reason=None;last_live=0
with (a.out/'native.log').open('w',encoding='utf-8') as log:
 child=subprocess.Popen(command,cwd=R,stdout=log,stderr=subprocess.STDOUT)
 handle=api.OpenProcess(0x1000|0x10,False,child.pid);assert handle
 try:
  while child.poll() is None:
   m=resources.ProcessMemory();m.cb=ctypes.sizeof(m);assert get(handle,ctypes.byref(m),m.cb)
   peak=max(peak,int(m.PrivateUsage));available=resources.snapshot(a.out)['availableCommitBytes'];minimum=available if minimum is None else min(minimum,available)
   now=time.monotonic()
   if now-last_live>=.5:
    # A brief Windows reader lock must not interrupt the independent watchdog.
    # The controller conservatively reserves the full cap if telemetry ages.
    try:
     tmp=a.out/'live.tmp';tmp.write_text(json.dumps({'ownedChildPID':child.pid,'privateBytes':int(m.PrivateUsage),'atMonotonic':now}));tmp.replace(a.out/'live.json');last_live=now
    except OSError:pass
   if m.PrivateUsage>a.private_gib*2**30 or available<3*2**30:
    reason='Owned child private-memory cap' if m.PrivateUsage>a.private_gib*2**30 else 'Remaining commit reserve';child.kill();break
   time.sleep(.15)
  result=child.wait()
 finally:api.CloseHandle(handle)
record={'command':command,'ownedChildPID':child.pid,'exit':result,'peakPrivateBytes':peak,'minimumAvailableCommitBytes':minimum,'stoppedReason':reason,'scope':'Only this subprocess handle may be stopped. No other process/game/desktop/source mutation.'}
(a.out/'run.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record),flush=True);assert result==0 and reason is None,'Owned bounded experiment failed; preserved log/receipt'
