"""Actual absolute-key timestamps, scoped to the new R19 garment tracks."""
from pathlib import Path

source=Path(__file__).resolve().parent.parent/'combat_ready_slash_r17/repair_cloth_clock.py'
code=source.read_text()
assert code.count('Foot R17 | exact absolute ')==1
code=code.replace('Foot R17 | exact absolute ','Foot R19 | exact absolute ')
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='r19_native_clock'))
