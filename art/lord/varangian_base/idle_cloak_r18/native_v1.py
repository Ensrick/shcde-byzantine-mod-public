"""Cloak-only native idle solve with actual moving body/collar collision surfaces."""
import bpy,sys,math,json,hashlib,time
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path.insert(0,str(repo/'art/tools'))
import gear_kit as gk
source=Path(bpy.data.filepath);assert hashlib.sha256(source.read_bytes()).hexdigest()=='68d7d26878dc8403acedd355b2e8d1c3803426d9ef7018e42d16518dbf83daa8'
out=Path('C:/CodexArtBackups/lord-varangian/idle_cloak_r18/native_v1');assert not out.exists();out.mkdir(parents=True)
original=bpy.context.scene;original.frame_set(660);bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];old=bpy.data.objects['Lord_R16_Close_Back_Cloak'];mat=old.data.materials[0]
old.modifiers['R16 two millimetre fabric'].show_viewport=False
start_v,start_t=gk.world_mesh(old);assert len(start_v)==1073
old.modifiers['R16 two millimetre fabric'].show_viewport=True
names=['Male_Peasant_Body','Male_Peasant_Arms','Male_Peasant_Legs','Varangian_Armour_Torso','Varangian_Armour_BG','CC0_Head_Only','Varangian_Armour_Throat','Lord_R14_Lamellar_Torso','Lord_R14_Belt','Lord_R14_Waist_Cushion','Lord_R12_Articulated_Lamellar_Skirt','Lord_R17_Neck_and_Upper_Chest_Guard','Lord_Helmet_Cylinder.001']
samples={n:[] for n in names};topology={};chest=[];body_observations=[]
for tick in range(181):
 original.frame_set(660+tick);bpy.context.view_layer.update()
 for n in names:
  v,t=gk.world_mesh(bpy.data.objects[n]);samples[n].append(v.copy())
  if n in topology:assert np.array_equal(topology[n],t),('Changing body topology',n,tick)
  else:topology[n]=t.copy()
 chest.append(rig.matrix_world@rig.pose.bones['spine_03'].matrix)
 body_observations.append({b.name:[list(row) for row in b.matrix] for b in rig.pose.bones})
original.frame_set(660);bpy.context.view_layer.update()
combined=[];combined_t=[]
for n in names:
 q=samples[n][0];offset=len(combined);combined.extend(q.tolist());combined_t.extend((topology[n]+offset).tolist())
body=BVHTree.FromPolygons(combined,combined_t,all_triangles=True)
# Local smoothing of folded upper mantle only; preserve the hanging lower sheet.
rows,cols=29,37;grid=start_v.reshape(rows,cols,3).copy();initial=grid.copy()
for iteration in range(12):
 prior=grid.copy()
 for r in range(1,7):
  for j in range(1,cols-1):grid[r,j]=.7*prior[r,j]+.075*(prior[r-1,j]+prior[r+1,j]+prior[r,j-1]+prior[r,j+1])
fitted=0
for r in range(9):
 for j in range(cols):
  p=Vector(grid[r,j]);center=Vector((.005,.04,p.z));delta=p-center;distance=delta.length;d=delta.normalized();origin=center.copy();travel=0.;outer=0.
  for k in range(32):
   hit,n,face,dist=body.ray_cast(origin,d,.44-travel)
   if hit is None:break
   travel+=(hit-origin).length;outer=max(outer,travel);origin=hit+d*.00012;travel+=.00012
  if outer and distance<outer+.012:grid[r,j]=center+d*(outer+.012);fitted+=1
initial_fitted=grid.reshape(-1,3).copy();faces=[tuple(p.vertices) for p in old.data.polygons]
mesh=bpy.data.meshes.new('R18 continuous fitted mantle and cape');mesh.from_pydata(initial_fitted.tolist(),[],faces);mesh.update();uv=mesh.uv_layers.new(name='UVMap')
for p in mesh.polygons:
 p.use_smooth=True
 for li,vi in zip(p.loop_indices,p.vertices):uv.data[li].uv=(vi%cols/(cols-1),1-(vi//cols)/(rows-1))
mesh.materials.append(mat)
sim=bpy.data.scenes.new('R18 isolated actual moving idle cloth');bpy.context.window.scene=sim;sim.render.fps=60
collection=bpy.data.collections.new('R18 actual equipped collision surfaces');sim.collection.children.link(collection)
colliders={}
for n in names:
 m=bpy.data.meshes.new('R18 surface '+n);m.from_pydata(samples[n][0].tolist(),[],topology[n].tolist());m.update();ob=bpy.data.objects.new('R18 actual collider '+n,m);collection.objects.link(ob);ob.hide_render=True
 ob.modifiers.new('R18 enabled native collision','COLLISION');ob.collision.thickness_outer=.003;ob.collision.thickness_inner=.001;ob.collision.cloth_friction=.05;ob.collision.use_culling=False;colliders[n]=ob
cape=bpy.data.objects.new('Lord_R18_Native_Idle_Cloak',mesh);sim.collection.objects.link(cape);pins=list(range(cols));pin=cape.vertex_groups.new(name='R18 neckline sewn to chest');pin.add(pins,1,'REPLACE')
base=cape.shape_key_add(name='Fitted basis');flat=cape.shape_key_add(name='Unfolded measured fabric rest');flat.value=0
z=0.
for r in range(rows):
 arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(grid[r],axis=0),axis=1))];arc-=arc[-1]/2
 if r:z-=float(np.linalg.norm(grid[r]-grid[r-1],axis=1).mean())
 for j in range(cols):flat.data[r*cols+j].co=(arc[j],0,z)
