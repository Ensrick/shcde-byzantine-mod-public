"""Existing full equipped gait checks, applied to this exact saved correction."""
from pathlib import Path

source=Path(__file__).resolve().parent.parent/'foot_walk_r18/audit.py'
code=source.read_text().replace('R18 EQUIPPED PHASE','R19 EQUIPPED PHASE').replace('R18 BODY/FLOOR','R19 BODY/FLOOR')
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
