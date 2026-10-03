"""Read-only saddle/body armor bounds and gap-region identification."""
from pathlib import Path
import bpy,numpy as np,json,hashlib
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/saddle_gap_r5'
items={}
for name in ('BR_Tack','Cataphract_R3_Full_Croup_Flanks_Tail_Split','Kenchoo_Body_CC0_Gaits_PROOF'):
 ob=bpy.data.objects[name];q=np.array([list(v.co) for v in ob.data.vertices]);cs=np.array([list(p.center) for p in ob.data.polygons])
 items[name]={'vertices':len(q),'faces':len(cs),'local_bounds':[q.min(0).tolist(),q.max(0).tolist()],
  'object_transform':list(map(list,ob.matrix_world)),'modifiers':[(m.name,m.type) for m in ob.modifiers]}
 if name=='BR_Tack':
  # Connected components distinguish saddle/blanket from stirrups and girths.
  adj=[set() for x in q]
  for e in ob.data.edges:
   a,b=e.vertices;adj[a].add(b);adj[b].add(a)
  seen=set();pieces=[]
  for v in range(len(q)):
   if v in seen:continue
   seen.add(v);stack=[v];ids=[]
   while stack:
    x=stack.pop();ids.append(x)
    for n in adj[x]-seen:seen.add(n);stack.append(n)
   pts=q[ids];pieces.append({'vertices':len(ids),'bounds':[pts.min(0).tolist(),pts.max(0).tolist()]})
  items[name]['components']=pieces
 if name=='Cataphract_R3_Full_Croup_Flanks_Tail_Split':
  items[name]['saddle_band_faces']=int(sum((cs[:,1]>-.38)&(cs[:,1]<.18)))
  items[name]['faces_fore']=int(sum(cs[:,1]<=-.38));items[name]['faces_hind']=int(sum(cs[:,1]>=.18))
report={'scene':bpy.data.filepath,'sha256':hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),'objects':items}
(OUT/'probe.json').write_text(json.dumps(report,indent=2))
print('## saddle anatomy',json.dumps(items),flush=True)
