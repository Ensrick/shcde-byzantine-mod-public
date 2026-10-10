"""Actual reopened collision-quality-only comparison, not a solve verdict."""
from pathlib import Path
base=Path(__file__).with_name('audit_garment_mass_setup_v1.py');code=base.read_text()
edits=[('list(value) if p.is_array else value',"list(value) if getattr(p,'is_array',False) else value"),
 ('single_outward_v2/','refined_spring_v1/'),
 ("assert differences==dict(settings=['mass'],contact=[],effectors=[],colliders=[]),differences",
  "assert differences==dict(settings=[],contact=['collision_quality'],effectors=[],colliders=[]),differences\nassert A['contact']['collision_quality']==12 and B['contact']['collision_quality']==48\nassert A['settings']['pin_stiffness']==B['settings']['pin_stiffness']==50"),
 ("abs(B['settings']['mass']-.001)<1e-9","abs(B['settings']['mass']-.05)<1e-8"),
 ("'mass_setup_audit.json'","'contact_quality_setup_audit.json'"),
 ('Only mass changes.','Only contact collision_quality12->48 changes.'),
 ('baseline_vertex_mass_kg=',"baseline_contact_iterations=A['contact']['collision_quality'],candidate_contact_iterations=B['contact']['collision_quality'],baseline_vertex_mass_kg="),
 ('Saved mass-only setup verified','Saved contact-iteration-only setup verified')]
for old,new in edits:
    assert code.count(old)==1,old;code=code.replace(old,new)
exec(compile(code,str(base),'exec'),globals())
