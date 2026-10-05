import runpy
from pathlib import Path
HERE=Path(__file__).resolve().parent
for name in ('motion_checks.py','verify.py','preservation.py'):runpy.run_path(str(HERE/name),run_name='__main__')
