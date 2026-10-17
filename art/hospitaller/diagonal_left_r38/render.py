"""Unchanged native Cycles six-angle review camera and lighting."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'whole_arm_overhead_r37/render.py'
exec(compile(source.read_text(),str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
