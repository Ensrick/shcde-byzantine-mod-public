from pathlib import Path
import bpy,json,sys,numpy as np
from collections import Counter,defaultdict
H=Path(__file__).resolve().parent;sys.path[:0]=[str(H.parent/'design_r88'),str(H.parent/'design_r74')]
import guard as g,idle as old
S=json.loads((H.parent/'design_r89/scene_receipt.json').read_text());bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
rows={}
for name in ['CC0_Head_Only','Mameluke_R88_Cataphract_R83_Full_Original_Torso']:
 o=bpy.data.objects[name];cnt=Counter();adj=defaultdict(set)
 for p in o.data.polygons:
  for a,b in p.edge_keys:cnt[tuple(sorted((a,b)))]+=1
 for (a,b),c in cnt.items():
  if c==1:adj[a].add(b);adj[b].add(a)
 seen=set();loops=[]
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
 # Torso no topology modifiers. Head may have mask; native transforms captured separately.
 for i in adj:
  if i in seen:continue
  stack=[i];comp=[];seen.add(i)
  while stack:
   a=stack.pop();comp.append(a)
   for b in adj[a]:
    if b not in seen:seen.add(b);stack.append(b)
  co=np.array([o.data.vertices[j].co[:] for j in comp]);loops.append(dict(ids=comp,n=len(comp),bounds=[co.min(axis=0).tolist(),co.max(axis=0).tolist()],coords=co.tolist()))
 rows[name]=dict(loops=loops,coords=[list(v.co) for v in o.data.vertices],world=[list(r) for r in o.matrix_world],modifiers=[(m.name,m.type,getattr(m,'vertex_group','')) for m in o.modifiers],groups=[(v.index,{o.vertex_groups[q.group].name:q.weight for q in v.groups}) for v in o.data.vertices],evaluated_coordinates=[list(o.matrix_world@v.co) for v in me.vertices])
 ev.to_mesh_clear()
(H/'neck_boundaries.json').write_text(json.dumps(rows,indent=2))
print('## boundaries',json.dumps({n:dict(mods=r['modifiers'],loops=[{k:v for k,v in l.items() if k not in ['ids','coords']} for l in r['loops']]) for n,r in rows.items()}),flush=True)
cfg=json.loads((old.R/'art/hoplite/sprites/sprite_config.json').read_text());old.rs.setup_render(cfg,16);old.rs.setup_lights(cfg,'hoplite-b');s.render.threads=1;s.cycles.device='CPU'
# Only actual head plus torso in this isolated inspection; no saved source mutation.
keep=set(rows)
for o in s.objects:
 if o.type in ['MESH','CURVE']:o.hide_render=o.name not in keep
cam=old.gk.ensure_camera('R90 anatomy diagnosis');O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r90/diagnostic');O.mkdir(parents=True,exist_ok=True)
target=(0,-.315,2.04)
for name,d in [('front',(0,1,-.1)),('side',(1,0,-.1)),('back',(0,-1,-.1)),('quarter',(-.7,1,-.2))]:
 old.gk.aim_camera(cam,target,d,.52);p=O/(name+'.png');assert not p.exists();old.gk.render_png(cam,p,(640,640));print('## anatomy view',name,flush=True)
