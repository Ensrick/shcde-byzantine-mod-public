"""Reuse exact hashed body gates; fresh cloth, reopened final gates, full render."""
import runpy,shutil,json,traceback,hashlib
from pathlib import Path
HERE=Path(__file__).absolute().parent;ROOT=HERE.parents[3];OUT=ROOT/'art/varangian/review/sword_celebrate_r2'
status={'state':'running','completed':[]}
try:
 r=json.loads((OUT/'manifest.json').read_text());h=hashlib.sha256((OUT/r['candidate']).read_bytes()).hexdigest()
 assert h==r['candidate_sha256']==r['body_candidate_sha256']
 assert json.loads((OUT/'preview_gate_status.json').read_text())['state']=='complete'
 for name in ('body_checks','plant_regression','gesture_checks','saved_checks'):
  c=json.loads((OUT/(name+'.json')).read_text());assert c['candidate_sha256']==h
  if name in ('plant_regression','gesture_checks'):assert c['passed']
  if name=='saved_checks':assert c['all_passed']
 shutil.copy2(OUT/'body_checks.json',OUT/'planted_body_only_checks.json')
 shutil.copy2(OUT/'saved_checks.json',OUT/'body_equipment_checks.json')
 status['completed'].append('unchanged_body_gates_reused')
 for helper in ('cloth.py','body_checks.py','plant_regression.py','gesture_checks.py','check.py','render.py'):
  status['active']=helper;(OUT/'worker_status.json').write_text(json.dumps(status,indent=2))
  print('PIPELINE_START',helper,flush=True);runpy.run_path(str(HERE/helper),run_name='__main__')
  status['completed'].append(helper);print('PIPELINE_DONE',helper,flush=True)
 status.update(state='complete',active=None)
except BaseException as e:status.update(state='failed',error=str(e),traceback=traceback.format_exc());raise
finally:(OUT/'worker_status.json').write_text(json.dumps(status,indent=2))
