"""Reuse the native RGB six-view compositor; do not repaint the model."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'icon_thrust_r33/media.py'
code=source.read_text()
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
