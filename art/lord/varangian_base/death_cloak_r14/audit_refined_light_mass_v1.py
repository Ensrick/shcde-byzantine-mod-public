"""Real saved mass-only regression against the frozen refined construction."""
from pathlib import Path
base=Path(__file__).with_name('audit_garment_mass_setup_v2.py');code=base.read_text()
old='code=base.read_text()';assert code.count(old)==1
code=code.replace(old,"code=base.read_text().replace('single_outward_v2/','refined_patch_v1/')")
exec(compile(code,str(base),'exec'),globals())