target=cape.shape_key_add(name='Animated sewn neckline target');target.value=1
cloth=cape.modifiers.new('R18 full mantle native Cloth','CLOTH');s=cloth.settings;s.quality=10;s.mass=.035;s.air_damping=1;s.tension_stiffness=s.compression_stiffness=s.shear_stiffness=18;s.bending_stiffness=.0125;s.tension_damping=s.compression_damping=s.shear_damping=3;s.bending_damping=.08;s.vertex_group_mass=pin.name;s.pin_stiffness=1;s.rest_shape_key=flat;s.use_dynamic_mesh=False
for prop in s.effector_weights.bl_rna.properties:
 if prop.type=='FLOAT' and not prop.is_readonly:setattr(s.effector_weights,prop.identifier,1 if prop.identifier in ['all','gravity'] else 0)
c=cloth.collision_settings;c.collection=collection;c.use_collision=True;c.collision_quality=6;c.distance_min=.004;c.use_self_collision=True;c.self_distance_min=.002;c.self_friction=2
WARM=420;END=600;cloth.point_cache.frame_start=1;cloth.point_cache.frame_end=END;sim.frame_start=1;sim.frame_end=END;sim.gravity=(0,0,-9.81)
inverse=chest[0].inverted();bound=[inverse@Vector(initial_fitted[i]) for i in pins]
raw=[];observations=[];started=time.monotonic()
np.savez_compressed(out/'initial.npz',positions=initial_fitted,faces=np.asarray(faces),source_positions=start_v,pins=np.asarray(pins))
for clock in range(1,END+1):
 phase=0 if clock<=60 else ((clock-WARM)%180 if clock<WARM else clock-WARM)
 for n,ob in colliders.items():ob.data.vertices.foreach_set('co',samples[n][phase].ravel());ob.data.update()
 for i,p in zip(pins,bound):target.data[i].co=chest[phase]@p
 sim.frame_set(clock);bpy.context.view_layer.update();v,t=gk.world_mesh(cape);assert v.shape==initial_fitted.shape and np.isfinite(v).all();raw.append(v.copy())
 assert time.monotonic()-started<600,'R18 native solve exceeded ten-minute bound'
 if clock%30==0:
  step=float(np.linalg.norm(raw[-1]-raw[-2],axis=1).max()) if len(raw)>1 else 0.
  row=dict(clock=clock,source_phase=phase,maximum_step_m=step,back_extent_m=float(v[:,1].max()),hem_height_m=float(v[:,2].min()));observations.append(row)
  np.savez_compressed(out/'latest.npz',positions=v,clock=clock);(out/'progress.json').write_text(json.dumps(observations,indent=2));print('## R18 native progress',json.dumps(row),flush=True)
  assert step<.1,'R18 unstable native fabric step'
np.savez_compressed(out/'native_samples.npz',positions=np.asarray(raw),faces=np.asarray(faces),review_positions=np.asarray(raw[WARM-1:]),source_frames=np.arange(660,841),pins=np.asarray(pins))
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene;scene.frame_set(660);bpy.context.view_layer.update()
old=bpy.data.objects['Lord_R16_Close_Back_Cloak'];old.hide_render=True;old.hide_set(True)
display_mesh=bpy.data.meshes.new('R18 complete native idle replay');display_mesh.from_pydata(raw[WARM-1].tolist(),[],faces);display_mesh.update();display_mesh.materials.append(old.data.materials[0]);uv=display_mesh.uv_layers.new(name='UVMap')
for p in display_mesh.polygons:
 p.use_smooth=True
 for li,vi in zip(p.loop_indices,p.vertices):uv.data[li].uv=(vi%cols/(cols-1),1-(vi//cols)/(rows-1))
display=bpy.data.objects.new('Lord_R18_Idle_Native_Cloth_Replay',display_mesh);scene.collection.objects.link(display);display.shape_key_add(name='Basis')
for i,v in enumerate(raw[WARM-1:]):
 key=display.shape_key_add(name=f'Native frame {660+i}');key.data.foreach_set('co',v.ravel());key.value=0;key.keyframe_insert('value',frame=659+i);key.value=1;key.keyframe_insert('value',frame=660+i);key.value=0;key.keyframe_insert('value',frame=661+i)
action=display.data.shape_keys.animation_data.action
for layer in action.layers:
 for strip in layer.strips:
  for bag in strip.channelbags:
   for fc in bag.fcurves:
    for key in fc.keyframe_points:key.interpolation='LINEAR'
solid=display.modifiers.new('R18 two millimetre fabric','SOLIDIFY');solid.thickness=.002;solid.offset=0
scene.frame_set(660);bpy.context.view_layer.update();candidate=out/'Lord_Idle_Cloak_R18_NATIVE.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
result=dict(status='WIP - needs saved/contact/visual review',source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),candidate=str(candidate),candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),frames=[660,840],fps=60,warmup_frames=WARM,native_steps=END,colliders=names,cloth_vertices=len(initial_fitted),neck_pins=len(pins),initial_fitted_vertices=fitted,initial_mantle_maximum_change_m=float(np.linalg.norm(initial_fitted-start_v,axis=1).max()),observations=observations,wind_noise=False,body_changes=False,scope='Native cloth over original approved idle. No posing, animation-key replacement, game export or installation. Loop closure/contacts/visual approval pending.')
(out/'report.json').write_text(json.dumps(result,indent=2));print('## R18 native candidate',json.dumps(result),flush=True)
