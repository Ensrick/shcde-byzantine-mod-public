"""Read-only actual source seam inventory; no rig/garment mutations."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from collections import Counter,defaultdict
P=Path(__file__).parent.parent;sys.path.insert(0,str(P.parents[1]/'tools'))
import gear_kit as gk
out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)
source=Path(bpy.data.filepath);assert hashlib.sha256(source.read_bytes()).hexdigest()=='f6420041b06fcb0e221ae0dedd7a33a2b93a2f1666f62f3c52a324bc0a295670'
cape=bpy.data.objects['Lord_R10_Raw_Cloth_Replay'];mantle=bpy.data.objects['Broad shoulder drape and clasp fronts']
solid=next(m for m in cape.modifiers if m.type=='SOLIDIFY');solid.show_viewport=False
mantle_modifiers=[dict(name=m.name,type=m.type,viewport=m.show_viewport,render=m.show_render) for m in mantle.modifiers]
for m in mantle.modifiers:
 if m.type=='SOLIDIFY':m.show_viewport=False
rows=[]
for frame in [660,704,719,760,840]:
 bpy.context.scene.frame_set(frame);bpy.context.view_layer.update();cv,ct=gk.world_mesh(cape);mv,mt=gk.world_mesh(mantle)
 count=Counter(tuple(sorted((int(t[i]),int(t[(i+1)%3])))) for t in mt for i in range(3));edges=[e for e,c in count.items() if c==1]
 adj=defaultdict(list)
 for a,b in edges:adj[a].append(b);adj[b].append(a)
 components=[];unseen=set(adj)
 while unseen:
  todo=[min(unseen)];group=[]
  while todo:
   i=todo.pop()
   if i not in unseen:continue
   unseen.remove(i);group.append(i);todo.extend(adj[i])
  components.append(dict(ids=sorted(group),bounds=[mv[group].min(0).tolist(),mv[group].max(0).tolist()]))
 boundary=np.array(sorted(adj),dtype=int)
 if not len(boundary):boundary=np.arange(len(mv),dtype=int)
 dist=np.linalg.norm(cv[:33,None,:]-mv[boundary][None,:,:],axis=2);ids=boundary[dist.argmin(1)]
 rows.append(dict(frame=frame,cape_vertices=len(cv),mantle_vertices=len(mv),mantle_triangles=len(mt),boundary_components=components,
    cape_top=cv[:33].tolist(),nearest_boundary_ids=ids.tolist(),nearest_boundary_points=mv[ids].tolist(),nearest_distance_m=dist.min(1).tolist()))
 np.savez_compressed(out/f'seam_{frame}.npz',cape=cv,cape_triangles=ct,mantle=mv,mantle_triangles=mt,boundary_edges=np.array(edges))
inventory=[]
for o in bpy.context.scene.objects:
 if o.type=='MESH' and any(s in o.name.lower() for s in ['cloak','drape','wrap','clasp']):
  inventory.append(dict(name=o.name,hide_render=o.hide_render,vertices=len(o.data.vertices),polygons=len(o.data.polygons),modifiers=[dict(name=m.name,type=m.type,viewport=m.show_viewport,render=m.show_render) for m in o.modifiers]))
(out/'inventory.json').write_text(json.dumps(dict(source=str(source),sha256=hashlib.sha256(source.read_bytes()).hexdigest(),rows=rows,objects=inventory,mantle_original_modifiers=mantle_modifiers,scope='Read-only displayed seam inventory with Solidify disabled on both panels; nearest points are diagnosis, not new attachment targets.'),indent=2))
print('## Seam inventory',json.dumps([dict(frame=r['frame'],mantle_vertices=r['mantle_vertices'],components=[len(c['ids']) for c in r['boundary_components']],maximum_nearest_gap_m=max(r['nearest_distance_m'])) for r in rows]),flush=True)
