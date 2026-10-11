"""Reopened unfiltered cache, clock, resolution and disabled-physics tests."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'foot_run_alert_r20/verify.py'
exec(compile(source.read_text(),str(source),'exec'),dict(__file__=str(source),__name__='r21_native_verify'))
