"""Complete equipped saved-scene check before rendering the review loop."""
import runpy
from pathlib import Path
HERE=Path(__file__).resolve().parent
runpy.run_path(str(HERE/'verify.py'),run_name='__main__')
runpy.run_path(str(HERE/'render.py'),run_name='__main__')
