"""Owned offline actual rigid-surface diagnostic; no Blender/model changes."""
import argparse,json,subprocess,time
from pathlib import Path
from dispatch_light import available,own_memory,sha,write
OWN=Path(__file__).resolve().parent;REPO=OWN.parents[4]
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39')
PYTHON='C:/Users/danjo/AppData/Local/Programs/Python/Python313/python.exe'
def main():
 p=argparse.ArgumentParser();p.add_argument('--action',choices=['right_diagonal'],required=True);a=p.parse_args();directory=WORK/('existing_actions/reachable_'+a.action+'_grip_v2');planfile=directory/'PLAN.json';plan=json.loads(planfile.read_text())
 log=WORK/('existing_actions/rigid_'+a.action+'_v2.log');assert not log.exists() and not (directory/'ACTUAL_RIGID_SURFACES.json').exists() and available()>=2.5*1024**3
 metadata=WORK/('existing_actions/samples_v2/'+a.action+'.json');meta=json.loads(metadata.read_text());gpath=WORK/'existing_actions/current_geometry_v1/RESULT.json';geometry=json.loads(gpath.read_text())
 deps=[OWN/'check_rigid_v2.py',OWN/'run_rigid_v2.py',OWN/'dispatch_light.py',OWN.parent/'mapping_review/strict_surface_contacts.py',planfile,metadata,Path(meta['samples_file']),gpath,Path(geometry['surfaces_npz']),Path(PYTHON),Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')]
 frozen={str(path):sha(path) for path in deps};recipe=log.with_suffix('.frozen.py');assert not recipe.exists();recipe.write_bytes((OWN/'check_rigid_v2.py').read_bytes());frozen[str(recipe)]=sha(recipe)
 command=[PYTHON,'-B',str(recipe),'--action',a.action];receipt=log.with_suffix('.json');trace=log.with_suffix('.memory.jsonl');state=dict(status='RUNNING OFFLINE RIGID DIAGNOSTIC',action=a.action,command=command,dependencies=frozen,native_scene_open=False,threads=1,bound_seconds=300,live_reserve_bytes=2*1024**3,RSS_bound_bytes=512*1024**2);started=time.monotonic();reason=None
 with log.open('w',encoding='utf-8') as output,trace.open('w',encoding='utf-8') as metrics:
  child=subprocess.Popen(command,cwd=REPO,stdout=output,stderr=subprocess.STDOUT,creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS|subprocess.CREATE_NO_WINDOW);state['pid']=child.pid;write(receipt,state)
  while child.poll() is None:
   mem=own_memory(child);free=available();metrics.write(json.dumps(dict(seconds=time.monotonic()-started,available=free,child=mem))+'\n');metrics.flush()
   if free<2*1024**3:reason='Live2GiB reserve fell'
   elif mem.get('working',0)>512*1024**2:reason='Owned512MiB RSS bound'
   elif time.monotonic()-started>300:reason='Owned300s bound'
   if reason:child.terminate();child.wait(timeout=20);break
   time.sleep(.5)
 state.update(status='FAILED '+reason if reason else 'DIAGNOSTIC OUTPUT VALIDATION PENDING' if child.returncode==0 else 'FAILED native-independent diagnostic exit',exit_code=child.returncode,elapsed_seconds=time.monotonic()-started,memory_trace_sha256=sha(trace))
 drift=[path for path,value in frozen.items() if not Path(path).is_file() or sha(path)!=value]
 if drift:state.update(status='FAILED frozen input drift',changed_inputs=drift)
 if state['status']=='DIAGNOSTIC OUTPUT VALIDATION PENDING':
  try:
   resultfile=directory/'ACTUAL_RIGID_SURFACES.json';result=json.loads(resultfile.read_text());assert result['samples']==len(result['rows'])==plan['sample_count'] and result['plan_sha256']==sha(planfile) and result['recipe_sha256']==sha(recipe)
   assert len(result['actual_equipment_names'])==9 and result['action']==a.action
   state.update(status='COMPLETE RIGID DIAGNOSTIC; rejected crossings' if result['bad'] else 'COMPLETE NO NONCOPLANAR RIGID CROSSINGS; native/skinned/visual checks pending',result=str(resultfile),result_sha256=sha(resultfile),bad=result['bad'])
  except Exception as error:state.update(status='FAILED diagnostic output contract',error=repr(error))
 write(receipt,state);print(json.dumps(state),flush=True);assert state['status'].startswith('COMPLETE '),str(log)
if __name__=='__main__':main()
