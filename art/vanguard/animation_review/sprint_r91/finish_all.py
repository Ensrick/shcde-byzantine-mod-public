"""Independent source-motion check, full equipped samples, protected asset hashes."""
import runpy
from pathlib import Path
HERE=Path(__file__).resolve().parent
for name in ('ground_clearance.py','source_motion_checks.py','verify.py','finish_checks.py'):runpy.run_path(str(HERE/name),run_name='__main__')
