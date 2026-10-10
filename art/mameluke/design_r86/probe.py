from pathlib import Path
import json,bpy,numpy as np,sys
from mathutils import Vector
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());sys.path.insert(0,str(H.parent/'design_r74'));import idle as old
assert old.sha(I['source_scene'])==I['source_sha256'];bpy.ops.wm.open_mainfile(filepath=I['source_scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
rows=[]
for o in s.objects:
 if o.type!='MESH' or o.hide_render:continue
 p=np.array([o.matrix_world@Vector(v) for v in o.bound_box]);r=dict(name=o.name,verts=len(o.data.vertices),faces=len(o.data.polygons),bounds=[p.min(0).tolist(),p.max(0).tolist()],materials=[dict(name=q.material.name if q.material else None,link=q.link) for q in o.material_slots],groups=[g.name for g in o.vertex_groups],modifiers=[(m.name,m.type) for m in o.modifiers]);rows.append(r)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bones={b.name:dict(head=list(b.bone.head_local),tail=list(b.bone.tail_local),world_head=list(rig.matrix_world@b.head),world_tail=list(rig.matrix_world@b.tail)) for b in rig.pose.bones}
(H/'body_inventory.json').write_text(json.dumps(dict(objects=rows,bones=bones),indent=2))
for r in rows:
 if any(t in r['name'].lower() for t in ['mameluke','glov','sleeve','tunic','pant','scale','boot','hand']):print('## BODY',r['name'],r['verts'],[x['name'] for x in r['materials']],flush=True)
donor=H.parent/'design_r4/_source/H9_prepared.blend'
assert donor.exists(),donor
bpy.ops.wm.open_mainfile(filepath=str(donor))
def parts(o):
 m=o.data;adj=[[] for v in m.vertices]
 for e in m.edges:a,b=e.vertices;adj[a].append(b);adj[b].append(a)
 left=set(range(len(m.vertices)));out=[]
 while left:
  stack=[min(left)];ids=set()
  while stack:
   i=stack.pop()
   if i in ids:continue
   ids.add(i);stack.extend(x for x in adj[i] if x not in ids)
  left-=ids;p=np.array([o.matrix_world@m.vertices[i].co for i in sorted(ids)])
  out.append(dict(ids=sorted(ids),bounds=[p.min(0).tolist(),p.max(0).tolist()],faces=[q.index for q in m.polygons if q.vertices[0] in ids]))
 return out
ds=[]
for o in bpy.context.scene.objects:
 if o.type!='MESH':continue
 r=dict(name=o.name,matrix=list(map(list,o.matrix_world)),parts=parts(o),materials=[q.material.name for q in o.material_slots if q.material]);ds.append(r)
 for k,p in enumerate(r['parts']):
  if len(p['ids'])>50:print('## DONOR',o.name,k,len(p['ids']),p['bounds'],flush=True)
(H/'donor_inventory.json').write_text(json.dumps(dict(scene=str(donor),sha256=old.sha(donor),objects=ds),indent=2))
