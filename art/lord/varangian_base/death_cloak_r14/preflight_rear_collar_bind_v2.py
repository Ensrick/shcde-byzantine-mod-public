"""Keep failed V1; ignore only empty evaluated triangle sets in proximity audit."""
from pathlib import Path
parent=Path(__file__).with_name('preflight_rear_collar_bind_v1.py')
code=parent.read_text()
old="trees=[(o.name,gk.world_bvh(o)) for o in protected if len(o.data.vertices)]"
new="""trees=[]
    for o in protected:
        _,triangles=gk.world_mesh(o)
        if len(triangles):trees.append((o.name,gk.world_bvh(o)))
    assert len(trees)>=20"""
assert code.count(old)==1;code=code.replace(old,new)
exec(compile(code,str(parent),'exec'),globals())
