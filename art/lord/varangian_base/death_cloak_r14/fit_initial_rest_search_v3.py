"""Bounded3D patch-direction search, using actual whole-garment triangle tests.

Start from V1's clasp-clear rest. Find a small continuous mantle displacement;
original120 goals and lower cape exact, maximum3cm from original garment.
No solved/display animation correction, body changes or source scene saves.
"""
import bpy,json,sys,numpy as np,itertools,hashlib
from pathlib import Path
from mathutils.bvhtree import BVHTree
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)
data=np.load(out.parent/'rest_fit_v1/rest_fit.npz');q=data['positions'];original=data['original'];tri=data['triangles'];pins=set(data['pins'].tolist())
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth']
for ob in bpy.context.scene.objects:
    for m in ob.modifiers:
        if m.type=='CLOTH':m.show_viewport=False
bpy.context.scene.frame_set(120);bpy.context.view_layer.update()
bodies=[]
for ob in bpy.context.scene.objects:
    if ob.type!='MESH' or ob.hide_render or ob==cloth or 'Cloak' in ob.name or 'cloak' in ob.name or 'Cloth' in ob.name:continue
    _,t=gk.world_mesh(ob)
    if len(t):bodies.append((ob.name,gk.world_bvh(ob)))
def contacts(points):
    tree=BVHTree.FromPolygons(points.tolist(),tri.tolist(),all_triangles=True)
    return {name:pairs for name,body in bodies if (pairs:=tree.overlap(body))}
bad=contacts(q);seed={int(j) for name,pairs in bad.items() for i,k in pairs for j in tri[i]}
assert seed and not seed&pins
edges=[tuple(e.vertices) for e in cloth.data.edges];weights=np.zeros(len(q));weights[list(seed)]=1
for depth,value in [(1,.5),(2,.15)]:
    previous=set(np.flatnonzero(weights>0).tolist());added=set()
    for a,b in edges:
        if a in previous:added.add(b)
        if b in previous:added.add(a)
    for index in added-previous:
        if index not in pins and index<1491:weights[index]=value
directions=[np.array(d,dtype=float)/np.linalg.norm(d) for d in itertools.product([-1,0,1],repeat=3) if any(d)]
best=q.copy();best_bad=bad;history=[];success=False
for magnitude in [.001,.002,.003,.004,.006,.008,.010,.012,.016,.020,.024,.028]:
    for direction in directions:
        points=q+weights[:,None]*direction*magnitude
        maximum=float(np.linalg.norm(points-original,axis=1).max())
        if maximum>.03:continue
        found=contacts(points);score=sum(len(pairs) for pairs in found.values())
        history.append(dict(displacement=magnitude,direction=direction.tolist(),pairs=score,maximum_displacement_m=maximum))
        if score<sum(len(p) for p in best_bad.values()):best=points;best_bad=found
        if score==0:success=True;best=points;best_bad={};break
    print('## Bounded rest search',magnitude,'best pairs',sum(len(p) for p in best_bad.values()),flush=True)
    if success:break
assert np.array_equal(best[list(pins)],original[list(pins)]) and np.array_equal(best[1491:],original[1491:])
np.savez_compressed(out/'rest_fit.npz',positions=best,original=original,triangles=tri,pins=np.array(sorted(pins)))
(out/'rest_fit.json').write_text(json.dumps(dict(pass_raw_rest=success,remaining={n:len(p) for n,p in best_bad.items()},
    maximum_displacement_m=float(np.linalg.norm(best-original,axis=1).max()),anchors_and_lower_cape_exact=True,
    initial_pairs=sum(len(p) for p in bad.values()),searched=len(history),history=history,
    scope='Actual whole-garment raw triangle gate on bounded3D initial-rest changes only. No shell/self-contact or complete native animation certificate.'),indent=2))
print('## Rest search complete',success,{n:len(p) for n,p in best_bad.items()},flush=True)
