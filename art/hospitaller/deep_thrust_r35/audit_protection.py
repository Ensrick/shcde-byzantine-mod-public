"""Reuse saved native control/foot comparison on the explicitly retimed donor clock."""
from pathlib import Path

source=Path(__file__).resolve().parent.parent/'body_thrust_r34/audit_protection.py'
exec(compile(source.read_text(),str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
