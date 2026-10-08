"""Fresh one-shot native cape/plume physics against the falling armored model."""
from pathlib import Path
import bpy,sys,json,numpy as np,time,hashlib
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3];W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/border_death_r68');sys.path.insert(0,str(H))
from cache_display import freeze,coords,linear
bpy.ops.wm.open_mainfile(filepath=str(W/'Cataphract_Death_R68_Body.blend'));scene=bpy.context.scene;scene.render.threads=2;END=193;WARM=90
for o in scene.objects:
 for m in o.modifiers:
  if m.type in ['CLOTH','COLLISION']:m.show_viewport=m.show_render=False
armor=np.load(W/'armor_native_raw.npz');scene.frame_set(1)
for name in armor.files:freeze(bpy.data.objects[name],armor[name],'R68_Heavy_Armor')
lance=bpy.data.objects['Cataphract_Lance'];lance.parent=None;lance.matrix_parent_inverse=Matrix.Identity(4);lance.rotation_mode='QUATERNION';drop=np.load(W/'dropped_lance.npz')['world'];lance.animation_data_clear()
for f,m in enumerate(drop,1):
 lance.matrix_world=Matrix(m)
 for prop in ['location','rotation_quaternion','scale']:lance.keyframe_insert(prop,frame=f)
linear(lance)
scene.frame_set(1);bpy.context.view_layer.update()
edges=[]
for o in scene.objects:
 if o.type!='MESH' or o.hide_render:continue
 surface=[m for m in o.modifiers if m.type=='SURFACE_DEFORM']
 if not surface or not any(s in o.name for s in ['Hem','Tail_Parting','Arched_Tail','Opening_Seam']):continue
 target=next((n for n in armor.files if ('Hind' in n)==('Hind' in o.name or 'Tail' in o.name)),None)
 if target:
  for m in surface:o.modifiers.remove(m)
  m=o.modifiers.new('R68 follow actual falling armor','SURFACE_DEFORM');m.target=bpy.data.objects[target]
  bpy.context.view_layer.objects.active=o;bpy.ops.object.surfacedeform_bind(modifier=m.name);assert m.is_bound
  edges.append({'mesh':o.name,'target':target})
# Persist the protected body + physical armor/prop before the next solve.
bpy.ops.wm.save_as_mainfile(filepath=str(W/'Cataphract_Death_R68_Armor.blend'))
names=['Cataphract_Native_Cloth_Cloak_R1','Cataphract_Plume'];garments=[bpy.data.objects[n] for n in names]
post={o.name:{m.name:(m.show_viewport,m.show_render) for m in o.modifiers if m.type not in ['CLOTH','COLLISION']} for o in garments}
for o in garments:
 for m in o.modifiers:m.show_viewport=m.show_render=False
targets={n:[] for n in names}
for f in range(1,END+1):
 scene.frame_set(f);bpy.context.view_layer.update()
 for o in garments:targets[o.name].append(coords(o))
targets={n:np.array(q) for n,q in targets.items()}
for o in garments:freeze(o,targets[o.name],'R68_Carried_Target')
scene.frame_set(1)
# All body, equipment and armor keys get the same initial settling clock.
actions={}
for o in scene.objects:
 for holder in [o,o.data.shape_keys if o.type=='MESH' else None]:
  if holder and holder.animation_data and holder.animation_data.action:actions[holder.animation_data.action.name]=holder.animation_data.action
for a in actions.values():
 # The isolated scene also carries unused historical actions; shift only live.
 for fc in a.fcurves:
  initial=fc.evaluate(1)
  for k in fc.keyframe_points:k.co.x+=WARM;k.handle_left.x+=WARM;k.handle_right.x+=WARM
  k=fc.keyframe_points.insert(1,initial);k.interpolation='LINEAR';fc.update()
scene.frame_set(1);bpy.context.view_layer.update()
collection=bpy.data.collections.new('R68_Cape_Collision');scene.collection.children.link(collection)
for o in scene.objects:
 for m in o.modifiers:
  if m.type=='COLLISION':m.show_viewport=m.show_render=False
