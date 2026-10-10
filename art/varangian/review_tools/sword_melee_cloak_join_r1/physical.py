"""Coupled sewn native cloth trial on the protected approved body fall.

Loose seam springs join original panels during physics. A rendered bridge is
added only after the coupled solve; its actual contacts/gaps need separate QA.
"""
import bpy,sys,json,numpy as np,time
from pathlib import Path
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
assert REV=='r10' and not (OUT/'manifest.json').exists()
WARMUP=20
assert sha(SOURCE)==SOURCE_SHA
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects[RIG];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0;sc.frame_set(0);bpy.context.view_layer.update()
wrap=bpy.data.objects[WRAP];cape=bpy.data.objects[CAPE];nc=len(wrap.data.vertices)
w=np.load(BASE/'r1/wrap_baseline.npz')['positions'][0];c=np.load(BASE/'r1/cape_baseline.npz')['positions'][0];world=np.concatenate([w,c]);N=len(world)
hem=[693,692,691,690,689,688,687,686,637,588,539,490,441,392,343,294,245,196,147,98,49,0,1470,735,784,833,882,931,980,1029,1078,1127,1176,1225]
def parameter(v):
 d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(v,axis=0),axis=1))];return d/d[-1]
ta=parameter(w[hem]);tb=parameter(c[:41]);matches=[int(np.abs(tb-t).argmin()) for t in ta]
edges=[(i,nc+j) for i,j in zip(hem,matches)]
# Add reciprocal springs so every cape-top vertex is supported, not only34 matches.
edges+= [(hem[int(np.abs(ta-t).argmin())],nc+j) for j,t in enumerate(tb)]
edges=sorted(set(edges));assert len(edges)>40
faces=[list(p.vertices) for p in wrap.data.polygons]+[[nc+i for i in p.vertices] for p in cape.data.polygons]
unpose=(rig.matrix_world@rig.data.bones['spine_03'].matrix_local)@(rig.matrix_world@rig.pose.bones['spine_03'].matrix).inverted()
rest=[unpose@Vector(p) for p in world];mesh=bpy.data.meshes.new('Native sewn wool panels');mesh.from_pydata(rest,edges,faces);mesh.update()
for m in list(wrap.data.materials)+list(cape.data.materials):mesh.materials.append(m)
for p in mesh.polygons:p.material_index=0 if p.index<len(wrap.data.polygons) else len(wrap.data.materials);p.use_smooth=True
o=bpy.data.objects.new('Joined melee cloak | Native sewn panels',mesh);sc.collection.objects.link(o);o.matrix_world=Matrix.Identity(4)
g=o.vertex_groups.new(name='spine_03');g.add(list(range(N)),1,'REPLACE');arm=o.modifiers.new('Neck attachment to original chest','ARMATURE');arm.object=rig
neck=rig.matrix_world@rig.pose.bones['neck_01'].head
pins=[i for i,p in enumerate(world[:nc]) if Vector((p[0]-neck.x,p[1]-neck.y,0)).length<.15 and p[2]>neck.z-.14];assert 8<len(pins)<nc*.5
g=o.vertex_groups.new(name='Native sewn neckline');g.add(pins,1,'REPLACE')
mod=o.modifiers.new('Coupled native wool cloth','CLOTH');s=mod.settings;s.quality=16;s.mass=.2;s.air_damping=3;s.tension_stiffness=30;s.compression_stiffness=30;s.shear_stiffness=20;s.bending_stiffness=.45;s.tension_damping=5;s.compression_damping=5;s.shear_damping=5;s.bending_damping=.6;s.vertex_group_mass=g.name;s.pin_stiffness=1;s.effector_weights.wind=0
s.use_sewing_springs=True;s.sewing_force_max=20
mod.collision_settings.use_collision=True;mod.collision_settings.collision_quality=6;mod.collision_settings.distance_min=.004;mod.collision_settings.use_self_collision=True;mod.collision_settings.self_distance_min=.0015;mod.point_cache.frame_start=-WARMUP;mod.point_cache.frame_end=162
assert mod.point_cache.frame_start==-WARMUP
standing={b.name:(rig.matrix_world@b.matrix).copy() for b in rig.pose.bones}
sc.frame_set(-WARMUP);bpy.context.view_layer.update()
standing_error=max(abs(a-b) for bone in rig.pose.bones for rowa,rowb in zip(rig.matrix_world@bone.matrix,standing[bone.name]) for a,b in zip(rowa,rowb));assert standing_error<1e-7,('Negative frames must preserve original standing pose',standing_error)
targets=['Ground','Varangian_Armour_Torso','Varangian_Armour_BG','Male_Peasant_Arms','CC0_Head_Only','Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Mail','Varangian_Helmet_Coif','Varangian_Core_sword_shield_Weapon','Varangian_Core_sword_shield_Shield']
for name in targets:
 obj=bpy.data.objects[name]
 if not any(m.type=='COLLISION' for m in obj.modifiers):obj.modifiers.new('Coupled cloak actual collider','COLLISION')
 for m in obj.modifiers:
  if m.type=='COLLISION':m.show_viewport=m.show_render=True
 obj.collision.thickness_outer=.003;obj.collision.thickness_inner=.001;obj.collision.cloth_friction=6;obj.collision.use_culling=False
