import runpy
from pathlib import Path
runpy.run_path(str(Path(__file__).with_name('audit_final.py')),run_name='__main__')
