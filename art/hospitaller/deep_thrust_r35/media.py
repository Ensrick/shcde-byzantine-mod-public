"""Reuse native RGB team finishing and the six-view action compositor."""
from pathlib import Path

source=Path(__file__).resolve().parent.parent/'body_thrust_r34/media.py'
exec(compile(source.read_text(),str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
