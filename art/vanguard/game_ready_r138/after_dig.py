"""Serialize triangular exports after the captured owned digging worker.

This exports only; no package promotion, shared-install writes or game launch.
"""
import argparse,ctypes,json,subprocess,sys,time
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--predecessor-pid',type=int,required=True)
ap.add_argument('--plan',type=Path,required=True);ap.add_argument('--dig-plan',type=Path,required=True)
a=ap.parse_args();plan=json.loads(a.plan.read_text());O=Path(plan['output'])
api=ctypes.windll.kernel32
api.OpenProcess.argtypes=[ctypes.c_ulong,ctypes.c_bool,ctypes.c_ulong];api.OpenProcess.restype=ctypes.c_void_p
api.GetExitCodeProcess.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_ulong)];api.CloseHandle.argtypes=[ctypes.c_void_p]
handle=api.OpenProcess(0x1000,False,a.predecessor_pid);assert handle
try:
 print('WAIT captured owned dig worker; triangle queued. NO INSTALL',flush=True)
 while True:
  exitcode=ctypes.c_ulong();assert api.GetExitCodeProcess(handle,ctypes.byref(exitcode))
  if exitcode.value!=259:
   assert exitcode.value==0,('Owned dig worker failed/stopped; no triangle',exitcode.value);break
  time.sleep(30)
finally:api.CloseHandle(handle)
dig=json.loads(a.dig_plan.read_text());assert len(dig['groups'])==1
for pattern in dig['patterns']:
 d=Path(dig['output'])/'frames'/pattern['key']/'dig';r=json.loads((d/'frames.json').read_text())
 assert r['source']==dig['groups'][0] and len(r['frames'])==120
 assert json.loads((d/'clipping.json').read_text())==[]
assert plan['groups'][0]==dig['groups'][0]
sys.path.insert(0,str(H.parent/'game_ready_r135'));import resources
stable=0
while stable<3:
 s=resources.snapshot(O);stable=stable+1 if s['availableCommitBytes']>=20*2**30 and s['diskFreeBytes']>=8*2**30 else 0
 if stable<3:time.sleep(10 if stable else 30)
blender='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
assert not (O/'native_facing.json').exists(),'Do not overwrite audit evidence'
with (O/'logs/native_facing_initial.log').open('w') as log:
 result=subprocess.run([blender,'--factory-startup','-b','-t','2','--python-exit-code','1','--python',str(H.parent/'game_ready_r137/check_native_facing.py'),'--','--plan',str(a.plan)],cwd=R,stdout=log,stderr=subprocess.STDOUT)
assert result.returncode==0 and json.loads((O/'native_facing.json').read_text())['passed']
print('Native facing audit PASS; start117 complete triangular banks. NO INSTALL',flush=True)
result=subprocess.run([sys.executable,'-X','utf8',str(H/'resume_triangle.py'),'--plan',str(a.plan),'--blender',blender],cwd=R)
assert result.returncode==0,'Triangle export failed; preserve logs/partial assets'
print('ALL117 TRIANGULAR BANKS EXPORTED; package/review/install still required.',flush=True)
