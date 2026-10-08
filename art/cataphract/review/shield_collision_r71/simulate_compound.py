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

assert sha(S)=='4b152ff9a2b898924c62b4d8a8af2c7147feafd51c371774734280f3b374ea86'
bpy.ops.wm.open_mainfile(filepath=str(S))
s=bpy.context.scene
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
carrier=bpy.data.objects['Cataphract_Shield']
s.frame_set(1); bpy.context.view_layer.update()
visible=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and 'Cataphract_Round_' in o.name]
assert len(visible)==3
grip=next(o for o in visible if '_grip_' in o.name)
v,_=gk.world_mesh(grip); pivot=Vector(v.mean(0))
shape='teardrop' if '--teardrop' in sys.argv else 'round'
shield_source=None
if shape=='teardrop':
 from mount_teardrop import mount
 visible,shield_source=mount()
from shield_geometry import physical_mesh
arm0=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix
local=arm0.inverted()@pivot
first=carrier.matrix_world.copy()
points=[]; faces=[]
for o in visible:
 if '_grip_' in o.name: continue # strap must not become a filled solid hull
 v,t,excluded=physical_mesh(o); print('## excluded hollow straps/pads',o.name,excluded,flush=True); faces.extend((t+len(points)).tolist()); points.extend(v.tolist())
points=np.array(points); center=Vector(points.mean(0))
initial=Matrix.Translation(center)
shield_keys=[]; anchor_keys=[]; bone_keys=[]
for f in range(1,194):
 s.frame_set(f); bpy.context.view_layer.update()
 shield_keys.append(carrier.matrix_world@first.inverted()@initial)
 anchor_keys.append((rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix)@local)
 bone_keys.append({p.name:(rig.matrix_world@p.matrix).copy() for p in rig.pose.bones})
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
compound_parts=[]
if shape=='teardrop':
 from strap_segments import cells
 compound_parts=cells(visible)
b=rb(proxy,'ACTIVE','CONVEX_HULL'); b.mass=5.0 if shape=='teardrop' else 3.5; b.linear_damping=.45; b.angular_damping=.5
if shape=='teardrop':
 # Native Compound Parent keeps the gaps in a concave grip instead of
 # replacing a complete loop by its filled convex hull.
 b.collision_shape='COMPOUND'
 leaf=mesh_object('R71_Compound_Board',(points-np.array(center)).tolist(),faces)
 leaf.parent=proxy;leaf.matrix_parent_inverse=Matrix.Identity(4);leaf.matrix_basis=Matrix.Identity(4)
 rb(leaf,'ACTIVE','CONVEX_HULL')
 for i,(name,vertices) in enumerate(compound_parts):
  child=mesh_object('R71_Compound_Grip_Cell_'+str(i),(vertices-np.array(center)).tolist(),[])
  child.parent=proxy;child.matrix_parent_inverse=Matrix.Identity(4);child.matrix_basis=Matrix.Identity(4)
  rb(child,'ACTIVE','CONVEX_HULL')
 print('## native compound grip cells',len(compound_parts),flush=True)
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
 bpy.data.objects.remove(anchor,do_unlink=True)
ground=mesh_object('R71_V2_Ground',[(-12,-12,0),(12,-12,0),(12,12,0),(-12,12,0)],[(0,1,2,3)])
rb(ground,'PASSIVE','MESH')
colliders=['Kenchoo_Body_CC0_Gaits_PROOF','Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor','Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Cataphract_Varangian_Gloved_Hands_R2']
for n in colliders[:3]:
 o=bpy.data.objects[n]; b=rb(o,'PASSIVE','MESH'); b.kinematic=True; b.mesh_source='FINAL'; b.use_deform=True
