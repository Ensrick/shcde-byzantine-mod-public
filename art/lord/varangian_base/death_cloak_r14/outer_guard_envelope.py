"""Extract a source-covering outer helmet envelope, preserving its exact surface.

Reject ambiguous or incomplete coverage. This edits only a private collider.
"""
import bpy,bmesh,json,numpy as np
from mathutils.bvhtree import BVHTree
def winding_samples(points,vertices,triangles):
 p=vertices[triangles];values=[]
 for start in range(0,len(points),32):
  a,b,c=(p[None,:,:,:]-points[start:start+32,None,None,:]).transpose(2,0,1,3)
  la,lb,lc=[np.linalg.norm(x,axis=2) for x in (a,b,c)]
  det=np.einsum('ijk,ijk->ij',a,np.cross(b,c));den=la*lb*lc+np.einsum('ijk,ijk->ij',a,b)*lc+np.einsum('ijk,ijk->ij',b,c)*la+np.einsum('ijk,ijk->ij',c,a)*lb
  values.extend((2*np.arctan2(det,den)).sum(1)/(4*np.pi))
 return np.array(values)
def keep_outer_guard(proxy,source,gk):
 v,t=gk.world_mesh(proxy);source_v,source_t=gk.world_mesh(source)
 samples=np.concatenate([source_v,source_v[source_t].mean(1)])
 neighbors=[set() for _ in v]
 for face in t:
  for a in face:neighbors[int(a)].update(int(b) for b in face)
 remaining=set(range(len(v)));components=[]
 while remaining:
  first=next(iter(remaining));ids={first};front=[first];remaining.remove(first)
  while front:
   for j in neighbors[front.pop()]:
    if j in remaining:remaining.remove(j);ids.add(j);front.append(j)
  components.append(sorted(ids))
 assert len(components)==2 and len(v)==len(proxy.data.vertices)
 candidates=[]
 for ids in components:
  faces=np.array([face for face in t if int(face[0]) in set(ids)])
  p=v[faces];volume=float(np.einsum('ij,ij->i',p[:,0],np.cross(p[:,1],p[:,2])).sum()/6)
  if volume>0 and np.all(winding_samples(samples,v,faces)>.5):candidates.append((volume,ids,faces))
 assert len(candidates)==1,'No unique rendered-source-covering component'
 volume,ids,faces=candidates[0];removed=sorted(set(range(len(v)))-set(ids))
 inner_faces=np.array([face for face in t if int(face[0]) in set(removed)])
 assert not BVHTree.FromPolygons(v.tolist(),faces.tolist(),all_triangles=True).overlap(BVHTree.FromPolygons(v.tolist(),inner_faces.tolist(),all_triangles=True))
 assert np.all(winding_samples(v[removed],v,faces)>.5),'Removed component is not wholly nested'
 local=np.array([tuple(proxy.data.vertices[i].co) for i in ids]);mapping={j:i for i,j in enumerate(ids)}
 new_faces=np.array([[mapping[int(j)] for j in face] for face in faces])
 mesh=bpy.data.meshes.new('R14 single source-covering helmet envelope');mesh.from_pydata(local.tolist(),[],new_faces.tolist());mesh.update()
 bm=bmesh.new();bm.from_mesh(mesh);assert all(len(e.link_faces)==2 for e in bm.edges);bm.free()
 proxy.data.use_fake_user=True;proxy.data=mesh
 new_v,new_t=gk.world_mesh(proxy);assert np.array_equal(new_v,v[ids]) and np.all(winding_samples(samples,new_v,new_t)>.5)
 return dict(vertices=len(ids),faces=len(faces),removed_nested_vertices=len(removed),rendered_source_samples=len(samples),all_source_samples_covered=True,
             removed_component_contained=True,source_surface_unchanged=True,world_volume_m3=volume,
             scope='Unique positive closed component covers every rendered source vertex/face centroid; removed connected surface has no crossings and every vertex inside retained component. Exact retained surface, no expansion. Finite coverage samples, not arbitrary continuous face proof.')
