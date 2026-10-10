"""Real saved stiffness-only regression versus the frozen refined construction."""
from pathlib import Path
base=Path(__file__).with_name('audit_garment_mass_setup_v2.py');code=base.read_text()
old='code=base.read_text()';assert code.count(old)==1
code=code.replace(old,"""code=base.read_text().replace('single_outward_v2/','refined_patch_v1/')
code=code.replace("dict(settings=['mass']", "dict(settings=['pin_stiffness']")
code=code.replace("abs(B['settings']['mass']-.001)<1e-9", "abs(B['settings']['mass']-.05)<1e-8 and A['settings']['pin_stiffness']==1 and B['settings']['pin_stiffness']==50")
code=code.replace("'mass_setup_audit.json'", "'spring_setup_audit.json'")
code=code.replace('Only mass changes.', 'Only pin_stiffness1->50 changes.')
""")
exec(compile(code,str(base),'exec'),globals())
