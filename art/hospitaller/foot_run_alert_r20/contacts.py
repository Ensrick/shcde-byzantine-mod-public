"""Actual native and displayed cloth surfaces, separated from body pose checks."""
from pathlib import Path

source=Path(__file__).resolve().parent.parent/'foot_walk_r19/contacts.py'
exec(compile(source.read_text(),str(source),'exec'),dict(__file__=str(source),__name__='r20_contacts'))
