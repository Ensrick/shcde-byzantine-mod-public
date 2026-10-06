"""Small Blender fixtures: crossings, empty selectors and fixed-length reach."""
import sys
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import fit

a=[Vector(p) for p in ((-1,-1,0),(1,-1,0),(0,1,0))]
b=[Vector(p) for p in ((0,-.5,-1),(0,-.5,1),(0,.5,0))]
assert fit.crossings(a,[(0,1,2)],b,[(0,1,2)])==[(0,0)]
assert not fit.crossings(a,[(0,1,2)],[v+Vector((0,0,3)) for v in b],[(0,1,2)])
try:
    fit.tree([],[])
    raise RuntimeError('Empty selector was accepted')
except AssertionError:
    pass
try:
    fit.elbow_circle(Vector(),Vector((3,0,0)),1,1,Vector((0,1,0)))
    raise RuntimeError('Impossible limb reach was accepted')
except AssertionError:
    pass
p=fit.elbow_circle(Vector(),Vector((1,0,0)),1,1,Vector((0,-1,0)))
assert abs(p.length-1)<1e-6 and abs((p-Vector((1,0,0))).length-1)<1e-6
print('PASS: crossing, disjoint, empty-selector rejection, unreachable-target rejection, fixed lengths')
