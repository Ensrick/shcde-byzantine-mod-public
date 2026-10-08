"""Retain diagnostic check result even if unsafe; render diagnostic only."""
import runpy,sys,traceback,json
from pathlib import Path
H=Path(__file__).absolute().parent;O=H.parents[3]/'art/varangian/review/sword_disease_r2'
runpy.run_path(str(H/'coupled_sword.py'),run_name='__main__')
try:
    sys.argv=[str(H/'check.py'),'probe'];runpy.run_path(str(H/'check.py'),run_name='__main__')
except AssertionError as e:
    (O/'probe_failure.txt').write_text(str(e));print('DIAGNOSTIC_CONTACT_FAILURE',str(e),flush=True)
sys.argv=[str(H/'render.py'),'diagnose'];runpy.run_path(str(H/'render.py'),run_name='__main__')
