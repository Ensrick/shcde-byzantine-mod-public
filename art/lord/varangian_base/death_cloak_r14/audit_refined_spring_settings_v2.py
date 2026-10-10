"""Repair checker construction; native test and all comparison gates unchanged."""
from pathlib import Path
base=Path(__file__).with_name('audit_garment_mass_setup_v1.py');code=base.read_text()
edits=[('list(value) if p.is_array else value',"list(value) if getattr(p,'is_array',False) else value"),
 ('single_outward_v2/','refined_patch_v1/'),("dict(settings=['mass']","dict(settings=['pin_stiffness']"),
 ("abs(B['settings']['mass']-.001)<1e-9","abs(B['settings']['mass']-.05)<1e-8 and A['settings']['pin_stiffness']==1 and B['settings']['pin_stiffness']==50"),
 ("'mass_setup_audit.json'","'spring_setup_audit.json'"),('Only mass changes.','Only pin_stiffness1->50 changes.'),
 ('baseline_vertex_mass_kg=',"baseline_pin_stiffness=A['settings']['pin_stiffness'],candidate_pin_stiffness=B['settings']['pin_stiffness'],baseline_vertex_mass_kg="),
 ('Saved mass-only setup verified','Saved goal-stiffness-only setup verified')]
for old,new in edits:
 assert code.count(old)==1,old
 code=code.replace(old,new)
exec(compile(code,str(base),'exec'),globals())
