"""Isolated native Bullet shield, pivot-tethered at its forearm grip."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from intake import *
import bpy,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(R/'art/tools'))
import gear_kit as gk
bpy.ops.wm.open_mainfile(filepath=str(S));s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
visible=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and 'Cataphract_Round_' in o.name]
assert len(visible)==3;board=next(o for o in visible if '_board_' in o.name);grip=next(o for o in visible if '_grip_' in o.name)
vertices=[];faces=[]
for o in visible:
 v,t=gk.world_mesh(o);faces.extend((t+len(vertices)).tolist());vertices.extend(v.tolist())
points=np.array(vertices);center=Vector(points.mean(0));mesh=bpy.data.meshes.new('R71 centered physical shield');mesh.from_pydata((points-np.array(center)).tolist(),[],faces);proxy=bpy.data.objects.new('R71_Shield_Collision',mesh);s.collection.objects.link(proxy);proxy.location=center;proxy.rotation_mode='QUATERNION';proxy.hide_render=True
gv,_=gk.world_mesh(grip);pivot=Vector(gv.mean(0));arm=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix;local=arm.inverted()@pivot
for o in list(s.objects):
 if o.rigid_body:
  bpy.context.view_layer.objects.active=o;bpy.ops.rigidbody.object_remove()
if s.rigidbody_world:bpy.ops.rigidbody.world_remove()
bpy.context.view_layer.update()
def rb(o,kind,shape):
 bpy.ops.object.select_all(action='DESELECT');o.hide_set(False);o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.rigidbody.object_add(type=kind);b=o.rigid_body;b.collision_shape=shape;b.use_margin=True;b.collision_margin=.002;b.friction=.6;b.restitution=.015;return b
bpy.context.view_layer.update()
b=rb(proxy,'ACTIVE','CONVEX_HULL');b.mass=3.5;b.linear_damping=.2;b.angular_damping=.25
for f,val in [(1,True),(14,True),(15,False)]:b.kinematic=val;b.keyframe_insert('kinematic',frame=f)
pm=bpy.data.meshes.new('R71 physical forearm point');pm.from_pydata([(-.001,0,0),(.001,0,0),(0,.001,0),(0,0,.001)],[],[(0,1,2),(0,1,3),(1,2,3),(2,0,3)])
anchor=bpy.data.objects.new('R71_Forearm_Grip_Driver',pm);s.collection.objects.link(anchor);anchor.hide_render=True;anchor.location=pivot;rb(anchor,'PASSIVE','CONVEX_HULL').kinematic=True
for f in range(1,401):
 s.frame_set(min(f,193));bpy.context.view_layer.update();anchor.location=(rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix)@local;anchor.keyframe_insert('location',frame=f)
for f in range(1,15):
 s.frame_set(f);bpy.context.view_layer.update();proxy.matrix_world=bpy.data.objects['Cataphract_Shield'].matrix_world@bpy.data.objects['Cataphract_Shield'].matrix_world.inverted() if False else proxy.matrix_world
for fc in anchor.animation_data.action.fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
s.frame_set(1);joint=bpy.data.objects.new('R71_Forearm_Physical_Point',None);s.collection.objects.link(joint);joint.location=pivot;bpy.context.view_layer.objects.active=joint;bpy.ops.rigidbody.constraint_add();con=joint.rigid_body_constraint;con.type='POINT';con.object1=anchor;con.object2=proxy;con.disable_collisions=True
me=bpy.data.meshes.new('R71 physical ground');me.from_pydata([(-12,-12,0),(12,-12,0),(12,12,0),(-12,12,0)],[],[(0,1,2,3)]);floor=bpy.data.objects.new('R71_Ground',me);s.collection.objects.link(floor);floor.hide_render=True;rb(floor,'PASSIVE','MESH')
colliders=['Kenchoo_Body_CC0_Gaits_PROOF','Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor','Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Cataphract_Varangian_Gloved_Hands_R2']
for n in colliders:
 o=bpy.data.objects[n];b=rb(o,'PASSIVE','MESH');b.kinematic=True;b.mesh_source='FINAL';b.use_deform=True
world=s.rigidbody_world;world.enabled=True;world.substeps_per_frame=40;world.solver_iterations=100;world.point_cache.frame_start=1;world.point_cache.frame_end=400
print('## native world enabled',world.enabled,flush=True)
for n in colliders:
 v,tri=gk.world_mesh(bpy.data.objects[n]);assert len(v)>0 and len(tri)>0,(n,'empty collider');print('## registered collider',n,len(v),len(tri),flush=True)
if '--free' in sys.argv:
 bpy.context.view_layer.objects.active=joint;bpy.ops.rigidbody.constraint_remove()
rows=[];mats=[]
for f in range(1,401):
 s.frame_set(f);bpy.context.view_layer.update();m=proxy.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.copy();mats.append(np.array(m));p=np.array(mesh.vertices[0].co)
 if f%25==0:print('## constrained physical shield',f,list(m.translation),flush=True)
np.savez_compressed(W/'round_clean_free_raw.npz' if '--free' in sys.argv else 'round_clean_point_raw.npz',world=np.array(mats),center=np.array(center),grip_local=np.array(local),grip_initial=np.array(pivot))
(H/'round_clean_free_recipe.json' if '--free' in sys.argv else 'round_clean_point_recipe.json').write_text(json.dumps({'source_sha256':sha(S),'shield_objects':[o.name for o in visible],'collision_proxy':'actual shield assembly convex hull, centered geometry','mass_kg':3.5,'constraint':'native POINT at original grip center, driven by original forearm','constraint_initial':list(pivot),'anchor_local_forearm':list(local),'colliders':colliders,'raw_frames':400,'fps':40,'status':'PROTOTYPE: must verify actual contact and attachment, not accepted'},indent=2),encoding='utf-8')
print('## saved raw native constrained shield trial',flush=True)
