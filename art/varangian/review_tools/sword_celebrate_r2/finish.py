"""Fail closed on full asset preservation before encoding the three complete views."""
import runpy,json,traceback
from pathlib import Path
HERE=Path(__file__).absolute().parent;ROOT=HERE.parents[3];OUT=ROOT/'art/varangian/review/sword_celebrate_r2'
status={'state':'running','completed':[]}
try:
 for helper in ('final_proof.py','asset_checks.py','encode_video.py'):
  status['active']=helper;runpy.run_path(str(HERE/helper),run_name='__main__');status['completed'].append(helper)
 status.update(state='complete',active=None)
except BaseException as e:status.update(state='failed',error=str(e));raise
finally:(OUT/'finish_status.json').write_text(json.dumps(status,indent=2))
