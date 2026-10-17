"""One-eighth-frame original native guard, scoped to the new diagonal."""
import sys
from pathlib import Path
LOCAL=Path(__file__).resolve().parent
sys.path.insert(0,str(LOCAL))
source=LOCAL.parent/'whole_arm_overhead_r37/audit_dense.py'
code=source.read_text()
before='from arm_drive import *'
assert code.count(before)==1
code=code.replace(before,'from diagonal import *')
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
