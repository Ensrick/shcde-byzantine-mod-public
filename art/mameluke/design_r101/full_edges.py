"""Find true global open boundaries; do not confuse an anatomical filter edge."""
from pathlib import Path
import sys,json,bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r100'));import cuff_layers as c
c.open_source();arrays={};rows={};w,d=c.axis()
for key,name in [('hand',c.common.HAND),('bracer',c.ARMOR[1]),('suit',c.a.TORSO)]:
 ob=bpy.data.objects[name];attr=ob.data.attributes.new('R101_FULL_RAW_ID','INT','POINT');attr.data.foreach_set('value',np.arange(len(ob.data.vertices),dtype=np.int32));ob.data.update();bpy.context.view_layer.update()
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();world=np.array([list(e.matrix_world@v.co) for v in m.vertices]);raw=np.empty(len(world),np.int32);m.attributes['R101_FULL_RAW_ID'].data.foreach_get('value',raw)
 m.calc_loop_triangles();tri=np.array([list(p.vertices) for p in m.loop_triangles],np.int32)
 mapping={};points=[];vid={}
 for i in np.unique(tri):
  k=tuple(np.round(world[i],5))
  if k not in mapping:mapping[k]=len(points);points.append(world[i])
  vid[int(i)]=mapping[k]
 edges={}
 for p in m.polygons:
  v=list(p.vertices)
  for i,j in zip(v,v[1:]+v[:1]):
   edge=tuple(sorted([vid[i],vid[j]]))
   if edge[0]!=edge[1]:edges[edge]=edges.get(edge,0)+1
 boundary=[q for q,n in edges.items() if n==1];adj={}
 for i,j in boundary:adj.setdefault(i,set()).add(j);adj.setdefault(j,set()).add(i)
 remaining=set(adj);parts=[]
 while remaining:
  seed=remaining.pop();seen={seed};queue=[seed]
  while queue:
   i=queue.pop()
   for j in adj[i]-seen:seen.add(j);queue.append(j);remaining.discard(j)
  p=np.array(points)[sorted(seen)];t=(p-w)@d;radial=np.linalg.norm(p-w-t[:,None]*d,axis=1)
  parts.append({'vertices':sorted(seen),'degrees':sorted(set(len(adj[i]) for i in seen)),'count':len(seen),'axis_t_bounds':[float(t.min()),float(t.max())],'radial_bounds':[float(radial.min()),float(radial.max())],'bounds':[p.min(0).tolist(),p.max(0).tolist()]})
 arrays[key+'_world']=world;arrays[key+'_raw']=raw;arrays[key+'_tri']=tri;arrays[key+'_boundary']=np.array(boundary,np.int32);arrays[key+'_weldworld']=np.array(points);rows[key]={'object':name,'components':parts}
 e.to_mesh_clear();ob.data.attributes.remove(attr);ob.data.update()
np.savez_compressed(H/'full_edges.npz',**arrays)
(H/'full_edges.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
for key,row in rows.items():print('## Full edge loops',key,[(r['count'],r['degrees'],r['axis_t_bounds'],r['radial_bounds']) for r in row['components']],flush=True)
