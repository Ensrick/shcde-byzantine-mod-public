"""Read-only active mantle boundary diagnosis, no authored pose or save."""
import bpy,sys,json,numpy as np
from pathlib import Path
from collections import Counter,defaultdict
sys.path.insert(0,str(Path(__file__).parent.parents[2]/'tools'))
import gear_kit as gk
sc=bpy.context.scene;sc.frame_set(sc.frame_start)
ob=bpy.data.objects['R2 physical cloak | Shoulder wrap']
for m in ob.modifiers:
 if m.type=='SOLIDIFY':m.show_viewport=False
bpy.context.view_layer.update();v,t=gk.world_mesh(ob)
edges=Counter(tuple(sorted((int(f[i]),int(f[(i+1)%len(f)])))) for f in t for i in range(len(f)))
adj=defaultdict(list)
for (a,b),count in edges.items():
 if count==1:adj[a].append(b);adj[b].append(a)
paths=[]
for n in adj[693]:
 p=[693,n]
 while p[-1]!=1225:
  ids=[x for x in adj[p[-1]] if x!=p[-2]];assert len(ids)==1
  p.append(ids[0]);assert len(p)<215
 paths.append(dict(indices=p,length=len(p),mean=v[p].mean(0).tolist(),bounds=[v[p].min(0).tolist(),v[p].max(0).tolist()]))
r=dict(parent=ob.parent.name if ob.parent else None,parent_type=ob.parent_type,parent_bone=ob.parent_bone,vertices=len(v),bounds=[v.min(0).tolist(),v.max(0).tolist()],paths=paths,axes=list(bpy.data.objects['Shared_Humanoid_CC0_Rig'].matrix_world@bpy.data.objects['Shared_Humanoid_CC0_Rig'].pose.bones['spine_03'].head))
Path(sys.argv[-1]).write_text(json.dumps(r,indent=2))
print('## Mantle boundaries',json.dumps(r),flush=True)
