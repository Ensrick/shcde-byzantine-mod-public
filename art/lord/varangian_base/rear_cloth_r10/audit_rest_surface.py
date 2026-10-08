"""Read-only initial rebuilt surface intersections, normals and near vertices."""
import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
data=np.load(Path(sys.argv[-2])/'rest_pattern.npz');v=data['positions'];faces=data['faces']
tri=np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]]]);tree=BVHTree.FromPolygons(v.tolist(),tri.tolist(),all_triangles=True)
pairs=sorted({tuple(sorted((a,b))) for a,b in tree.overlap(tree) if a!=b and not (set(tri[a])&set(tri[b]))})
norm=np.cross(v[tri[:,1]]-v[tri[:,0]],v[tri[:,2]]-v[tri[:,0]]);areas=np.linalg.norm(norm,axis=1)/2
adj={};edges=set()
for fi,face in enumerate(faces):
 for a,b in zip(face,np.roll(face,-1)):
  edge=tuple(sorted((int(a),int(b))));edges.add(edge);adj.setdefault(edge,[]).append(fi)
neighbors={i:{i} for i in range(len(v))}
for a,b in edges:neighbors[a].add(b);neighbors[b].add(a)
near=[]
for a in range(len(v)):
 d=np.linalg.norm(v[a+1:]-v[a],axis=1)
 for j in np.where(d<.004)[0]:
  b=a+1+int(j)
  if b not in neighbors[a]:near.append(dict(a=a,b=b,distance_m=float(d[j])))
cape=bpy.data.objects['Lord_R10_Native_Free_Cloak'];cl=next(m for m in cape.modifiers if m.type=='CLOTH');cl.show_viewport=False
field_collection=cl.settings.effector_weights.collection
result=dict(nonadjacent_rest_triangle_crossings=pairs,minimum_triangle_area_m2=float(areas.min()),non_neighbor_vertex_pairs_under4mm=near,effector_members=[o.name for o in field_collection.all_objects],gravity=bpy.context.scene.gravity[:],collision_members=[o.name for o in cl.collision_settings.collection.all_objects],scope='Actual rest surface input audit only; contacts of adjacent triangles are not assessed')
Path(sys.argv[-1]).write_text(json.dumps(result,indent=2));print('## Rest input audit',len(pairs),'crossings',len(near),'close pairs','wind members',result['effector_members'],flush=True)
