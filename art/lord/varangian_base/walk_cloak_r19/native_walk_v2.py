"""Use native animation-driven colliders and pre-keyed neckline on original clock."""
import bpy,sys,math,json,hashlib,time
from pathlib import Path
from mathutils import Vector,Matrix
import numpy as np
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path.insert(0,str(repo/'art/tools'))
import gear_kit as gk
source=Path(bpy.data.filepath);prepared=json.loads(Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r19/prepared_v3/report.json').read_text());assert hashlib.sha256(source.read_bytes()).hexdigest()==prepared['candidate_sha256']
out=Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r19/native_v2');assert not out.exists();out.mkdir(parents=True)
scene=bpy.context.scene;scene.frame_set(0);bpy.context.view_layer.update();old=bpy.data.objects['Lord_R19_Walk_Pattern'];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
initial=np.load('C:/CodexArtBackups/lord-varangian/walk_cloak_r19/prepared_v3/initial.npz');positions=initial['positions'];faces=initial['faces'];pins=initial['pins'].tolist();N=len(positions);cols=37;rows=29
# Refit only changed edge neighborhood against actual equipped body/collar.
from mathutils.bvhtree import BVHTree
bv=[];bt=[]
for n in ['Male_Peasant_Body','Male_Peasant_Arms','Varangian_Armour_Torso','CC0_Head_Only','Lord_R14_Lamellar_Torso','Lord_R17_Neck_and_Upper_Chest_Guard','Lord_Helmet_Cylinder.001']:
 q,tr=gk.world_mesh(bpy.data.objects[n]);offset=len(bv);bv.extend(q.tolist());bt.extend((tr+offset).tolist())
tree=BVHTree.FromPolygons(bv,bt,all_triangles=True)
for row in range(1,5):
 for col in range(33,37):
  i=row*cols+col;p=Vector(positions[i]);center=Vector((.005,.04,p.z));delta=p-center;radius=delta.length;direction=delta.normalized();origin=center.copy();travel=0.;outer=0.
  for k in range(32):
   hit,normal,face,dist=tree.ray_cast(origin,direction,.44-travel)
   if hit is None:break
   travel+=(hit-origin).length;outer=max(outer,travel);origin=hit+direction*.00012;travel+=.00012
  if outer and radius<outer+.012:positions[i]=center+direction*(outer+.012)
np.savez_compressed(out/'effective_initial.npz',positions=positions,faces=faces,pins=np.asarray(pins))
mesh=bpy.data.meshes.new('R19 continuous cloak fitted profile');mesh.from_pydata(positions.tolist(),[],faces.tolist());mesh.update();mesh.materials.append(old.data.materials[0]);uv=mesh.uv_layers.new(name='UVMap')
for p in mesh.polygons:
 p.use_smooth=True
 for li,vi in zip(p.loop_indices,p.vertices):uv.data[li].uv=(vi%cols/(cols-1),1-(vi//cols)/(rows-1))
cape=bpy.data.objects.new('Lord_R19_Animated_Collision_Native_Cloak',mesh);scene.collection.objects.link(cape);pin=cape.vertex_groups.new(name='R19 chest-sewn neckline only');pin.add(pins,1,'REPLACE')
cape.shape_key_add(name='Fixed fitted Basis');flat=cape.shape_key_add(name='Measured flat rest');flat.value=0;grid=positions.reshape(rows,cols,3);z=0.
for r in range(rows):
 arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(grid[r],axis=0),axis=1))];arc-=arc[-1]/2
 if r:z-=float(np.linalg.norm(grid[r]-grid[r-1],axis=1).mean())
 for j in range(cols):flat.data[r*cols+j].co=(arc[j],0,z)
# Exact whole-action60Hz clock; original30Hz walk action remains unchanged.
from pathlib import Path
sys.path.insert(0,str(repo/'art/reference_workflow/checks'))
import compare_preservation as cp
original_action=rig.animation_data.action;clock=original_action.copy();clock.name='Lord R19 native60Hz walk clock'
for fc in cp.action_curves(clock):
 for key in fc.keyframe_points:
  key.co.x*=2;key.handle_left.x*=2;key.handle_right.x*=2
 cycle=fc.modifiers.new('CYCLES');cycle.mode_before='REPEAT';cycle.mode_after='REPEAT'
