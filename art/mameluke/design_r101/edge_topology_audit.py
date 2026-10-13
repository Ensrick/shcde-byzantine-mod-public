from pathlib import Path
import sys,json,bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r100'));import cuff_layers as c
c.open_source();z=np.load(H/'surface_inventory.npz');rows={}
for key,name in [('hand',c.common.HAND),('bracer',c.ARMOR[1])]:
 ob=bpy.data.objects[name];e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();world=np.array([list(e.matrix_world@v.co) for v in m.vertices]);keys=[tuple(np.round(p,5)) for p in world];edges={}
 for p in m.polygons:
  points=list(p.vertices)
  for i,j in zip(points,points[1:]+points[:1]):
   edge=tuple(sorted([keys[i],keys[j]]))
   if edge[0]!=edge[1]:edges[edge]=edges.get(edge,0)+1
 e.to_mesh_clear()
 sampled=z[key+'_weldworld'];actual=z[key+'_boundary'];counts=[]
 for i,j in actual:
  edge=tuple(sorted([tuple(np.round(sampled[i],5)),tuple(np.round(sampled[j],5))]));counts.append(edges.get(edge,0))
 rows[key]={'local_boundary_edges':len(counts),'true_global_boundary_edges':sum(n==1 for n in counts),'artificial_selection_edges':sum(n!=1 for n in counts),'global_face_counts':counts}
(H/'edge_topology_audit.json').write_text(json.dumps(rows,indent=2),encoding='utf-8');print(json.dumps({k:{n:v for n,v in r.items() if n!='global_face_counts'} for k,r in rows.items()}),flush=True)