wrap.hide_render=True;cape.hide_render=True
sc.frame_start=-WARMUP;sc.frame_end=162;sc.render.fps=30;sc.gravity=(0,0,-9.81)
record('physics_setup.json',{'source_sha256':SOURCE_SHA,'vertices':N,'source_faces':len(faces),'sewing_edges':edges,'pins':pins,'quality':s.quality,'sewing_force_max':s.sewing_force_max,'collision_targets':targets,'original_body_actions':'preserved','standing_warmup_frames':[-WARMUP,-1],'standing_pose_error_m':standing_error,'warmup_excluded_from_final_clip':True,'world_initial_points_sha256':__import__('hashlib').sha256(world.tobytes()).hexdigest(),'coverage':'Actual configured native solver; not completed physics/visual quality'})
samples=[];start=time.time()
for f in range(-WARMUP,163):
 sc.frame_set(f);bpy.context.view_layer.update();e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();points=np.array([e.matrix_world@v.co for v in me.vertices]);e.to_mesh_clear();assert points.shape==(N,3) and np.isfinite(points).all()
 center=rig.matrix_world@rig.pose.bones['spine_03'].head;maxdist=float(np.linalg.norm(points-np.array(center),axis=1).max())
 if maxdist>2.5:record('physics_failure.json',{'frame':f,'maximum_chest_distance_m':maxdist});raise RuntimeError('Native coupled cloth diverged')
 if f>=0:samples.append(points)
 if f%5==0:record('physics_progress.json',{'frame':f,'maximum_chest_distance_m':maxdist,'seconds':time.time()-start,'status':'solving'});print('NATIVE_SEWN',f,round(time.time()-start,1),flush=True)
modname=mod.name;o.modifiers.remove(mod);o.modifiers.remove(arm);o.vertex_groups.clear();o.parent=turn;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_world=Matrix.Identity(4)
# Renderable zipper shares the exact independently solved boundary positions.
bridge=[];i=j=0
while i<len(hem)-1 or j<40:
 if j==40 or (i<len(hem)-1 and ta[i+1]<=tb[j+1]):face=[hem[i],nc+j,hem[i+1]];i+=1
 else:face=[hem[i],nc+j,nc+j+1];j+=1
 bridge.append(face[::-1])
allfaces=faces+bridge;newmesh=bpy.data.meshes.new('Frozen coupled sewn cloak, continuous rendered seam');newmesh.from_pydata(samples[0].tolist(),[],allfaces);newmesh.update()
for m in mesh.materials:newmesh.materials.append(m)
for p in newmesh.polygons:p.material_index=0 if p.index<len(wrap.data.polygons) else len(wrap.data.materials);p.use_smooth=True
o.data=newmesh;o.shape_key_add(name='Basis')
for f,points in enumerate(samples):
 k=o.shape_key_add(name=f'Joined fitted cloth {f:03}');k.data.foreach_set('co',points.ravel())
 for t,v in ((f-1,0),(f,1),(f+1,0)):k.value=v;k.keyframe_insert('value',frame=t)
for fc in o.data.shape_keys.animation_data.action.fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
o.data.shape_keys.animation_data.action.name='MELEE CLOAK JOIN Native sewn cloth R10'
assert o.data.shape_keys.animation_data.action_slot is not None,'Actual KEY action slot must be bound'
sm=o.modifiers.new('Original wool shell thickness','SOLIDIFY');old=next(m for m in wrap.modifiers if m.type=='SOLIDIFY')
for a in ('thickness','offset','use_even_offset','use_rim','material_offset','material_offset_rim'):setattr(sm,a,getattr(old,a))
for name in targets:
 for m in bpy.data.objects[name].modifiers:
  if m.type=='COLLISION':m.show_viewport=m.show_render=False
sc.frame_start=0;sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;candidate=OUT/'Varangian_Sword_Melee_Joined_Cloak_R10.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
np.savez_compressed(OUT/'joined_samples.npz',positions=np.array(samples),bridge=np.array(bridge),hem=np.array(hem))
record('manifest.json',{'source':str(SOURCE),'source_sha256':SOURCE_SHA,'candidate':candidate.name,'candidate_sha256':sha(candidate),'parent_physics_scene_sha256':sha(candidate),'frames':[0,162],'fps':30,'state':'PROPOSED','author_review':'pending','garment':o.name,'original_wrap_vertices':nc,'seam':hem,'cape_seam_count':41,'bridge_faces':len(bridge),'cloth_method':'Fresh coupled native cloth with twenty standing warm-up frames excluded from final clip, loose sewing springs, original neckline/body/gear/floor collisions; frozen native samples, correctly wound rendered zipper seam. Original body/release/shield/blood curves unchanged.','joined_samples_sha256':sha(OUT/'joined_samples.npz'),'game_installed':False})
record('physics_progress.json',{'frame':162,'seconds':time.time()-start,'status':'frozen_pending_checks'})
print('COUPLED_CLOTH_SAVED',sha(candidate),flush=True)