closed=[]
for n in colliders[3:5]:
 o=bpy.data.objects[n]; vertices,_=gk.world_mesh(o)
 assert len(vertices)==len(o.data.vertices)
 groups={}
 for v in o.data.vertices:
  valid=[(o.vertex_groups[g.group].name,g.weight) for g in v.groups if o.vertex_groups[g.group].name in bone_keys[0]]
  if not valid: continue
  name,weight=max(valid,key=lambda q:q[1])
  groups.setdefault(name,[]).append(v.index)
 for name,indices in groups.items():
  if len(indices)<4: continue
  bm=bone_keys[0][name]; inv=bm.inverted()
  local_points=np.array([list(inv@Vector(vertices[i])) for i in indices])
  middle=local_points.mean(0);vectors=local_points-middle;lengths=np.linalg.norm(vectors,axis=1)
  local_points=(local_points+vectors/np.maximum(lengths[:,None],1e-8)*.015).tolist() # bounded 15mm collision-only garment envelope
  obj=mesh_object('R71_V3_Closed_'+name+'_'+n,local_points,[])
  obj.matrix_world=bm; obj.rotation_mode='QUATERNION'
  rb(obj,'PASSIVE','CONVEX_HULL').kinematic=True
  for f in range(1,401):
   obj.matrix_world=bone_keys[min(f,193)-1][name]
   obj.keyframe_insert('location',frame=f); obj.keyframe_insert('rotation_quaternion',frame=f); obj.keyframe_insert('scale',frame=f)
  for fc in obj.animation_data.action.fcurves:
   for k in fc.keyframe_points:k.interpolation='CONSTANT' if 'kinematic' in fc.data_path else 'LINEAR'
  closed.append({'object':obj.name,'bone':name,'vertices':len(indices)})
# The masked glove's evaluated vertex count differs from its base mesh.
# Fit closed hand envelopes from actual visible vertices, not empty group IDs.
glove_points,_=gk.world_mesh(bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2'])
names=['hand_l','hand_r'];heads=np.array([bone_keys[0][n].translation for n in names])
assignment=np.argmin(np.linalg.norm(glove_points[:,None,:]-heads[None,:,:],axis=2),axis=1)
for index,name in enumerate(names):
 bm=bone_keys[0][name];inv=bm.inverted()
 local_points=np.array([list(inv@Vector(p)) for p in glove_points[assignment==index]])
 assert len(local_points)>20,(name,'empty glove collider')
 middle=local_points.mean(0);vectors=local_points-middle;lengths=np.linalg.norm(vectors,axis=1)
 local_points=(local_points+vectors/np.maximum(lengths[:,None],1e-8)*.015).tolist()
 obj=mesh_object('R71_Actual_Mitten_Collider_'+name,local_points,[]);obj.matrix_world=bm;obj.rotation_mode='QUATERNION';rb(obj,'PASSIVE','CONVEX_HULL').kinematic=True
 for f in range(1,401):
  obj.matrix_world=bone_keys[min(f,193)-1][name]
  for prop in ['location','rotation_quaternion','scale']:obj.keyframe_insert(prop,frame=f)
 for fc in obj.animation_data.action.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
 closed.append({'object':obj.name,'bone':name,'vertices':len(local_points),'source':'actual evaluated masked mitten glove'})
print('## closed anatomical hulls',json.dumps(closed),flush=True)
world=s.rigidbody_world; world.substeps_per_frame=40; world.solver_iterations=100
world.point_cache.frame_start=1; world.point_cache.frame_end=400; s.frame_end=400
world.enabled=True; s.frame_set(1); bpy.context.view_layer.update()
mats=[]
for f in range(1,401):
 s.frame_set(f); bpy.context.view_layer.update()
 m=proxy.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.copy(); mats.append(np.array(m))
 if f%25==0: print('## native V2',f,list(m.translation),flush=True)
assert '--free' in sys.argv,'Candidate release route only; retained tether test is rejected'
stem=shape+'_candidate'
np.savez_compressed(W/(stem+'_raw.npz'),world=np.array(mats),center=np.array(center),grip_initial=np.array(pivot),grip_local=np.array(local))
(H/(stem+'_recipe.json')).write_text(json.dumps({'source_sha256':sha(S),'status':'PROPOSED native physics; complete saved contact and visual checks still required','kinematic_frames':[1,14],'release':15,'constraint':None if '--free' in sys.argv else 'POINT','proxy':'centered actual board/rim hull; straps excluded','colliders':colliders,'mass_kg':5.0 if shape=='teardrop' else 3.5,'shield_source':shield_source,'release_attachment':'comes loose; author choice/whole action review pending','envelope_m':.015,'compound_grip_cells':len(compound_parts),'compound_cell_width_m':.035,'raw_frames':400,'fps':40,'closed_anatomical_colliders':closed,'warning':'bone hull approximation; actual surfaces must independently pass contact checks'},indent=2),encoding='utf-8')
print('## native raw saved',stem,flush=True)
