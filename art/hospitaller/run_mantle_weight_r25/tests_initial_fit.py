"""Native geometry regressions for the fitter; not an animation-quality test."""
import sys
from pathlib import Path

from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from initial_fit import components, correction, face_separation

points = [Vector((x,y,z)) for x,y,z in ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
                                     (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1))]
faces = [(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),
         (1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]
tree = BVHTree.FromPolygons(points, faces, all_triangles=True)
closed = components(points, faces)
delta, contained = correction(Vector(), tree, closed, .007)
assert contained and delta.length > .0099, 'Deep point beyond0.25 must not pass clear'
delta, contained = correction(Vector((3,0,0)), tree, closed, .007)
assert not contained and delta.length == 0
plane = [Vector((-1,-1,0)), Vector((1,-1,0)), Vector((0,1,0))]
thin = [Vector((.3,-.2,-.002)), Vector((.3,-.2,.002)), Vector((.31,-.2,.002))]
delta = face_separation(plane, (0,1,2), thin, {0,1,2}, .007)
assert 0 < delta.z <= .01 and delta.x == delta.y == 0
print('R25 INITIAL FIT REGRESSIONS PASS deep containment, outside AABB, thin face separation', flush=True)
