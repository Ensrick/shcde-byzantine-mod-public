"""Reuse the unchanged saved native motion/equipment gate."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'foot_run_alert_r20/audit.py'
exec(compile(source.read_text(),str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
