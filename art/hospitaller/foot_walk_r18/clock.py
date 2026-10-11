"""Reuse exact absolute-key playback repair, naming only the new walk tracks."""
from pathlib import Path

source=Path(__file__).resolve().parent.parent/'combat_ready_slash_r17/repair_cloth_clock.py'
code=source.read_text()
assert code.count('Foot R17 | exact absolute ')==1
code=code.replace('Foot R17 | exact absolute ','Foot R18 | exact absolute ')
namespace=dict(__file__=str(source),__name__='r18_native_clock')
exec(compile(code,str(source),'exec'),namespace)
