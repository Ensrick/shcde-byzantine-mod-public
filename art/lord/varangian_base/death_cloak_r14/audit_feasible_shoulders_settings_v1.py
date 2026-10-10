"""Only selected pin-group membership/weights differ from the frozen spring setup."""
from pathlib import Path
base=Path(__file__).with_name('audit_garment_mass_setup_v1.py');code=base.read_text()
edits=[('list(value) if p.is_array else value',"list(value) if getattr(p,'is_array',False) else value"),
 ('single_outward_v2/','refined_spring_v1/'),
 ("return dict(settings=properties(cl.settings)","group=cloth.vertex_groups[cl.settings.vertex_group_mass];weights={v.index:g.weight for v in cloth.data.vertices for g in v.groups if g.group==group.index and g.weight>0}\n    return dict(weights=weights,settings=properties(cl.settings)"),
 ("assert differences==dict(settings=['mass'],contact=[],effectors=[],colliders=[]),differences",
  "assert differences==dict(settings=[],contact=[],effectors=[],colliders=[]),differences\nassert len(A['weights'])==120 and len(B['weights'])==43 and set(B['weights'])<set(A['weights'])\nassert all(abs(w-.999)<1e-7 for w in A['weights'].values()) and all(w==1 for w in B['weights'].values())"),
 ("abs(B['settings']['mass']-.001)<1e-9","abs(B['settings']['mass']-.05)<1e-8"),
 ("'mass_setup_audit.json'","'feasible_support_setup_audit.json'"),
 ("Only mass changes.","Only pin-group membership/weights120 elastic to43 fixed change. All settings remain exact."),
 ("baseline_vertex_mass_kg=","baseline_supports=A['weights'],candidate_supports=B['weights'],baseline_vertex_mass_kg="),
 ("Saved mass-only setup verified","Saved attachment-selection-only setup verified")]
for old,new in edits:
    assert code.count(old)==1,old;code=code.replace(old,new)
exec(compile(code,str(base),'exec'),globals())
