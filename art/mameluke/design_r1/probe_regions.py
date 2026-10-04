import bpy,json,sys,numpy as np
from pathlib import Path
HERE=Path(__file__).resolve().parent;R=HERE.parents[2]
bpy.ops.wm.open_mainfile(filepath=str(HERE/'_source/cataphract_frozen.blend'))
ob=bpy.data.objects['Cataphract_Varangian_Torso_R1'];me=ob.data;adj={v.index:set() for v in me.vertices}
for e in me.edges:a,b=e.vertices;adj[a].add(b);adj[b].add(a)
left=set(adj);parts=[];ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());em=ev.to_mesh();posed=[ev.matrix_world@v.co for v in em.vertices]
while left:
 todo=[min(left)];ids=set()
 while todo:
  i=todo.pop()
  if i in ids:continue
  ids.add(i);todo.extend(adj[i]-ids)
 left-=ids;ps=[posed[i] for i in ids];faces=[p for p in me.polygons if p.vertices[0] in ids];uv=me.uv_layers.active
 parts.append({'id':len(parts),'vertices':sorted(ids),'count':len(ids),'faces':len(faces),'materials':list(set(p.material_index for p in faces)),'bounds':[[min(p[k] for p in ps) for k in range(3)],[max(p[k] for p in ps) for k in range(3)]],'uv_bounds':[[min(uv.data[l].uv[k] for p in faces for l in p.loop_indices) for k in range(2)],[max(uv.data[l].uv[k] for p in faces for l in p.loop_indices) for k in range(2)]]})
ev.to_mesh_clear();(HERE/'_work/regions.json').write_text(json.dumps(parts,indent=2))
for m in ob.data.materials:
 print('## MATERIAL',m.name,flush=True)
 for n in m.node_tree.nodes:
  print('## NODE',n.name,n.type,[(s.name,str(s.default_value)[:120]) for s in n.inputs if hasattr(s,'default_value')],flush=True)
  if n.type=='TEX_IMAGE' and n.image:
   n.image.save_render(str(HERE/'_work'/f'{n.image.name}.png'));print('## IMAGE',n.image.name,n.image.size[:],flush=True)
for p in parts:print('## PART',json.dumps({k:v for k,v in p.items() if k!='vertices'}),flush=True)
