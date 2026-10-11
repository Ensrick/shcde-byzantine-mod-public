"""Exact native absolute-key time for these separately baked garments."""
from pathlib import Path

source=Path(__file__).resolve().parent.parent/'foot_walk_r19/clock.py'
code=source.read_text().replace('R19','R20').replace('r19_','r20_')
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='r20_native_clock'))
