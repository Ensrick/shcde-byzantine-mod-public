import bpy,json
scene=bpy.context.scene
ob=bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1']
m=next(m for m in ob.modifiers if m.type=='CLOTH')
print('## PHYSICS',json.dumps({'use_gravity':scene.use_gravity,'gravity':list(scene.gravity),'time_scale':m.settings.time_scale,'pin_group':m.settings.vertex_group_mass,'pinned':[(v.index,[(g.group,g.weight) for g in v.groups]) for v in ob.data.vertices if v.groups],'effector_gravity':m.settings.effector_weights.gravity,'mass':m.settings.mass,'bending_model':m.settings.bending_model}),flush=True)
import numpy as np
for proxy in bpy.data.objects:
 if not proxy.name.startswith('Native_cloak_collider_'):continue
 q=np.array([list(v.co) for v in proxy.data.vertices]);n=np.array([list(f.normal) for f in proxy.data.polygons])
 print('## COLLIDER',proxy.name,'bounds',q.min(0),q.max(0),'normal mean',n.mean(0),'min',n.min(0),'max',n.max(0),flush=True)
print('## FREE CLOTH RANGE',np.array([list(v.co) for v in ob.data.vertices])[15:].min(0),np.array([list(v.co) for v in ob.data.vertices])[15:].max(0),flush=True)
