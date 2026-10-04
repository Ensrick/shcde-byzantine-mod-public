"""Identify actual boots and anatomical foot frames before shaping toe meshes."""
import bpy,json,hashlib
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;m=json.loads((H.parent/'design_r21/manifest.json').read_text());src=Path(m['candidate']);assert hashlib.sha256(src.read_bytes()).hexdigest()==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(src));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];result={'source':str(src),'source_sha256':m['candidate_sha256'],'bones':{},'meshes':{}}
for b in rig.data.bones:
 if b.name.startswith(('foot','ball','toe')):result['bones'][b.name]={'head':list(b.head_local),'tail':list(b.tail_local),'rest':list(map(list,b.matrix_local)),'pose':list(map(list,rig.pose.bones[b.name].matrix))}
for name in ('Mameluke_Dark_Metal_Lamellar_R8','Cataphract_Varangian_Bracers_Greaves_Boots_R2'):
 ob=bpy.data.objects[name];me=ob.data;links={i:set() for i in range(len(me.vertices))}
 for e in me.edges:a,b=e.vertices;links[a].add(b);links[b].add(a)
 todo=set(links);parts=[]
 while todo:
  root=next(iter(todo));q=[root];todo.remove(root);ids=[]
  while q:
   i=q.pop();ids.append(i)
   for j in links[i]:
    if j in todo:todo.remove(j);q.append(j)
  w={}
  for i in ids:
   for g in me.vertices[i].groups:
    n=ob.vertex_groups[g.group].name
    if n in rig.data.bones:w[n]=w.get(n,0)+g.weight
  dominant=sorted(w.items(),key=lambda x:x[1],reverse=True)[:4]
  if not any(n.startswith(('calf','foot','ball','toe')) for n,_ in dominant):continue
  co=[me.vertices[i].co for i in ids];bounds=[[min(v[k] for v in co) for k in range(3)],[max(v[k] for v in co) for k in range(3)]]
  parts.append({'id':len(parts),'vertices':ids,'faces':sum(p.vertices[0] in set(ids) for p in me.polygons),'bounds':bounds,'dominant':dominant})
 result['meshes'][name]={'modifiers':[(d.name,d.type,d.show_render,d.show_viewport) for d in ob.modifiers],'parts':parts}
(H/'probe.json').write_text(json.dumps(result,indent=2));print('## boot bones',json.dumps(result['bones']),flush=True)
print('## actual boot regions',json.dumps({n:[{k:v for k,v in p.items() if k!='vertices'} for p in data['parts']] for n,data in result['meshes'].items()}),flush=True)
