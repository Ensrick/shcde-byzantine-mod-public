"""Reopened quality-only regression against the failed elastic-goal setup."""
from pathlib import Path
base=Path(__file__).with_name('audit_garment_mass_setup_v1.py')
code=base.read_text()
edits=[('single_outward_v2/Lord_Death_Unified_NATIVE_SETUP.blend','soft_goals_v1/Lord_Death_Unified_NATIVE_SETUP.blend'),
 ('list(value) if p.is_array else value',"list(value) if getattr(p,'is_array',False) else value"),
 ("dict(settings=['mass'],contact=[],effectors=[],colliders=[])","dict(settings=['quality'],contact=[],effectors=[],colliders=[])"),
 ("assert abs(A['settings']['mass']-.05)<1e-8 and abs(B['settings']['mass']-.001)<1e-9", "assert A['settings']['quality']==24 and B['settings']['quality']==48 and A['settings']['mass']==B['settings']['mass']"),
 ('Only mass changes.','Only quality changes.'),('mass_setup_audit.json','resolution_setup_audit.json'),
 ('Saved mass-only setup verified','Saved elastic-goal quality-only setup verified'),
 ('targets=np.array',"group=cloth.vertex_groups[cl.settings.vertex_group_mass];weights={v.index:g.weight for v in cloth.data.vertices for g in v.groups if g.group==group.index and g.weight>0};assert len(weights)==120 and all(abs(w-.999)<1e-7 for w in weights.values())\n    targets=np.array")]
for old,new in edits:
 assert code.count(old)==1,old
 code=code.replace(old,new)
exec(compile(code,str(base),'exec'),globals())
