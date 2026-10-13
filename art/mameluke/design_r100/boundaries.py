from pathlib import Path
import json,sys,numpy as np,bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import cuff_layers as c
def loops(ob):
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
 try:
  v=np.array([list(e.matrix_world@q.co) for q in m.vertices]);edge_count={}
  for p in m.polygons:
   for edge in p.edge_keys:edge_count[edge]=edge_count.get(edge,0)+1
  edges=[edge for edge,n in edge_count.items() if n==1];adj={}
  for i,j in edges:adj.setdefault(i,set()).add(j);adj.setdefault(j,set()).add(i)
  components=[];remaining=set(adj)
  w,d=c.axis()
  while remaining:
   todo=[next(iter(remaining))];ids=set()
   while todo:
    i=todo.pop()
    if i in ids:continue
    ids.add(i);todo.extend(adj[i]-ids)
   remaining-=ids;pts=v[list(ids)];t=(pts-w)@d;rad=np.linalg.norm(pts-w-t[:,None]*d,axis=1)
   if np.min(np.linalg.norm(pts-w,axis=1))>.16:continue
   components.append({'ids':sorted(ids),'degree_two':all(len(adj[i])==2 for i in ids),'vertices':len(ids),'mean_distance_m':float(np.linalg.norm(pts-w,axis=1).mean()),'axial_range_m':[float(t.min()),float(t.max())],'radial_range_m':[float(rad.min()),float(rad.max())],'world_points':pts.tolist()})
  return components
 finally:e.to_mesh_clear()
if __name__=='__main__':
 S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));assert c.a.g.sha(S['scene'])==S['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene']);c.a.frame(1)
 result={n:loops(bpy.data.objects[n]) for n in [c.common.HAND]+c.ARMOR}
 (H/'boundary_inventory.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
 print(json.dumps({n:[{k:v for k,v in r.items() if k not in ['ids','world_points']} for r in rows] for n,rows in result.items()},indent=2),flush=True)
