"""One-shot native heavy-barding physics on the Cataphract's actual fall."""
from pathlib import Path
import bpy,json,sys,numpy as np,time,hashlib
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/border_death_r68')
bpy.ops.wm.open_mainfile(filepath=str(W/'Cataphract_Death_R68_Body.blend'))
scene=bpy.context.scene;scene.frame_set(1);scene.render.threads=2;END=193;WARM=90
names=['Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor'];objects=[bpy.data.objects[n] for n in names]
def coords(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();q=np.array([list(ev.matrix_world@v.co) for v in me.vertices]);ev.to_mesh_clear();return q
original_mods={o.name:{m.name:(m.show_viewport,m.show_render) for m in o.modifiers} for o in objects}
for o in scene.objects:
 for m in o.modifiers:
  if m.type=='SURFACE_DEFORM' and any(s in o.name for s in ['Hem','Seam','Tail']):m.show_viewport=m.show_render=False
for o in objects:
 for m in o.modifiers:
  if m.type not in ['ARMATURE','MASK']:m.show_viewport=m.show_render=False
scene.frame_set(1);bpy.context.view_layer.update();meshes={}
for o in objects:
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh(preserve_all_data_layers=True,depsgraph=bpy.context.evaluated_depsgraph_get());meshes[o.name]=me.copy();ev.to_mesh_clear()
 meshes[o.name].name='R68_Visible_Cloth_'+('Front' if 'Front' in o.name else 'Hind')
arrays={n:[] for n in names}
for f in range(1,114):
 scene.frame_set(f);bpy.context.view_layer.update()
 for o in objects:arrays[o.name].append(coords(o))
arrays={n:np.array(v+[v[-1]]*(END-113)) for n,v in arrays.items()}
scene.frame_set(1)
for o in objects:
 # Base UVs/materials/topology remain; only their animated cloth positions change.
 assert len(meshes[o.name].vertices)==arrays[o.name].shape[1]
 o.animation_data_clear();o.parent=None;o.matrix_world=Matrix.Identity(4)
 for m in list(o.modifiers):
  if m.type in ['ARMATURE','MASK','SHRINKWRAP','CLOTH']:o.modifiers.remove(m)
  else:m.show_viewport,m.show_render=original_mods[o.name][m.name]
 o.data=meshes[o.name];o.shape_key_clear();o.data.vertices.foreach_set('co',arrays[o.name][0].ravel());o.data.update()
 o.shape_key_add(name='Basis')
 for f,q in enumerate(arrays[o.name],1):
  kb=o.shape_key_add(name=f'R68_Target_{f:03d}');kb.data.foreach_set('co',q.ravel())
  for t,value in [(max(1,f+WARM-1),0),(f+WARM,1),(f+WARM+1,0)]:kb.value=value;kb.keyframe_insert('value',frame=t)
  if f==1:kb.value=1;kb.keyframe_insert('value',frame=1)
  if f==END:kb.value=1;kb.keyframe_insert('value',frame=END+WARM)
 for fc in o.data.shape_keys.animation_data.action.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
bpy.data.libraries.write(str(W/'armor_control_meshes.blend'),set(meshes.values()),fake_user=True)
# Shift the protected complete body animation for a stationary settling lead-in.
for o in list(scene.objects):
 if not o.animation_data or not o.animation_data.action:continue
 if not o.animation_data.action.name.startswith('CAT_R68_'):continue
 for fc in o.animation_data.action.fcurves:
  initial=fc.evaluate(1)
  for k in fc.keyframe_points:k.co.x+=WARM;k.handle_left.x+=WARM;k.handle_right.x+=WARM
  k=fc.keyframe_points.insert(1,initial);k.interpolation='LINEAR';fc.update()
scene.frame_set(1);bpy.context.view_layer.update()
collection=bpy.data.collections.new('R68_Heavy_Armor_Colliders');scene.collection.children.link(collection)
for o in scene.objects:
 for m in o.modifiers:
  if m.type in ['CLOTH','COLLISION']:m.show_viewport=m.show_render=False
def collision(o):
 if o.name not in collection.objects:collection.objects.link(o)
 m=o.modifiers.new('R68 actual heavy armor collider','COLLISION');o.collision.thickness_outer=.004;o.collision.thickness_inner=.002;o.collision.use_culling=False;o.collision.cloth_friction=.7
for n in ['Kenchoo_Body_CC0_Gaits_PROOF']:collision(bpy.data.objects[n])
me=bpy.data.meshes.new('R68 Floor');me.from_pydata([(-8,-8,0),(8,-8,0),(8,8,0),(-8,8,0)],[],[(0,1,2,3)])
floor=bpy.data.objects.new('R68_Armor_Ground',me);scene.collection.objects.link(floor);floor.hide_render=True;collision(floor)
report={'solver':'Blender 4.4 native CLOTH; no wind/no noise; actual horse plus floor collisions','warm_frames':WARM,'fps':40,'fall_end':73,'last_frame':END,'armor':{}}
for o in objects:
 q=arrays[o.name][0];pin=o.vertex_groups.new(name='R68_Surface_Attachment');ex=o.vertex_groups.new(name='R68_Sewn_Collision_Exclusion')
 # Standing reference: upper armor above the horse's widest trunk line is
 # fastened; the hanging skirts use the inherited distributed heavy goal.
 threshold=1.24 if 'Front' in o.name else 1.16;fixed=np.flatnonzero(q[:,2]>=threshold);free=np.flatnonzero(q[:,2]<threshold)
 assert len(fixed)>15 and len(free)>40
 pin.add(fixed.tolist(),1,'REPLACE');pin.add(free.tolist(),.35,'REPLACE');ex.add(fixed.tolist(),1,'REPLACE')
 m=o.modifiers.new('R68 one shot heavy armor','CLOTH');idx=list(o.modifiers).index(m);bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_move_up(modifier=m.name)
 while list(o.modifiers).index(m)>0:bpy.ops.object.modifier_move_up(modifier=m.name)
 s=m.settings;co=m.collision_settings;s.quality=10;s.mass=7.5/len(q);s.air_damping=5;s.tension_stiffness=2500;s.compression_stiffness=2500;s.shear_stiffness=2500;s.bending_stiffness=80;s.tension_damping=20;s.compression_damping=20;s.shear_damping=20;s.bending_damping=20;s.vertex_group_mass=pin.name;s.pin_stiffness=50;s.effector_weights.all=1;s.effector_weights.wind=0;s.effector_weights.force=0;s.effector_weights.turbulence=0;s.effector_weights.gravity=1
 co.use_collision=True;co.collection=collection;co.distance_min=.022;co.collision_quality=8;co.use_self_collision=True;co.self_distance_min=.006;co.vertex_group_object_collisions=ex.name
 m.point_cache.frame_start=1;m.point_cache.frame_end=END+WARM
 # Capture the actual simulation control mesh before thickness/smoothing.
 for p in o.modifiers:
  if p!=m:p.show_viewport=p.show_render=False
 report['armor'][o.name]={'vertices':len(q),'fixed':len(fixed),'hanging':len(free),'reference_threshold_z':threshold,'mass_kg':7.5,'bending':80,'goal_weight':.35}
raw={n:[] for n in names};started=time.time();scene.frame_start=1;scene.frame_end=END+WARM
for f in range(1,END+WARM+1):
 scene.frame_set(f);bpy.context.view_layer.update()
 for o in objects:
  q=coords(o);assert np.isfinite(q).all() and q.shape==arrays[o.name][0].shape
  if f>=1+WARM:raw[o.name].append(q)
 if f%20==1:print('## native heavy fall',f,round(time.time()-started,1),flush=True)
raw={n:np.array(q) for n,q in raw.items()};np.savez_compressed(W/'armor_native_raw.npz',**raw)
(H/'armor_native.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('## saved actual armor physics',[(n,q.shape,float(q[:,:,2].min())) for n,q in raw.items()],flush=True)
