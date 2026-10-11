from pathlib import Path
import bpy,json,sys,numpy as np
from collections import Counter,defaultdict
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H.parent/'design_r88'),str(H.parent/'design_r74')]
import guard as g,idle as old
S=json.loads((H.parent/'design_r89/scene_receipt.json').read_text())
assert g.sha(S['scene'])==S['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
rows={}
for o in s.objects:
 if o.type!='MESH' or o.hide_render:continue
 if not any(z.lower() in o.name.lower() for z in ['Torso','Head','Body','Face','Beard','Neck','Mail','Helm']):continue
 vv,tt=old.gk.world_mesh(o)
 rows[o.name]=dict(vertices=len(o.data.vertices),faces=len(o.data.polygons),bounds=[vv.min(axis=0).tolist(),vv.max(axis=0).tolist()],groups=[v.name for v in o.vertex_groups],materials=[m.name for m in o.data.materials],mods=[(m.name,m.type) for m in o.modifiers],world=[list(r) for r in o.matrix_world])
o=bpy.data.objects['Mameluke_R88_Cataphract_R83_Full_Original_Torso']
adj=defaultdict(set);count=Counter()
for p in o.data.polygons:
 for a,b in p.edge_keys:adj[a].add(b);adj[b].add(a);count[tuple(sorted((a,b)))]+=1
boundary=set(v for (a,b),c in count.items() if c==1 for v in (a,b))
components=[];seen=set()
for v in range(len(o.data.vertices)):
 if v in seen:continue
 stack=[v];comp=[];seen.add(v)
 while stack:
  a=stack.pop();comp.append(a)
  for b in adj[a]:
   if b not in seen:seen.add(b);stack.append(b)
 co=np.array([o.data.vertices[i].co[:] for i in comp])
 weights=Counter()
 for i in comp:
  for w in o.data.vertices[i].groups:weights[o.vertex_groups[w.group].name]+=w.weight
 components.append(dict(ids=comp,n=len(comp),bounds=[co.min(axis=0).tolist(),co.max(axis=0).tolist()],weights=weights.most_common(6),boundary=[i for i in comp if i in boundary]))
near=[dict(id=v.index,co=list(v.co),boundary=v.index in boundary,weights={o.vertex_groups[w.group].name:w.weight for w in v.groups}) for v in o.data.vertices if v.co.z>1.28 and abs(v.co.x)<.17]
out=dict(source_scene=S['scene'],source_sha256=S['scene_sha256'],objects=rows,components=components,neck_vertices=near,bones={n:dict(bind_head=list(rig.data.bones[n].head_local),bind_tail=list(rig.data.bones[n].tail_local),world_head=list(rig.matrix_world@rig.pose.bones[n].head),world_tail=list(rig.matrix_world@rig.pose.bones[n].tail)) for n in ['spine_03','neck_01','Head']})
(H/'probe.json').write_text(json.dumps(out,indent=2))
print('## neck anatomy',json.dumps(dict(bones=out['bones'],objects={n:dict(vertices=r['vertices'],bounds=r['bounds'],materials=r['materials']) for n,r in rows.items()},upper_components=[{k:v for k,v in c.items() if k not in ['ids','boundary']} for c in components if c['bounds'][1][2]>1.30])),flush=True)
