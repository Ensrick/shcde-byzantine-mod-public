"""Complete scoped checks, sequential scene resets; then fresh render separately."""
import runpy
from pathlib import Path
HERE=Path(__file__).resolve().parent
runpy.run_path(str(HERE/'finish_checks.py'),run_name='__main__')
runpy.run_path(str(HERE/'compare_pose.py'),run_name='__main__')