rig.animation_data.action=clock;rig.animation_data.action_slot=clock.slots[0];scene.render.fps=60
T0=rig.matrix_world@rig.pose.bones['spine_03'].matrix;bound=[T0.inverted()@Vector(positions[i]) for i in pins];native_start=0;native_end=360
body_frames={}
for f in range(native_start,native_end+1):
 scene.frame_set(f);bpy.context.view_layer.update();T=rig.matrix_world@rig.pose.bones['spine_03'].matrix
 key=cape.shape_key_add(name=f'Sewn targets {f}');
 for i,p in zip(pins,bound):key.data[i].co=T@p
 key.value=0;key.keyframe_insert('value',frame=f-1);key.value=1;key.keyframe_insert('value',frame=f);key.value=0;key.keyframe_insert('value',frame=f+1)
 if f>=240:body_frames[f]={b.name:[list(row) for row in b.matrix] for b in rig.pose.bones}
for layer in cape.data.shape_keys.animation_data.action.layers:
 for strip in layer.strips:
  for bag in strip.channelbags:
   for fc in bag.fcurves:
    for k in fc.keyframe_points:k.interpolation='LINEAR'
names=['Male_Peasant_Body','Male_Peasant_Arms','Male_Peasant_Legs','Varangian_Armour_Torso','Varangian_Armour_BG','CC0_Head_Only','Varangian_Armour_Throat','Lord_R14_Lamellar_Torso','Lord_R14_Belt','Lord_R14_Waist_Cushion','Lord_R12_Articulated_Lamellar_Skirt','Lord_R17_Neck_and_Upper_Chest_Guard','Lord_Helmet_Cylinder.001']
coll=bpy.data.collections.new('R19 actual native animated collider collection');scene.collection.children.link(coll);colliders=[]
for n in names:
 src=bpy.data.objects[n];ob=src.copy();ob.name='R19 active collider '+n;coll.objects.link(ob);ob.hide_render=True;ob.hide_viewport=False;ob.hide_set(False);ob.display_type='WIRE'
 for mod in list(ob.modifiers):
  if mod.type=='COLLISION':ob.modifiers.remove(mod)
 ob.modifiers.new('R19 enabled actual animated collision','COLLISION');ob.collision.thickness_outer=.003;ob.collision.thickness_inner=.001;ob.collision.cloth_friction=.05;ob.collision.use_culling=False;colliders.append(ob)
cloth=cape.modifiers.new('R19 true native whole-garment Cloth','CLOTH');s=cloth.settings;s.quality=20;s.mass=.035;s.air_damping=1;s.tension_stiffness=s.compression_stiffness=s.shear_stiffness=18;s.bending_stiffness=.0125;s.tension_damping=s.compression_damping=s.shear_damping=3;s.bending_damping=.08;s.vertex_group_mass=pin.name;s.pin_stiffness=1;s.rest_shape_key=None;s.use_dynamic_mesh=False
for prop in s.effector_weights.bl_rna.properties:
 if prop.type=='FLOAT' and not prop.is_readonly:setattr(s.effector_weights,prop.identifier,1 if prop.identifier in ['all','gravity'] else 0)