colliders=['Kenchoo_Body_CC0_Gaits_PROOF','Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Cataphract_Varangian_Gloved_Hands_R2','Cataphract_Helmet']+armor.files
shield=bpy.data.objects['Cataphract_Shield']
for o in scene.objects:
 if o.type=='MESH' and not o.hide_render and o.parent==shield:colliders.append(o.name)
for name in colliders:
 o=bpy.data.objects[name];collection.objects.link(o);m=o.modifiers.new('R68 enabled falling garment collider','COLLISION');o.collision.thickness_outer=.003;o.collision.thickness_inner=.002;o.collision.use_culling=False;o.collision.cloth_friction=.3
me=bpy.data.meshes.new('R68 Cape Ground');me.from_pydata([(-8,-8,0),(8,-8,0),(8,8,0),(-8,8,0)],[],[(0,1,2,3)])
floor=bpy.data.objects.new('R68_Cape_Ground',me);scene.collection.objects.link(floor);collection.objects.link(floor);floor.hide_render=True;floor.modifiers.new('R68 cloth floor collision','COLLISION');floor.collision.thickness_outer=.004;floor.collision.use_culling=False
report={'solver':'Blender 4.4 native CLOTH, one-shot gravity, no wind/no noise','warm_frames':WARM,'fps':40,'colliders':colliders+[floor.name],'rebound_edges':edges,'garments':{}}
for o in garments:
 n=len(o.data.vertices);cape='Cloak' in o.name;pin=o.vertex_groups.new(name='R68 sewn neckline' if cape else 'R68 helmet attachment');ids=list(range(15 if cape else 10));pin.add(ids,1,'REPLACE')
 m=o.modifiers.new('R68 one shot native garment physics','CLOTH');bpy.context.view_layer.objects.active=o
 while list(o.modifiers).index(m)>0:bpy.ops.object.modifier_move_up(modifier=m.name)
 s=m.settings;s.quality=12;s.mass=(1.5 if cape else .1)/n;s.air_damping=3;s.tension_stiffness=150;s.compression_stiffness=150;s.shear_stiffness=100;s.bending_stiffness=.15 if cape else .05;s.tension_damping=10;s.compression_damping=10;s.shear_damping=10;s.bending_damping=8;s.vertex_group_mass=pin.name;s.pin_stiffness=50;s.effector_weights.wind=0;s.effector_weights.force=0;s.effector_weights.turbulence=0
 co=m.collision_settings;co.use_collision=True;co.collection=collection;co.distance_min=.012 if cape else .006;co.collision_quality=10;co.use_self_collision=True;co.self_distance_min=.005 if cape else .002
 exclusion=o.vertex_groups.new(name='R68 sewn contact exclusion');exclusion.add(list(range(30 if cape else 10)),1,'REPLACE');co.vertex_group_object_collisions=exclusion.name
 m.point_cache.frame_start=1;m.point_cache.frame_end=END+WARM
 report['garments'][o.name]={'vertices':n,'pins':ids,'mass_kg':1.5 if cape else .1,'bending':s.bending_stiffness,'wind':0,'collision_gap_m':co.distance_min}
raw={n:[] for n in names};scene.frame_start=1;scene.frame_end=END+WARM;started=time.time()
for f in range(1,END+WARM+1):
 scene.frame_set(f);bpy.context.view_layer.update()
 for o in garments:
  q=coords(o);assert q.shape==targets[o.name][0].shape and np.isfinite(q).all()
  if f>WARM:raw[o.name].append(q)
 if f%16==1:print('## one shot cape/plume',f,round(time.time()-started,1),flush=True)
raw={n:np.array(q) for n,q in raw.items()};np.savez_compressed(W/'cloth_native_raw.npz',**raw)
for o in garments:
 q=raw[o.name];ids=report['garments'][o.name]['pins'];report['garments'][o.name].update({'lowest_z':float(q[:,:,2].min()),'pinned_target_error_m':float(np.abs(q[:,ids]-targets[o.name][:,ids]).max()),'final_hold_step_m':float(np.linalg.norm(np.diff(q[-41:],axis=0),axis=2).max())})
(H/'cloth_native.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('## saved complete fall cloth',report['garments'],flush=True)
