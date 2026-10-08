"""Isolated Bullet test: actual shield board/rim, sampled source attachment.

Capture motion before creating a physics world. No hidden pre-simulation while
keying a driver; keep the shield kinematic through frame 14 of the real fall.
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from intake import *
import bpy, numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, str(R/'art/tools'))
import gear_kit as gk

bpy.ops.wm.open_mainfile(filepath=str(S))
s=bpy.context.scene
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
carrier=bpy.data.objects['Cataphract_Shield']
s.frame_set(1); bpy.context.view_layer.update()
visible=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and 'Cataphract_Round_' in o.name]
assert len(visible)==3
grip=next(o for o in visible if '_grip_' in o.name)
v,_=gk.world_mesh(grip); pivot=Vector(v.mean(0))
from mount_teardrop import mount
visible,shield_source=mount()
arm0=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix
local=arm0.inverted()@pivot
first=carrier.matrix_world.copy()
points=[]; faces=[]
for o in visible:
 if '_grip_' in o.name: continue # strap must not become a filled solid hull
 v,t=gk.world_mesh(o); faces.extend((t+len(points)).tolist()); points.extend(v.tolist())
points=np.array(points); center=Vector(points.mean(0))
initial=Matrix.Translation(center)
shield_keys=[]; anchor_keys=[]
for f in range(1,194):
 s.frame_set(f); bpy.context.view_layer.update()
 shield_keys.append(carrier.matrix_world@first.inverted()@initial)
 anchor_keys.append((rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix)@local)
s.frame_set(1); bpy.context.view_layer.update()
for o in list(s.objects):
 if o.rigid_body:
  bpy.context.view_layer.objects.active=o; bpy.ops.rigidbody.object_remove()
if s.rigidbody_world: bpy.ops.rigidbody.world_remove()

def mesh_object(name, verts, faces):
 me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
 o=bpy.data.objects.new(name,me); s.collection.objects.link(o); o.hide_render=True
 bpy.context.view_layer.update()
 assert len(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices)>0
 return o

def rb(o,kind,shape):
 bpy.ops.object.select_all(action='DESELECT'); o.hide_set(False); o.select_set(True)
 bpy.context.view_layer.objects.active=o; bpy.context.view_layer.update()
 print('## add rigid body',o.name,len(o.data.vertices),flush=True)
 bpy.ops.rigidbody.object_add(type=kind)
 s.rigidbody_world.enabled=False
 b=o.rigid_body; b.collision_shape=shape; b.use_margin=True; b.collision_margin=.002
 b.friction=.65; b.restitution=.005
 return b

proxy=mesh_object('R71_V2_Shield',(points-np.array(center)).tolist(),faces)
proxy.matrix_world=initial; proxy.rotation_mode='QUATERNION'
b=rb(proxy,'ACTIVE','CONVEX_HULL'); b.mass=5.0; b.linear_damping=.25; b.angular_damping=.35
for f in range(1,15):
 proxy.matrix_world=shield_keys[f-1]
 proxy.keyframe_insert('location',frame=f); proxy.keyframe_insert('rotation_quaternion',frame=f)
for f,state in [(1,True),(14,True),(15,False)]:
 b.kinematic=state; b.keyframe_insert('kinematic',frame=f)

anchor=mesh_object('R71_V2_Forearm_Driver',[(x,y,z) for x in [-.005,.005] for y in [-.005,.005] for z in [-.005,.005]],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)])
rb(anchor,'PASSIVE','CONVEX_HULL').kinematic=True
for f in range(1,401):
 anchor.location=anchor_keys[min(f,193)-1]; anchor.keyframe_insert('location',frame=f)
for obj in [proxy,anchor]:
 for fc in obj.animation_data.action.fcurves:
  for k in fc.keyframe_points: k.interpolation='CONSTANT' if 'kinematic' in fc.data_path else 'LINEAR'
proxy.matrix_world=initial; anchor.location=pivot
joint=bpy.data.objects.new('R71_V2_Point',None); s.collection.objects.link(joint)
joint.location=pivot; bpy.context.view_layer.objects.active=joint; bpy.ops.rigidbody.constraint_add()
c=joint.rigid_body_constraint; c.type='POINT'; c.object1=anchor; c.object2=proxy; c.disable_collisions=True
if '--free' in sys.argv:
 bpy.data.objects.remove(joint,do_unlink=True)
 bpy.data.objects.remove(anchor,do_unlink=True) # no tiny driver collider inside a released board
ground=mesh_object('R71_V2_Ground',[(-12,-12,0),(12,-12,0),(12,12,0),(-12,12,0)],[(0,1,2,3)])
rb(ground,'PASSIVE','MESH')
colliders=['Kenchoo_Body_CC0_Gaits_PROOF','Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor','Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Cataphract_Varangian_Gloved_Hands_R2']
for n in colliders:
 o=bpy.data.objects[n]; b=rb(o,'PASSIVE','MESH'); b.kinematic=True; b.mesh_source='FINAL'; b.use_deform=True
world=s.rigidbody_world; world.substeps_per_frame=40; world.solver_iterations=100
world.point_cache.frame_start=1; world.point_cache.frame_end=400; s.frame_end=400
world.enabled=True; s.frame_set(1); bpy.context.view_layer.update()
mats=[]
for f in range(1,401):
 s.frame_set(f); bpy.context.view_layer.update()
 m=proxy.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.copy(); mats.append(np.array(m))
 if f%25==0: print('## native V2',f,list(m.translation),flush=True)
stem='teardrop_v5_free' if '--free' in sys.argv else 'teardrop_v5_point'
np.savez_compressed(W/(stem+'_raw.npz'),world=np.array(mats),center=np.array(center),grip_initial=np.array(pivot),grip_local=np.array(local))
(H/(stem+'_recipe.json')).write_text(json.dumps({'source_sha256':sha(S),'status':'PROTOTYPE, contact review required','kinematic_frames':[1,14],'release':15,'constraint':None if '--free' in sys.argv else 'POINT','proxy':'centered actual board/rim hull; straps excluded','colliders':colliders,'mass_kg':5.0,'shield_source':shield_source,'raw_frames':400,'fps':40},indent=2),encoding='utf-8')
print('## native raw saved',stem,flush=True)
