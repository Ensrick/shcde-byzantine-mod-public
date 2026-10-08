"""Serial body audit, fresh cloth, reopened final audits and complete rendering."""
import runpy,shutil,json,traceback
from pathlib import Path
HERE=Path(__file__).absolute().parent;ROOT=HERE.parents[3]
OUT=ROOT/'art/varangian/review/sword_celebrate_r1'
status={'state':'running','completed':[]}
try:
 for helper in ('body_checks.py','plant_regression.py','check.py','cloth.py','body_checks.py','plant_regression.py','check.py','render.py'):
  status['active']=helper;(OUT/'worker_status.json').write_text(json.dumps(status,indent=2))
  print('PIPELINE_START',helper,flush=True)
  runpy.run_path(str(HERE/helper),run_name='__main__')
  if helper=='body_checks.py' and len(status['completed'])==0:shutil.copy2(OUT/'body_checks.json',OUT/'planted_body_only_checks.json')
  if helper=='check.py' and 'cloth.py' not in status['completed']:shutil.copy2(OUT/'saved_checks.json',OUT/'body_equipment_checks.json')
  status['completed'].append(helper);print('PIPELINE_DONE',helper,flush=True)
 status.update(state='complete',active=None)
except BaseException as e:
 status.update(state='failed',error=str(e),traceback=traceback.format_exc());raise
finally:(OUT/'worker_status.json').write_text(json.dumps(status,indent=2))
