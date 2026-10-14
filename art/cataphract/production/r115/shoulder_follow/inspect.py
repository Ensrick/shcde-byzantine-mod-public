"""Read-only actual equipped-object and shoulder skin inventory."""
from pathlib import Path
import bpy, sys, json
import numpy as np
H=Path(__file__).resolve().parent; R=H.parents[4]; W=H/'_work'; W.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(R/'art/cataphract/review/relaxed_idle_r109'))
import native as n
rec=n.read(H.parent/'forward_cuff_D_receipt.json'); path=R/rec['scene']; assert n.sha(path)==rec['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(path)); s=bpy.context.scene; s.frame_set(0); bpy.context.view_layer.update()
before=n.protected(); rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
objects=[]
for o in s.objects:
 if o.type not in ['MESH','CURVE'] or o.hide_render: continue
 q=np.array(n.gk.world_mesh(o)[0]);
 if not len(q) or q[:,2].max()<1.75: continue
 row={'name':o.name,'type':o.type,'parent':o.parent.name if o.parent else None,'parent_type':o.parent_type,'parent_bone':o.parent_bone,
      'bounds':[q.min(0).tolist(),q.max(0).tolist()], 'modifiers':[], 'constraints':[], 'action':o.animation_data.action.name if o.animation_data and o.animation_data.action else None}
 for m in o.modifiers:
  row['modifiers'].append({'name':m.name,'type':m.type,'viewport':m.show_viewport,'render':m.show_render,'object':getattr(getattr(m,'object',None),'name',None),'vertex_group':getattr(m,'vertex_group',None)})
 for c in o.constraints: row['constraints'].append({'name':c.name,'type':c.type,'target':getattr(getattr(c,'target',None),'name',None),'subtarget':getattr(c,'subtarget',None)})
 if o.type=='MESH':
  names={g.index:g.name for g in o.vertex_groups}; totals={}
  for v in o.data.vertices:
   for g in v.groups:
    name=names[g.group]; totals[name]=totals.get(name,0)+g.weight
  row['weight_totals']=totals; row['shape_keys']=[x.name for x in o.data.shape_keys.key_blocks] if o.data.shape_keys else []
 objects.append(row)
frames=[]
for f in range(0,101,2):
 s.frame_set(f); bpy.context.view_layer.update(); row={'frame':f,'objects':{},'bones':{}}
 for obrec in objects:
  o=bpy.data.objects[obrec['name']]; q=np.array(n.gk.world_mesh(o)[0]); row['objects'][o.name]={'center':q.mean(0).tolist(),'bounds':[q.min(0).tolist(),q.max(0).tolist()],'count':len(q)}
 for name in ['spine_01','spine_02','spine_03','clavicle_r','upperarm_r','clavicle_l','upperarm_l','neck','head']:
  if name in rig.pose.bones:
   b=rig.pose.bones[name]; row['bones'][name]={'head':list(rig.matrix_world@b.head),'tail':list(rig.matrix_world@b.tail),'world':n.c.matrix(rig.matrix_world@b.matrix)}
 frames.append(row)
assert before==n.protected(); assert n.sha(path)==rec['scene_sha256']
out={'source':rec['scene'],'source_sha256':rec['scene_sha256'],'objects':objects,'frames':frames,'original_scene_unchanged':True,'scope':'Actual read-only51-phase visibility/attachments/evaluated centroids, not collision or author acceptance'}
(H/'inventory.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
for x in objects: print('## SHOULDER inventory',x['name'],x['parent'],x['parent_bone'],x.get('action'),[(m['type'],m['object']) for m in x['modifiers']],flush=True)
