import sys,runpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import common
old=Path.read_text
def read(p,*a,**k):
    if p==common.S/'manifest_b.json':return old(common.S/'manifest_c.json',*a,**k)
    return old(p,*a,**k)
Path.read_text=read
original=common.record
common.record=lambda n,v:original('arm_cloth_checks_c.json',v)
runpy.run_path(str(common.H/'arm_cloth_b.py'),run_name='__main__')
