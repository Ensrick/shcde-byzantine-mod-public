import bpy
for ob in bpy.data.objects:
 if ob.type=='MESH' and ('Barding' in ob.name or 'Collision' in ob.name or 'Proxy' in ob.name or 'Room' in ob.name or 'Collider' in ob.name):
  print('## object',ob.name,'parent',ob.parent.name if ob.parent else None,'mods',[(m.name,m.type,getattr(getattr(m,'target',None),'name',None)) for m in ob.modifiers],flush=True)
