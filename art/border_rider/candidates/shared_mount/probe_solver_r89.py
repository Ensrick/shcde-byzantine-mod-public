import bpy,bmesh,json
from pathlib import Path
cape=bpy.data.objects['BR_R89_Mantle_Native'];cloth=next(m for m in cape.modifiers if m.type=='CLOTH')
armor=bpy.data.objects['Warrior_Part_Upper']
print('## R89 armor semantic groups',[(g.name,g.index) for g in armor.vertex_groups],flush=True)
print('## R89 collection',cloth.collision_settings.collection.name,'group',cloth.settings.vertex_group_mass,'pin',cloth.settings.pin_stiffness,flush=True)
for o in cloth.collision_settings.collection.objects:
    vals={p.identifier:getattr(o.collision,p.identifier) for p in o.collision.bl_rna.properties if p.type in ('BOOLEAN','FLOAT') and not p.is_array}
    bm=bmesh.new();bm.from_mesh(o.data);volume=bm.calc_volume(signed=True);bm.free()
    print('## R89 collider',o.name,vals,'volume',volume,'hide',o.hide_render,o.hide_get(),'mod',[(m.show_viewport,m.show_render) for m in o.modifiers if m.type=='COLLISION'],flush=True)
