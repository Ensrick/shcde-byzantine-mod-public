"""Read-only effective native settings and all fields over the actual clock."""
import bpy,sys,json
from pathlib import Path
cape=bpy.data.objects['Lord_R10_Native_Free_Cloak'];cl=next(m for m in cape.modifiers if m.type=='CLOTH');cl.show_viewport=False
def props(ob):
 out={}
 for p in ob.bl_rna.properties:
  if p.identifier=='rna_type':continue
  val=getattr(ob,p.identifier)
  if isinstance(val,(str,int,float,bool)) or val is None:out[p.identifier]=val
  elif hasattr(val,'name'):out[p.identifier]=val.name
 return out
rows=[]
for f in [1,60,120,150,170,180,240,300]:
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update()
 fields=[]
 for o in bpy.data.objects:
  if o.field and o.field.type!='NONE':fields.append(dict(name=o.name,field=props(o.field),animation=bool(o.animation_data),evaluated_strength=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).field.strength))
 rows.append(dict(frame=f,fields=fields))
result=dict(settings=props(cl.settings),collision=props(cl.collision_settings),weights=props(cl.settings.effector_weights),rows=rows)
Path(sys.argv[-1]).write_text(json.dumps(result,indent=2));print('## Effective settings',json.dumps(result),flush=True)
