"""Production polygon checker regression; no native geometry claim."""
import json
import numpy as np
from native_polygon_tessellation import polygon_triangles

p=[(0,1,2,3)]
first=np.array([[0,1,2],[0,2,3]])
second=np.array([[0,1,3],[1,2,3]])
assert not np.array_equal(first,second)  # Old exact-triangle assertion is RED.
assert polygon_triangles(p,first,[0,0])
assert polygon_triangles(p,second,[0,0])
negative={
 'missing_triangle':(p,first[:1],[0]),
 'changed_vertex':(p,np.array([[0,1,4],[0,4,3]]),[0,0]),
 'reversed_triangle':(p,np.array([[0,2,1],[0,2,3]]),[0,0]),
 'overlap_duplicate':(p,np.array([[0,1,2],[0,1,2]]),[0,0]),
 'changed_polygon_ID':(p,first,[0,1]),
 'changed_polygon_loop':([(0,1,3,2)],first,[0,0])}
for name,args in negative.items():
 try:polygon_triangles(*args)
 except RuntimeError:continue
 raise AssertionError('False polygon pass '+name)
print(json.dumps(dict(status='PASS production checker regression only',old_exact_triangle_gate='RED valid diagonal swap',new_valid_diagonals=2,negative_cases=list(negative),limitations='No actual native failed7.5 tessellation captured yet; full source/evaluated proofs required in new observer.'),indent=2))
