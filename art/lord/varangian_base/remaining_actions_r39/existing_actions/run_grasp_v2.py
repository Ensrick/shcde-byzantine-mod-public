"""One owned offline small-grasp refinement, real Python PID and frozen inputs."""
import argparse,json,subprocess,time
from pathlib import Path
from dispatch_light import available,own_memory,sha,write
OWN=Path(__file__).resolve().parent;REPO=OWN.parents[4]
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39')
PYTHON='C:/Users/danjo/AppData/Local/Programs/Python/Python313/python.exe'
def main():
 p=argparse.ArgumentParser();p.add_argument('--action',choices=['right_diagonal'],required=True);p.add_argument('--global-version',type=int,choices=[4],required=True);a=p.parse_args()
 log=WORK/('existing_actions/grasp_'+a.action+'_v2.log');resultdir=WORK/('existing_actions/reachable_'+a.action+'_grip_v2')
 assert not log.exists() and not resultdir.exists() and available()>=2.5*1024**3
 parent=WORK/('existing_actions/reachable_'+a.action+'_v'+str(a.global_version)+'/PLAN.json');plan=json.loads(parent.read_text())
 dependencies={**plan['dependencies'],str(parent):sha(parent)}
 for path in [OWN/'refine_grasp_v2.py',OWN/'run_grasp_v2.py',OWN/'dispatch_light.py',OWN/'arm_model.py',Path(PYTHON),Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')]:dependencies[str(path)]=sha(path)
 assert all(sha(path)==value for path,value in dependencies.items()),'Original global inputs changed'
 recipe=log.with_suffix('.frozen.py');assert not recipe.exists();recipe.write_bytes((OWN/'refine_grasp_v2.py').read_bytes());dependencies[str(recipe)]=sha(recipe)
 command=[PYTHON,'-B',str(recipe),'--action',a.action,'--global-version',str(a.global_version)];receipt=log.with_suffix('.json');trace=log.with_suffix('.memory.jsonl')
 state=dict(status='RUNNING OFFLINE GRASP ONLY',action=a.action,command=command,dependencies=dependencies,native_scene_open=False,numerical_threads=1,priority='BelowNormal;CREATE_NO_WINDOW',bound_seconds=300,live_free_reserve_bytes=2*1024**3,child_RSS_bound_bytes=512*1024**2)
 started=time.monotonic();reason=None
 with log.open('w',encoding='utf-8') as output,trace.open('w',encoding='utf-8') as metrics:
  child=subprocess.Popen(command,cwd=REPO,stdout=output,stderr=subprocess.STDOUT,creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS|subprocess.CREATE_NO_WINDOW);state['pid']=child.pid;write(receipt,state)
  while child.poll() is None:
   mem=own_memory(child);free=available();metrics.write(json.dumps(dict(seconds=time.monotonic()-started,available=free,child=mem))+'\n');metrics.flush()
   if free<2*1024**3:reason='Live2GiB free reserve fell'
   elif mem.get('working',0)>512*1024**2:reason='Owned512MiB RSS bound'
   elif time.monotonic()-started>300:reason='Owned300s bound'
   if reason:child.terminate();child.wait(timeout=20);break
   time.sleep(.5)
 state.update(status='FAILED '+reason if reason else 'NUMERIC OUTPUT VALIDATION PENDING' if child.returncode==0 else 'FAILED numeric exit',exit_code=child.returncode,elapsed_seconds=time.monotonic()-started,memory_trace_sha256=sha(trace))
 drift=[path for path,value in dependencies.items() if not Path(path).is_file() or sha(path)!=value]
 if drift:state.update(status='FAILED frozen input drift',changed_inputs=drift)
 if state['status']=='NUMERIC OUTPUT VALIDATION PENDING':
  try:
   result=json.loads((resultdir/'PLAN.json').read_text());slide=json.loads((resultdir/'AXIAL_SLIDE_CONTRACT.json').read_text());assert len(result['rows'])==plan['sample_count'] and result['recipe_sha256']==sha(recipe)
   assert result['native_bounds_unchanged'] and result['source_body_unchanged'] and result['entry_terminal_controls_exact'];assert slide['plan_sha256']==sha(resultdir/'PLAN.json') and slide['entry_terminal_location_exact']
   assert result['maximum_control_correction_deg']<=3+1e-6
   state.update(status='COMPLETE OFFLINE GRASP; native/actual geometry/pixels remain',result=str(resultdir/'PLAN.json'),result_sha256=sha(resultdir/'PLAN.json'),maximum_grasp_position_mm=result['maximum_grasp_position_mm'],maximum_grasp_axis_deg=result['maximum_grasp_axis_deg'],maximum_planned_head_change_mm=result['maximum_planned_head_change_mm'])
  except Exception as error:state.update(status='FAILED output contract',error=repr(error))
 write(receipt,state);print(json.dumps(state),flush=True);assert state['status'].startswith('COMPLETE OFFLINE GRASP'),str(log)
if __name__=='__main__':main()
