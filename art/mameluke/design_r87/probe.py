from pathlib import Path
import bpy,json,sys,numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text(encoding='utf-8'))
sys.path.insert(0,str(H.parent/'design_r74'));import idle as old
rows=[]
for label in ['source','failed']:
 path=I[label+'_scene'];assert old.sha(path)==I[label+'_sha256'];bpy.ops.wm.open_mainfile(filepath=path);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
 for o in bpy.context.scene.objects:
  if o.type!='MESH' or not any(w in o.name.lower() for w in ['head','peasant','glov','scale','mail','lamellar','boots']):continue
  ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();p=np.array([ev.matrix_world@v.co for v in me.vertices]);ev.to_mesh_clear()
  raw=np.array([v.co[:] for v in o.data.vertices]);gr={g.index:g.name for g in o.vertex_groups}
  masks=[]
  for m in o.modifiers:
   if m.type=='MASK':
    g=o.vertex_groups.get(m.vertex_group);ids=[v.index for v in o.data.vertices if g and any(q.group==g.index and q.weight>m.threshold for q in v.groups)]
    masks.append(dict(name=m.name,group=m.vertex_group,invert=m.invert_vertex_group,threshold=m.threshold,count=len(ids),min=raw[ids].min(0).tolist() if ids else None,max=raw[ids].max(0).tolist() if ids else None))
  bone_regions={}
  for term in ['neck','head','pelvis','calf','foot']:
   ids=[v.index for v in o.data.vertices if any(term in gr[q.group] and q.weight>.05 for q in v.groups)]
   if ids:bone_regions[term]=dict(count=len(ids),min=raw[ids].min(0).tolist(),max=raw[ids].max(0).tolist(),ids=ids)
  rows.append(dict(scene=label,name=o.name,hide_render=o.hide_render,hide_set=o.hide_get(),raw_count=len(raw),evaluated_count=len(p),world_bounds=[p.min(0).tolist(),p.max(0).tolist()] if len(p) else None,materials=[x.material.name if x.material else None for x in o.material_slots],masks=masks,regions=bone_regions))
 print('##',label,'mesh visibility',[(x['name'],x['hide_render'],x['evaluated_count']) for x in rows if x['scene']==label],flush=True)
(H/'anatomy_inventory.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
print('## source and failed neck/armor inventory saved',flush=True)
