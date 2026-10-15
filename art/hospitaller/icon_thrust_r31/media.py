"""Native production-material review of the straight-hand-path thrust."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'foot_attacks_r27/media.py'
code=source.read_text()
before='overhead_{state}.gif'
assert code.count(before)==1
code=code.replace(before,'straight_thrust_{state}.gif')
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
