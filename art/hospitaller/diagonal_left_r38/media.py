"""Unchanged native game-RGB compositor, explicit diagonal filename."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'foot_attacks_r27/media.py'
code=source.read_text()
before="f'overhead_{state}.gif'"
assert code.count(before)==1
code=code.replace(before,"f'diagonal_left_{state}.gif'")
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
