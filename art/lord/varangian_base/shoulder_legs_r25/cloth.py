"""Fresh native whole-cape simulation against the actual corrected equipped walk."""
import bpy,json,sys,hashlib,math,time
from pathlib import Path
import numpy as np
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/reference_workflow/checks')]
import gear_kit as gk,compare_preservation as cp
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);source=Path(bpy.data.filepath);fit=json.loads(Path('C:/CodexArtBackups/lord-varangian/shoulder_legs_r25/arm_v1/report.json').read_text());assert cp.sha_file(source)==fit['candidate_sha256']
scene=bpy.context.scene;scene.frame_set(240);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];old=bpy.data.objects['Lord_R19_Idle_Native_Cloth_Replay'];old.modifiers[0].show_viewport=False;positions,_=gk.world_mesh(old);old.modifiers[0].show_viewport=True;faces=[tuple(p.vertices) for p in old.data.polygons];N=len(positions);cols=37;rows=29;assert N==cols*rows;pins=np.arange(cols);initial=positions.copy()
# INPUT-only separation of the free sheet from the former sleeve/bracer contact.
# The exact sewn neckline stays fixed. No simulation result is projected/filtered.
for i in range(N):initial[i,1]+=.02*min(1,(i//cols)/5)
np.savez_compressed(out/'initial.npz',source_positions=positions,positions=initial,faces=np.asarray(faces),pins=pins)
def clock(ob):
 original=ob.animation_data.action;result=original.copy();result.name=original.name+' R25 native warmup'
 for fc in cp.action_curves(result):
  values=[fc.evaluate(240+f%120) for f in range(361)]
  for m in list(fc.modifiers):fc.modifiers.remove(m)
  fc.keyframe_points.clear();fc.keyframe_points.add(361);fc.keyframe_points.foreach_set('co',np.column_stack([np.arange(361),values]).ravel())
  for k in fc.keyframe_points:k.interpolation='LINEAR'
  fc.update()
 ob.animation_data.action=result;ob.animation_data.action_slot=result.slots[0]
clock(rig);clock(bpy.data.objects['Lord_Mace']);scene.render.fps=60;scene.frame_set(0);bpy.context.view_layer.update()
mesh=bpy.data.meshes.new('R25 continuous cloth pattern');mesh.from_pydata(initial.tolist(),[],faces);mesh.update();mesh.materials.append(old.data.materials[0]);uv=mesh.uv_layers.new(name='UVMap')
for p in mesh.polygons:
 p.use_smooth=True
 for li,vi in zip(p.loop_indices,p.vertices):uv.data[li].uv=(vi%cols/(cols-1),1-vi//cols/(rows-1))
cape=bpy.data.objects.new('Lord_R25_Native_Cape',mesh);scene.collection.objects.link(cape);pin=cape.vertex_groups.new(name='Actual neckline sewn only');pin.add(pins.tolist(),1,'REPLACE');cape.shape_key_add(name='Initial fitted drape');flat=cape.shape_key_add(name='Flat cloth rest');grid=initial.reshape(rows,cols,3);z=0
for r in range(rows):
 arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(grid[r],axis=0),axis=1))];arc-=arc[-1]/2
 if r:z-=float(np.linalg.norm(grid[r]-grid[r-1],axis=1).mean())
 for j in range(cols):flat.data[r*cols+j].co=(arc[j],0,z)
T0=rig.matrix_world@rig.pose.bones['spine_03'].matrix;bound=[T0.inverted()@Vector(initial[i]) for i in pins]
for f in range(361):
 scene.frame_set(f);bpy.context.view_layer.update();T=rig.matrix_world@rig.pose.bones['spine_03'].matrix;key=cape.shape_key_add(name=f'Sewn target {f}')
 for i,p in zip(pins,bound):key.data[int(i)].co=T@p
 for t,val in [(f-1,0),(f,1),(f+1,0)]:key.value=val;key.keyframe_insert('value',frame=t)
for fc in cp.action_curves(cape.data.shape_keys.animation_data.action):
 for k in fc.keyframe_points:k.interpolation='LINEAR'
names=['Male_Peasant_Arms','Male_Peasant_Legs','Varangian_Armour_BG','Lord_R14_Lamellar_Torso','Lord_R14_Belt','Lord_R14_Waist_Cushion','Lord_R12_Articulated_Lamellar_Skirt','Lord_R17_Neck_and_Upper_Chest_Guard','Lord_Helmet_Cylinder.001']
coll=bpy.data.collections.new('R25 corrected actual animated collision collection');scene.collection.children.link(coll)
for n in names:
 src=bpy.data.objects[n];ob=src.copy();ob.name='R25 collider '+n;coll.objects.link(ob);ob.hide_render=True;ob.hide_viewport=False;ob.hide_set(False)
 for m in list(ob.modifiers):
  if m.type=='COLLISION':ob.modifiers.remove(m)
 ob.modifiers.new('R25 enabled actual collision','COLLISION');ob.collision.thickness_outer=.003;ob.collision.thickness_inner=.001;ob.collision.cloth_friction=.05;ob.collision.use_culling=False
