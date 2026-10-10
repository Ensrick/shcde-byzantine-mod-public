"""Preserve all deform groups explicitly across the generated mesh replacement."""
from pathlib import Path
base=Path(__file__).with_name('triangulate_cloth_input_v1.py');code=base.read_text()
old="assert len(weights)==43 and all(w==1 for w in weights.values())"
new=old+"\n    group_name=group.name\n    all_groups={g.name:{v.index:x.weight for v in old.vertices for x in v.groups if x.group==g.index} for g in cloth.vertex_groups}"
assert code.count(old)==1;code=code.replace(old,new)
old="old.use_fake_user=True;cloth.data=mesh"
new=old+"\n    cloth.vertex_groups.clear()\n    for name,values in all_groups.items():\n        restored=cloth.vertex_groups.new(name=name)\n        for weight in set(values.values()):restored.add([i for i,w in values.items() if w==weight],weight,'REPLACE')\n    group=cloth.vertex_groups[group_name]\n    cl.settings.vertex_group_mass=group_name"
assert code.count(old)==1;code=code.replace(old,new)
old='assert weights==actual_weights'
assert code.count(old)==1
code=code.replace(old,"assert weights==actual_weights,dict(expected=weights,actual=actual_weights,groups=[(g.name,g.index) for g in cloth.vertex_groups])")
exec(compile(code,str(base),'exec'),globals())
