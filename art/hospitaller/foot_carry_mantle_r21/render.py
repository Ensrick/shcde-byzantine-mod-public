"""Existing unit lighting and six fixed ON/OFF proof views."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'foot_walk_r18/render.py'
exec(compile(source.read_text(),str(source),'exec'),dict(__file__=str(source),__name__='r21_native_renderer'))
