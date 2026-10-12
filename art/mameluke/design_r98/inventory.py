"""Read-only native source inventory; never save source scenes."""
from pathlib import Path
import json,sys,hashlib
import bpy
H=Path(__file__).resolve().parent
sources={
 'scale':json.loads((H.parent/'design_r97/scene_receipt.json').read_text()),
 'idle_saber':json.loads((H.parent/'design_r74/saber_scene_receipt.json').read_text()),
 'idle_lance':json.loads((H.parent/'design_r74/lance_scene_receipt.json').read_text()),
 'walk_saber':json.loads((H.parent/'design_r83/scene_receipt.json').read_text()),
 'walk_lance':json.loads((H.parent/'design_r82/scene_receipt.json').read_text())}
def mat(m):return [list(v) for v in m]
def action(x):return x.animation_data.action.name if x.animation_data and x.animation_data.action else None
rows={}
for label,source in sources.items():
 p=Path(source['scene']);assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest()==source['scene_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
 row={'path':str(p),'sha256':source['scene_sha256'],'frames':[s.frame_start,s.frame_end],'fps':s.render.fps,'rigs':{},'objects':{},'actions':[]}
 for o in s.objects:
  if o.type=='ARMATURE':
   row['rigs'][o.name]={'world':mat(o.matrix_world),'basis':{b.name:mat(b.matrix_basis) for b in o.pose.bones},'pose':{b.name:mat(b.matrix) for b in o.pose.bones},'rest':{b.name:mat(b.matrix_local) for b in o.data.bones},'action':action(o),'constraints':{b.name:[{'type':c.type,'name':c.name,'mute':c.mute} for c in b.constraints] for b in o.pose.bones if b.constraints}}
  if o.type in ['MESH','CURVE']:
   row['objects'][o.name]={'hide_render':o.hide_render,'world':mat(o.matrix_world),'basis':mat(o.matrix_basis),'parent_inverse':mat(o.matrix_parent_inverse),'parent':o.parent.name if o.parent else None,'parent_type':o.parent_type,'parent_bone':o.parent_bone,'action':action(o),'modifiers':[{k:getattr(m,k) for k in ['name','type','show_viewport','show_render']}|{'object':getattr(m,'object',None).name if getattr(m,'object',None) else None} for m in o.modifiers],'vertices':len(o.data.vertices) if o.type=='MESH' else None,'faces':len(o.data.polygons) if o.type=='MESH' else None,'materials':[x.material.name if x.material else None for x in o.material_slots],'shape_keys':{'count':len(o.data.shape_keys.key_blocks),'action':action(o.data.shape_keys),'first':[k.name for k in o.data.shape_keys.key_blocks][:6]} if o.type=='MESH' and o.data.shape_keys else None}
 for a in bpy.data.actions:
  row['actions'].append({'name':a.name,'frames':list(a.frame_range),'curves':len(a.fcurves),'slots':[z.identifier for z in a.slots]})
 rows[label]=row
 print('## inventoried',label,len(row['objects']),[(n,z['action']) for n,z in row['rigs'].items()],flush=True)
(H/'inventory.json').write_text(json.dumps(rows,indent=2))
print('## complete read-only native inventory',flush=True)
