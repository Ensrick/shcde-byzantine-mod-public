"""Bound containment to the actual closed mesh and weld coincident UV seams."""
import importlib.util
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r20_surface_validator',HERE.parent/'posture_r19/validate.py')
v=importlib.util.module_from_spec(sp);sp.loader.exec_module(v)
old_closed=v.closed_volume;old_inside=v.inside;bounds={}
def closed(co,tr):
    # Geometry-only copy for containment. Render/crossing meshes stay untouched.
    points=[];index={};remap={}
    for i,p in enumerate(co):
        key=tuple(round(x,6) for x in p)
        if key not in index:index[key]=len(points);points.append(p.copy())
        remap[i]=index[key]
    faces=[tuple(remap[i] for i in t) for t in tr]
    faces=[t for t in faces if len(set(t))==3]
    tree,receipt=old_closed(points,faces)
    if tree is None:
        tree,receipt=old_closed(co,tr)
        receipt['coincident_seam_weld']='Could not form unique boundary; native topology used'
    else:receipt['coincident_seam_weld']={'tolerance_m':.000001,'before_vertices':len(co),'after_vertices':len(points)}
    used={i for t in tr for i in t}
    lo=Vector(tuple(min(co[i][a] for i in used) for a in range(3)))
    hi=Vector(tuple(max(co[i][a] for i in used) for a in range(3)))
    if tree:bounds[id(tree)]=(lo,hi)
    receipt['actual_surface_bounds_m']=[list(lo),list(hi)]
    return tree,receipt
def inside(tree,p):
    lo,hi=bounds[id(tree)]
    if any(p[a]<lo[a]-.000001 or p[a]>hi[a]+.000001 for a in range(3)):return False
    return old_inside(tree,p)
v.closed_volume=closed;v.inside=inside
