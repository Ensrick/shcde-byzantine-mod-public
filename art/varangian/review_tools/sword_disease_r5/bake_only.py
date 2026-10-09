"""Resume from saved Bullet trajectory in a fresh owned worker."""
import runpy
from pathlib import Path
H=Path(__file__).absolute().parent
for name in ('build.py','fit_props.py'):runpy.run_path(str(H/name),run_name='__main__')
