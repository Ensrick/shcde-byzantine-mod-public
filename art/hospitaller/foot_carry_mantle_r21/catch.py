"""Every published phase tested against actual cloak and attached gear."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'foot_run_alert_r20/catch.py'
code=source.read_text().replace('R20','R21').replace('r20_','r21_')
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='r21_native_catch'))
