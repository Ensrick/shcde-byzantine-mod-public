"""Native negatives and protected actual R37 source channels/feet equality."""
import sys
from pathlib import Path
LOCAL=Path(__file__).resolve().parent
sys.path.insert(0,str(LOCAL))
source=LOCAL.parent/'overhead_cut_r36/audit_protection.py'
code=source.read_text()
before='from motion import SOURCE,SOURCE_SHA'
assert code.count(before)==1
code=code.replace(before,'from diagonal import SOURCE,SOURCE_SHA')
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
