"""Saved quality-only regression using the corrected real-scene RNA inspector."""
from pathlib import Path
base=Path(__file__).with_name('audit_garment_mass_setup_v1.py')
code=base.read_text()
edits=[('list(value) if p.is_array else value',"list(value) if getattr(p,'is_array',False) else value"),
       ("dict(settings=['mass'],contact=[],effectors=[],colliders=[])","dict(settings=['quality'],contact=[],effectors=[],colliders=[])"),
       ("assert abs(A['settings']['mass']-.05)<1e-8 and abs(B['settings']['mass']-.001)<1e-9", "assert A['settings']['quality']==24 and B['settings']['quality']==96 and A['settings']['mass']==B['settings']['mass']"),
       ('Only mass changes.','Only quality changes.'),('mass_setup_audit.json','resolution_setup_audit.json'),
       ('Saved mass-only setup verified','Saved quality-only setup verified')]
for old,new in edits:
    assert code.count(old)==1,old
    code=code.replace(old,new)
exec(compile(code,str(base),'exec'),globals())