fields=bpy.data.collections.new('R19 isolated steady headwind');scene.collection.children.link(fields)
bpy.ops.object.effector_add(type='WIND',location=(0,-2,1),rotation=(math.radians(-90),0,0));wind=bpy.context.object;wind.name='Lord R19 steady front-to-back headwind'
for collection in list(wind.users_collection):collection.objects.unlink(wind)
fields.objects.link(wind);wind.field.shape='PLANE';wind.field.strength=30;wind.field.noise=0;wind.field.flow=0;s.effector_weights.collection=fields;s.effector_weights.wind=1
c=cloth.collision_settings;c.collection=coll;c.use_collision=True;c.collision_quality=10;c.distance_min=.004;c.use_self_collision=True;c.self_distance_min=.002;c.self_friction=2
cloth.point_cache.frame_start=native_start;cloth.point_cache.frame_end=native_end;scene.gravity=(0,0,-9.81);scene.frame_start=native_start;scene.frame_end=native_end
old.hide_render=True;old.hide_set(True)
scene.frame_set(native_start);bpy.context.view_layer.update();bpy.ops.wm.save_as_mainfile(filepath=str(out/'Native_Setup.blend'),compress=True)
raw=[];observations=[];started=time.monotonic()
for f in range(native_start,native_end+1):
 scene.frame_set(f);bpy.context.view_layer.update();v,t=gk.world_mesh(cape);assert v.shape==positions.shape and np.isfinite(v).all();raw.append(v.copy())
 assert time.monotonic()-started<600,'R19 solve exceeded ten-minute bound'
 if f%30==0:
  step=float(np.linalg.norm(raw[-1]-raw[-2],axis=1).max()) if len(raw)>1 else 0.;change=float(np.linalg.norm(v-raw[0],axis=1).max());row=dict(frame=f,maximum_step_m=step,change_from_start_m=change,back_extent_m=float(v[:,1].max()),hem_z_m=float(v[:,2].min()));observations.append(row);np.savez_compressed(out/'latest.npz',positions=v,frame=f);np.savez_compressed(out/'checkpoint.npz',positions=np.asarray(raw),frames=np.arange(native_start,f+1));(out/'progress.json').write_text(json.dumps(observations,indent=2));print('## R19 native V2 progress',json.dumps(row),flush=True)
  if f==30:assert change>.0005,'Native no-motion regression'
  assert step<.1,'Unstable native cloth step'
np.savez_compressed(out/'native_samples.npz',positions=np.asarray(raw),review_positions=np.asarray(raw[240:]),frames=np.arange(native_start,native_end+1),faces=faces,pins=np.asarray(pins))
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene;old=bpy.data.objects['Lord_R19_Walk_Pattern'];old.hide_render=True;old.hide_set(True)
dm=bpy.data.meshes.new('R19 native idle replay');dm.from_pydata(raw[240].tolist(),[],faces.tolist());dm.update();dm.materials.append(old.data.materials[0]);uv=dm.uv_layers.new(name='UVMap')
for p in dm.polygons:
 p.use_smooth=True
 for li,vi in zip(p.loop_indices,p.vertices):uv.data[li].uv=(vi%cols/(cols-1),1-(vi//cols)/(rows-1))
display=bpy.data.objects.new('Lord_R19_Idle_Native_Cloth_Replay',dm);scene.collection.objects.link(display);display.shape_key_add(name='Basis')
for i,v in enumerate(raw[240:]):
 key=display.shape_key_add(name=f'Native frame {240+i}');key.data.foreach_set('co',v.ravel());key.value=0;key.keyframe_insert('value',frame=239+i);key.value=1;key.keyframe_insert('value',frame=240+i);key.value=0;key.keyframe_insert('value',frame=241+i)
for layer in display.data.shape_keys.animation_data.action.layers:
 for strip in layer.strips:
  for bag in strip.channelbags:
   for fc in bag.fcurves:
    for k in fc.keyframe_points:k.interpolation='LINEAR'
solid=display.modifiers.new('R19 two millimetre cloth','SOLIDIFY');solid.thickness=.002;solid.offset=0
scene.frame_set(240);bpy.context.view_layer.update();scene.frame_start=240;scene.frame_end=360;scene.render.fps=60;candidate=out/'Lord_Armed_Walk_R19_NATIVE.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
result=dict(status='WIP needs saved contacts/visual review',source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),candidate=str(candidate),candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),frames=[240,360],fps=60,native_steps=len(raw),warmup_frames=240,colliders=names,cloth_vertices=N,neck_pins=len(pins),observations=observations,wind_noise=False,headwind=dict(strength=30,direction=[0,1,0],noise=0,isolated=True),scope='Actual animated original colliders; original body/rig/actions unchanged. New native cloak only; loop/contacts/author review still pending. No sprites/install.')
(out/'report.json').write_text(json.dumps(result,indent=2));print('## R19 V2 saved',str(candidate),flush=True)
