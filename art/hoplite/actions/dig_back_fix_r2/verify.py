"""Fresh-open original geometry/body preservation and R2 prop-bank verification."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'dig_back_fix_r1/verify.py'
code=source.read_text().replace("act.name=='SharedHuman_Dig_R1_Phases'", "act.name=='SharedHuman_Dig_R2_Phases'")
code=code.replace("(HERE/'baseline_probe.json')", "(HERE.parent/'dig_back_fix_r1/baseline_probe.json')")
code=code.replace("sha(HERE.parent/'b4_dig/dig.json')", "sha(HERE.parent/'dig_back_fix_r1/dig.json')").replace('build checked shield/body','fit checked shield/body')
# Body bank remains exactly R1: this task changes only shield placement.
exec(compile(code,str(source),'exec'))
