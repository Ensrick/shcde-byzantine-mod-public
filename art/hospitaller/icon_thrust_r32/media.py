"""Native production RGB review of full-arm thrust extension."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'foot_attacks_r27/media.py'
code=source.read_text()
before='overhead_{state}.gif'
assert code.count(before)==1
code=code.replace(before,'extended_thrust_{state}.gif')
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
