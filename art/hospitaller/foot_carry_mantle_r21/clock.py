"""Exact absolute native key clock for new R21 garment copies."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'foot_walk_r19/clock.py'
code=source.read_text().replace('R19','R21').replace('r19_','r21_')
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='r21_native_clock'))
