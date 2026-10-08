import runpy,json,traceback
from pathlib import Path
HERE=Path(__file__).absolute().parent;ROOT=HERE.parents[3];OUT=ROOT/'art/varangian/review/sword_celebrate_r2'
status={'state':'running','completed':[]}
try:
 for name in ('body_checks.py','plant_regression.py','gesture_checks.py','check.py'):
  status['active']=name;(OUT/'preview_gate_status.json').write_text(json.dumps(status,indent=2))
  runpy.run_path(str(HERE/name),run_name='__main__');status['completed'].append(name)
 status.update(state='complete',active=None)
except BaseException as e:status.update(state='failed',error=str(e),traceback=traceback.format_exc());raise
finally:(OUT/'preview_gate_status.json').write_text(json.dumps(status,indent=2))
