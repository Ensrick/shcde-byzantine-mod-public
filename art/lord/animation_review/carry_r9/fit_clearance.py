"""Tighten the right elbow's outward clearance; keep all native joint bounds."""
from pathlib import Path
import json,sys,hashlib
F=Path(__file__).resolve();ROOT=F.parent;HERE=ROOT/'body_clear'
HERE.mkdir(exist_ok=True)
cal=json.loads((ROOT/'translation/channel_calibration.json').read_text())
cal['option']['note']='lower carry; additionally require right elbow at least 85mm outside shoulder for bracer clearance'
cal['scripts_sha256'][str(F)]=hashlib.sha256(F.read_bytes()).hexdigest()
(HERE/'channel_calibration.json').write_text(json.dumps(cal,indent=2))
source=ROOT.parent/'fists_r8/fit_alignment.py';code=source.read_text()
code=code.replace("HERE=Path(__file__).resolve().parent/'aligned'",'HERE=F.parent/\'body_clear\'')
code=code.replace("(HERE.parent.parent/'arm_foundation_r7/fit.py')", "(F.parent.parent/'arm_foundation_r7/fit.py')")
needle=" ns={'__file__':str(Path(__file__)),'HERE':HERE,'SIDE':side}"
assert code.count(needle)==1
code=code.replace(needle," if side=='r':code=code.replace('max(0,.028-out)','max(0,.085-out)')\n"+needle)
exec(compile(code,str(source),'exec'))