cloth=cape.modifiers.new('R25 whole-garment native cloth','CLOTH');s=cloth.settings;s.quality=20;s.mass=.035;s.air_damping=1;s.tension_stiffness=s.compression_stiffness=s.shear_stiffness=18;s.bending_stiffness=.006;s.tension_damping=s.compression_damping=s.shear_damping=3;s.bending_damping=.08;s.vertex_group_mass=pin.name;s.pin_stiffness=1;s.rest_shape_key=flat;s.use_dynamic_mesh=False
for prop in s.effector_weights.bl_rna.properties:
 if prop.type=='FLOAT' and not prop.is_readonly:setattr(s.effector_weights,prop.identifier,1 if prop.identifier in ['all','gravity'] else 0)
fields=bpy.data.collections.new('R25 steady headwind only');scene.collection.children.link(fields);bpy.ops.object.effector_add(type='WIND',location=(0,-2,1),rotation=(math.radians(-90),0,0));wind=bpy.context.object;wind.name='R25 headwind, no gust/noise'
for collection in list(wind.users_collection):collection.objects.unlink(wind)
fields.objects.link(wind);wind.field.shape='PLANE';wind.field.strength=30;wind.field.noise=0;wind.field.flow=0;s.effector_weights.collection=fields;s.effector_weights.wind=1
c=cloth.collision_settings;c.collection=coll;c.use_collision=True;c.collision_quality=10;c.distance_min=.004;c.use_self_collision=True;c.self_distance_min=.002;c.self_friction=2;cloth.point_cache.frame_start=0;cloth.point_cache.frame_end=360;scene.gravity=(0,0,-9.81);scene.frame_start=0;scene.frame_end=360;old.hide_render=True;old.hide_set(True)
scene.frame_set(0);bpy.context.view_layer.update();bpy.ops.wm.save_as_mainfile(filepath=str(out/'Native_Setup.blend'),compress=True)
raw=[];observations=[];started=time.monotonic()
for f in range(361):
 scene.frame_set(f);bpy.context.view_layer.update();v,t=gk.world_mesh(cape);assert v.shape==initial.shape and np.isfinite(v).all();raw.append(v.copy());assert time.monotonic()-started<600,'Bounded cloth solve exceeded10minutes'
 if f%30==0:
  step=float(np.linalg.norm(raw[-1]-raw[-2],axis=1).max()) if len(raw)>1 else 0;row=dict(frame=f,step_m=step,hem_z=float(v[:,2].min()),back_extent=float(v[:,1].max()));observations.append(row);np.savez_compressed(out/'checkpoint.npz',positions=np.asarray(raw),frame=f);(out/'progress.json').write_text(json.dumps(observations,indent=2));print('## R25 true native cloth',json.dumps(row),flush=True);assert step<.1,'Unstable native cloth step'
np.savez_compressed(out/'native_samples.npz',positions=np.asarray(raw),review_positions=np.asarray(raw[240:]),faces=np.asarray(faces),pins=pins)
# Reopen the exact protected actor; add replay only, so warmup clocks never leak.
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene;old=bpy.data.objects['Lord_R19_Idle_Native_Cloth_Replay'];old.hide_render=True;old.hide_set(True);dm=bpy.data.meshes.new('R25 verified native cape replay');dm.from_pydata(raw[240].tolist(),[],faces);dm.update();dm.materials.append(old.data.materials[0]);uv=dm.uv_layers.new(name='UVMap')
for p in dm.polygons:
 p.use_smooth=True
 for li,vi in zip(p.loop_indices,p.vertices):uv.data[li].uv=(vi%cols/(cols-1),1-vi//cols/(rows-1))
display=bpy.data.objects.new('Lord_R25_Native_Cape_Replay',dm);scene.collection.objects.link(display);display.shape_key_add(name='Basis')
for i,v in enumerate(raw[240:]):
 key=display.shape_key_add(name=f'Native {240+i}');key.data.foreach_set('co',v.ravel())
 for f,val in [(239+i,0),(240+i,1),(241+i,0)]:key.value=val;key.keyframe_insert('value',frame=f)
for fc in cp.action_curves(display.data.shape_keys.animation_data.action):
 for k in fc.keyframe_points:k.interpolation='LINEAR'
solid=display.modifiers.new('R25 two millimetre cloth','SOLIDIFY');solid.thickness=.002;solid.offset=0;scene.frame_start=240;scene.frame_end=360;scene.render.fps=60;scene.frame_set(240);bpy.context.view_layer.update();candidate=out/'Lord_R25_Walk_Native_Cape.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
(out/'report.json').write_text(json.dumps(dict(status='WIP needs reopened contacts and full visual review',source=str(source),source_sha256=cp.sha_file(source),candidate=str(candidate),candidate_sha256=cp.sha_file(candidate),native_steps=361,warmup=240,colliders=names,wind=dict(strength=30,direction=[0,1,0],noise=0),cloth_rest='Measured flat cloth, not frozen curved drape',observations=observations,review_wrap_gap_m=float(np.linalg.norm(raw[240]-raw[-1],axis=1).max())),indent=2));print('## R25 new cape saved',candidate,flush=True)
