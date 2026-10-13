"""Geometrically weld only for actual visible wrist-boundary identification."""
import numpy as np,bpy
import cuff_layers as c
def identify():
 ob=bpy.data.objects[c.common.HAND];e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
 try:
  v=np.array([list(e.matrix_world@q.co) for q in m.vertices]);keys=np.round(v/1e-5).astype(np.int64)
  _,first,canonical=np.unique(keys,axis=0,return_index=True,return_inverse=True);points=v[first];edge_count={}
  for p in m.polygons:
   ring=[int(canonical[i]) for i in p.vertices]
   for i,j in zip(ring,ring[1:]+ring[:1]):
    if i==j:continue
    edge=tuple(sorted((i,j)));edge_count[edge]=edge_count.get(edge,0)+1
  adj={}
  for (i,j),count in edge_count.items():
   if count==1:adj.setdefault(i,set()).add(j);adj.setdefault(j,set()).add(i)
  remaining=set(adj);candidates=[];w,d=c.axis()
  while remaining:
   todo=[next(iter(remaining))];ids=set()
   while todo:
    i=todo.pop()
    if i in ids:continue
    ids.add(i);todo.extend(adj[i]-ids)
   remaining-=ids
   pts=points[list(ids)];t=(pts-w)@d;distance=np.linalg.norm(pts-w,axis=1)
   if len(ids)<4 or not all(len(adj[i])==2 for i in ids) or t.mean()>=.01 or distance.mean()>.08:continue
   start=min(ids);order=[start];previous=None;current=start
   while True:
    next_id=next(j for j in sorted(adj[current]) if j!=previous)
    if next_id==start:break
    assert next_id not in order
    order.append(next_id);previous,current=current,next_id
   assert set(order)==ids
   candidates.append((float(distance.mean()),order))
  assert candidates,'No unique usable actual wrist boundary; preserve and stop'
  _,order=min(candidates,key=lambda x:x[0]);raw=[int(first[i]) for i in order]
  weights=[[(ob.vertex_groups[g.group].name,float(g.weight)) for g in m.vertices[i].groups] for i in raw]
  related=[p for p in m.polygons if any(i in raw for i in p.vertices)]
  p=min(related,key=lambda p:float(np.linalg.norm(v[list(p.vertices)].mean(0)-w)))
  uv=m.uv_layers.active.data[p.loop_start].uv[:]
  return {'evaluated_vertex_ids':raw,'points':v[raw].tolist(),'weights':weights,'palette_uv':uv,'material':ob.data.materials[p.material_index].name,'weld_tolerance_m':1e-5,'candidate_count':len(candidates),'selected_mean_distance_m':min(candidates)[0]}
 finally:e.to_mesh_clear()
