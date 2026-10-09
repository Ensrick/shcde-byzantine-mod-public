"""Read-only actual-target clearance of the independently checked head core."""
import json,sys,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
folder=Path(sys.argv[-1]);source=np.load(folder/'source_cloud.npz');core=np.load(folder/'core_geometry.npz')
v=core['vertices'];faces=core['faces'];planes=core['planes'];pins=source['pins'];bad=[];minimum=1e9
extent=None
for step in range(649):
    matrix=source['matrices'][step]
    world=(matrix@np.column_stack([v,np.ones(len(v))]).T).T[:,:3]
    if step==0:extent=np.ptp(world,axis=0).tolist();assert max(extent)<.45
    tree=BVHTree.FromPolygons(world.tolist(),faces.tolist(),all_triangles=True)
    targets=source['targets'][step]
    local=(np.linalg.inv(matrix)@np.column_stack([targets,np.ones(len(targets))]).T).T[:,:3]
    inside=(local@planes[:,:3].T+planes[:,3]).max(1)<=1e-7
    for j,index in enumerate(pins):
        distance=float(tree.find_nearest(Vector(targets[j]))[3]);minimum=min(minimum,distance)
        if distance<.005 or inside[j]:bad.append(dict(frame=120+step/2,index=int(index),distance=distance,inside=bool(inside[j])))
    if step%100==0:print('## QHull target audit',step,649,'unsafe',len(bad),flush=True)
receipt=dict(samples=649,pins=len(pins),minimum_target_distance_m=minimum,initial_world_extent_m=extent,
    pass_targets=not bad,unsafe=bad,geometry_sha256=hashlib.sha256((folder/'core_geometry.npz').read_bytes()).hexdigest(),
    scope='Actual120 target points versus independently convex/closed head envelope at649 times;5mm margin. Read-only, no scene mutation, not a cloth simulation pass.')
(folder/'target_audit.json').write_text(json.dumps(receipt,indent=2))
print('## QHull targets complete',not bad,'unsafe',len(bad),'minimum',minimum,flush=True)
