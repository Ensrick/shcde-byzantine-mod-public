"""Native RGB compositor with the fixed-grip trial's distinct action name."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'foot_attacks_r27/media.py'
code=source.read_text()
before='overhead_{state}.gif'
assert code.count(before)==1
code=code.replace(before,'fixed_grip_thrust_{state}.gif')
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
