"""Root-granted light rest/geometry stage;4GiB launch,2GiB reserve,600s bound.

Based on inspection/dispatch_light.py. Only this fixed stage is accepted. No
cloth, render, arbitrary command or environment change is routed here.
"""
import argparse,ctypes,json,subprocess,time,hashlib
from pathlib import Path
OWN=Path(__file__).resolve().parent;REPO=OWN.parents[4]
BLENDER='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
SOURCE=Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')
SOURCE_HASH='33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
GEOMETRY=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/current_geometry_v1')
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,x):Path(p).write_text(json.dumps(x,indent=2)+'\n',encoding='utf-8')
class Memory(ctypes.Structure):
 _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong),('total_phys',ctypes.c_ulonglong),('avail_phys',ctypes.c_ulonglong),('total_page',ctypes.c_ulonglong),('avail_page',ctypes.c_ulonglong),('total_virtual',ctypes.c_ulonglong),('avail_virtual',ctypes.c_ulonglong),('extended',ctypes.c_ulonglong)]
def available():
 v=Memory();v.length=ctypes.sizeof(v);assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(v));return int(v.avail_phys)
class ProcessMemory(ctypes.Structure):
 _fields_=[('cb',ctypes.c_ulong),('faults',ctypes.c_ulong),('peak_working',ctypes.c_size_t),('working',ctypes.c_size_t),('quota_peak_paged',ctypes.c_size_t),('quota_paged',ctypes.c_size_t),('quota_peak_nonpaged',ctypes.c_size_t),('quota_nonpaged',ctypes.c_size_t),('pagefile',ctypes.c_size_t),('peak_pagefile',ctypes.c_size_t),('private',ctypes.c_size_t)]
def own_memory(child):
 v=ProcessMemory();v.cb=ctypes.sizeof(v);ok=ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(int(child._handle)),ctypes.byref(v),v.cb)
 return dict(working=int(v.working),private=int(v.private),peak_working=int(v.peak_working)) if ok else {'not_checked':'GetProcessMemoryInfo failed'}
def main():
 p=argparse.ArgumentParser();p.add_argument('--resource-grant',required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--log',type=Path,required=True);args=p.parse_args()
 assert args.resource_grant.strip() and args.out.is_absolute() and args.log.is_absolute() and not args.out.exists() and not args.log.exists()
 assert not GEOMETRY.exists(),'Original geometry sidecar is already present; preserve it and prepare an explicit reuse adapter'
 free=available();assert free>=4*1024**3,('Root light4GiB launch floor',free)
 assert sha(SOURCE)==SOURCE_HASH,'Changed approved source'
 deps=[SOURCE,OWN/'build_rest.py',REPO/'art/lord/varangian_base/arm_reset_r26/guard.py',REPO/'art/lord/varangian_base/carry_skirt_r28/clavicle_guard.py',REPO/'art/tools/gear_kit.py',Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json'),Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v1/rest.json'),Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v1/rest.npz'),Path('D:/CodexArtBackups/lord-varangian/cloaked_r9/Lord_Alert_Idle.blend')]
 dependencies={str(x):sha(x) for x in deps}
 args.log.parent.mkdir(parents=True,exist_ok=True);recipe=args.log.with_suffix('.frozen.py');assert not recipe.exists();recipe.write_bytes((OWN/'build_rest.py').read_bytes());dependencies[str(recipe)]=sha(recipe)
 command=[BLENDER,'--background','-t','2','--factory-startup',str(SOURCE),'--python-exit-code','1','--python',str(recipe),'--',str(args.out)]
 receipt=args.log.with_suffix('.json');trace=args.log.with_suffix('.memory.jsonl')
 state=dict(status='RUNNING',resource_grant=args.resource_grant,stage='rest_and_original_geometry_v1',command=command,launch_free_bytes=free,launch_floor_bytes=4*1024**3,live_reserve_bytes=2*1024**3,monitor_interval_s=.5,priority='BelowNormal;CREATE_NO_WINDOW',resource_basis='Root-approved lightweight actor allocation only; source sampling measured1.326GiB. Physics/render keeps separate5GiB floor.',dependencies=dependencies,recipe_sha256=sha(recipe),runner_sha256=sha(__file__),completion_scope='Rest actor build and read-only original geometry capture; saved contacts/cloth/pixel review/author acceptance remain separate')
 started=time.monotonic();reason=None
 with args.log.open('w',encoding='utf-8') as output,trace.open('w',encoding='utf-8') as metrics:
  child=subprocess.Popen(command,cwd=REPO,stdout=output,stderr=subprocess.STDOUT,creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS|subprocess.CREATE_NO_WINDOW);state['pid']=child.pid;write(receipt,state)
  while child.poll() is None:
   free=available();row=dict(seconds=time.monotonic()-started,available=free,child=own_memory(child));metrics.write(json.dumps(row)+'\n');metrics.flush()
   if free<2*1024**3:reason='Live2GiB reserve fell';break
   if time.monotonic()-started>600:reason='Owned600s bound';break
   time.sleep(.5)
  if reason:child.terminate();child.wait(timeout=20)
  state.update(status='FAILED '+reason if reason else ('NATIVE EXIT0; OUTPUT VALIDATION PENDING' if child.returncode==0 else 'FAILED native exit'),exit_code=child.returncode,elapsed_seconds=time.monotonic()-started,memory_trace=str(trace),memory_trace_sha256=sha(trace))
 drift=[path for path,digest in dependencies.items() if sha(path)!=digest]
 if drift:state['status']='FAILED frozen input drift';state['changed_inputs']=drift
 if state['status']=='NATIVE EXIT0; OUTPUT VALIDATION PENDING':
  try:
   result=json.loads((args.out/'RESULT.json').read_text());geometry=json.loads((GEOMETRY/'RESULT.json').read_text());candidate=Path(result['candidate'])
   assert result['sample_count']==181 and result['range']==[240,420] and result['fps']==60
   assert result['source_sha256']==SOURCE_HASH and sha(candidate)==result['candidate_sha256']
   assert result['maximum_source_body_pose_error']<2e-6 and result['maximum_arm_basis_error']<1e-7 and result['maximum_mace_local_error']<1e-7
   assert geometry['source_sha256']==geometry['source_after_sha256']==SOURCE_HASH and geometry['phase']==240
   assert sha(geometry['surfaces_npz'])==geometry['surfaces_sha256'] and len(geometry['objects'])>30
   state.update(status='COMPLETE rest build/source geometry stage',result=str(args.out/'RESULT.json'),result_sha256=sha(args.out/'RESULT.json'),geometry_result=str(GEOMETRY/'RESULT.json'),geometry_result_sha256=sha(GEOMETRY/'RESULT.json'))
  except Exception as exc:state.update(status='FAILED output contract',output_error=repr(exc))
 write(receipt,state);print(json.dumps(state),flush=True);assert state['status']=='COMPLETE rest build/source geometry stage',str(args.log)
if __name__=='__main__':main()
