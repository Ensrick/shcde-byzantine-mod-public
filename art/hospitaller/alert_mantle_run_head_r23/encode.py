"""Retain the installed native encode, probe and complete RGB decode route."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'alert_closeup_r22/encode.py'
code=source.read_text().replace('r22_native_encoder','r23_native_encoder').replace('R22 decode inspection','R23 decode inspection')
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='r23_native_encoder'))
