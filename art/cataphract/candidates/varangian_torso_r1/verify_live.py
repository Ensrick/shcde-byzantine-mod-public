"""Fresh reopen of the editable native solver scene, not the frozen proof."""
import json,hashlib
from pathlib import Path
import bpy
R=Path(__file__).resolve().parents[4]
OUT=R/'art/cataphract/review/varangian_torso_r1'
ob=bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1']
cloth=ob.modifiers['Native_Blender_Cloth_no_wind'];s=cloth.settings;co=cloth.collision_settings
assert cloth.type=='CLOTH' and cloth.show_viewport and cloth.show_render
assert bpy.context.scene.use_gravity and bpy.context.scene.gravity.z < -9.8
assert s.effector_weights.wind==0 and s.effector_weights.turbulence==0
assert all(o.field.type=='NONE' for o in bpy.context.scene.objects if o.field)
pin=ob.vertex_groups[s.vertex_group_mass]
pins=[v.index for v in ob.data.vertices if any(g.group==pin.index and g.weight==1 for g in v.groups)]
assert pins==list(range(15))
assert s.rest_shape_key and s.rest_shape_key.name=='Tailored_flat_rest_pattern'
assert co.use_collision and co.use_self_collision
colliders=[]
for proxy in bpy.context.scene.objects:
 if not proxy.name.startswith('Native_cloak_collider_'):continue
 mods=[m for m in proxy.modifiers if m.type=='COLLISION']
 assert len(mods)==1 and mods[0].show_viewport and mods[0].show_render
 assert proxy.data.shape_keys.animation_data.action and not proxy.data.shape_keys.animation_data.drivers
 colliders.append(proxy.name)
assert len(colliders)==4
result={'scene_sha256':hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
 'native_cloth_enabled':True,'object_collision_enabled':True,'self_collision_enabled':True,
 'wind':0,'turbulence':0,'external_force_fields':0,'pinned_vertices':pins,
 'rest_pattern':s.rest_shape_key.name,'enabled_collision_objects':colliders,
 'playback_scope':'Editable native cloth and full-source collider motion; visible source assembly is phase-one reference',
 'author_review':'pending','installed':False}
(OUT/'live_cloth_checks.json').write_text(json.dumps(result,indent=2))
print('## live native solver verified',result,flush=True)
