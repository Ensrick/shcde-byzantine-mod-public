"""Saved real-scene regression: only two private outer margins change."""
from pathlib import Path
base=Path(__file__).with_name('audit_garment_mass_setup_v1.py')
code=base.read_text()
edits=[('single_outward_v2/Lord_Death_Unified_NATIVE_SETUP.blend','soft_resolution_v1/Lord_Death_Unified_NATIVE_SETUP.blend'),
 ('list(value) if p.is_array else value',"list(value) if getattr(p,'is_array',False) else value"),
 ("assert differences==dict(settings=['mass'],contact=[],effectors=[],colliders=[]),differences",
  "wanted=['R14 unified collision CC0_Head_Only','R14 unified collision Lord_Helmet_Cylinder.001'];assert not differences['settings'] and not differences['contact'] and not differences['effectors'] and set(differences['colliders'])==set(wanted),differences\nfor name in wanted:\n assert [p for p in A['colliders'][name] if A['colliders'][name][p]!=B['colliders'][name][p]]==['thickness_outer']\n assert abs(A['colliders'][name]['thickness_outer']-.002)<1e-8 and abs(B['colliders'][name]['thickness_outer']-.003)<1e-8"),
 ("assert abs(A['settings']['mass']-.05)<1e-8 and abs(B['settings']['mass']-.001)<1e-9", "assert A['settings']['quality']==B['settings']['quality']==48 and A['settings']['mass']==B['settings']['mass']"),
 ('Only mass changes.','Only head and helmet private outer margins2 to3mm change.'),
 ('mass_setup_audit.json','head_margin_setup_audit.json'),('Saved mass-only setup verified','Saved two private head-margin changes verified'),
 ('targets=np.array',"group=cloth.vertex_groups[cl.settings.vertex_group_mass];weights={v.index:g.weight for v in cloth.data.vertices for g in v.groups if g.group==group.index and g.weight>0};assert len(weights)==120 and all(abs(w-.999)<1e-7 for w in weights.values())\n    targets=np.array")]
for old,new in edits:
 assert code.count(old)==1,old
 code=code.replace(old,new)
exec(compile(code,str(base),'exec'),globals())
