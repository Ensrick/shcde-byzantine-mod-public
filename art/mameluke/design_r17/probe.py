"""Identify actual padded garment meshes/materials/UV islands on R16."""
import bpy,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;m=json.loads((H.parent/'design_r16/manifest.json').read_text());source=Path(m['candidate']);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert sha(source)==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.view_layer.update();rows=[]
for ob in bpy.context.scene.objects:
 if ob.type!='MESH' or ob.hide_render:continue
 mats=[]
 for i,s in enumerate(ob.material_slots):
  mat=s.material;imgs=[]
  if mat and mat.use_nodes:
   imgs=[{'node':n.name,'image':n.image.name,'size':list(n.image.size)} for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]
  mats.append({'slot':i,'material':mat.name if mat else None,'faces':sum(p.material_index==i for p in ob.data.polygons),'images':imgs})
 rows.append({'name':ob.name,'vertices':len(ob.data.vertices),'materials':mats})
out={'source':str(source),'source_sha256':m['candidate_sha256'],'visible_meshes':rows}
ob=bpy.data.objects['Mameluke_Dark_Metal_Lamellar_R8'];me=ob.data;uv=me.uv_layers.active;links={i:set() for i in range(len(me.vertices))}
for e in me.edges:a,b=e.vertices;links[a].add(b);links[b].add(a)
todo=set(links);parts=[]
while todo:
 root=next(iter(todo));q=[root];todo.remove(root);ids=[]
 while q:
  i=q.pop();ids.append(i)
  for j in links[i]:
   if j in todo:todo.remove(j);q.append(j)
 selected=set(ids);fs=[p for p in me.polygons if p.vertices[0] in selected];uvs=[uv.data[l].uv[:] for p in fs for l in p.loop_indices];co=[me.vertices[i].co for i in ids];w={}
 for i in ids:
  for g in me.vertices[i].groups:n=ob.vertex_groups[g.group].name;w[n]=w.get(n,0)+g.weight
 parts.append({'id':len(parts),'vertices':ids,'faces':len(fs),'bounds':[list(Vector(tuple(min(v[k] for v in co) for k in range(3)))),list(Vector(tuple(max(v[k] for v in co) for k in range(3))))],'uv_bounds':[[min(v[k] for v in uvs) for k in range(2)],[max(v[k] for v in uvs) for k in range(2)]] if uvs else None,'dominant_bones':sorted(w.items(),key=lambda x:x[1],reverse=True)[:4]})
out['armor_components']=parts
(H/'probe.json').write_text(json.dumps(out,indent=2));print('## visible fabrics',json.dumps([r for r in rows if any('padd' in s['material'].lower() or 'lamellar' in s['material'].lower() or 'torso' in s['material'].lower() for s in r['materials'] if s['material'])]),flush=True)
print('## armor components',json.dumps([{k:v for k,v in p.items() if k!='vertices'} for p in parts]),flush=True)
