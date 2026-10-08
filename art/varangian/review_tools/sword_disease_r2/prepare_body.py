import runpy
from pathlib import Path
HERE=Path(__file__).absolute().parent
for name in ('physics_body.py','build.py','fit_props.py'):
    runpy.run_path(str(HERE/name),run_name='__main__')
