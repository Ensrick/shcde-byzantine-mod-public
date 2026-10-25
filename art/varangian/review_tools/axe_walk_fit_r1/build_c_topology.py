import sys,runpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import H
runpy.run_path(str(H/'build_c.py'),run_name='__main__')
