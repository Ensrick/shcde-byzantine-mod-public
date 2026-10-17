"""Original native guard/equipped surfaces, new action-specific direction test."""
import sys
from pathlib import Path
LOCAL=Path(__file__).resolve().parent
sys.path.insert(0,str(LOCAL))
source=LOCAL.parent/'overhead_cut_r36/audit_motion.py'
code=source.read_text()
for before,after in {'from motion import *':'from diagonal import *','from trajectory import classify':'from diagonal_measure import classify'}.items():
    assert code.count(before)==1
    code=code.replace(before,after)
assert code.count("result['overhead']")==3
code=code.replace("result['overhead']","result['diagonal']")
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
