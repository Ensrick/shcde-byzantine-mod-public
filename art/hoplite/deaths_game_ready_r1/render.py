"""Reuse exact production appearance/Cycles recipe with approved death sources."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
source=HERE.parent/'game_ready_r1/render.py'
exec(compile(source.read_text(),str(source),'exec'),globals())
