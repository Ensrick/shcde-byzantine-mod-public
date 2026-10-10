"""Same refined complete target/design gate; expected lighter vertex mass."""
from pathlib import Path
base=Path(__file__).with_name('audit_refined_targets_v1.py');code=base.read_text()
old='abs(cl.settings.mass-.05)<1e-8';assert code.count(old)==1
code=code.replace(old,'abs(cl.settings.mass-.001)<1e-9')
exec(compile(code,str(base),'exec'),globals())
