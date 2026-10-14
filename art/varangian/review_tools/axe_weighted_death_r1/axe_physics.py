"""Native Bullet axe release against one-way animated body/board proxies."""
import bpy,bmesh,sys,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
sys.path.insert(0,str(R/'art/tools'));import anim_cookbook as ac
s=read('shield_receipt.json');assert sha(O/s['candidate'])==s['sha256'];assert not (O/'candidate.blend').exists()
bpy.ops.wm.open_mainfile(filepath=str(O/s['candidate']),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects[RIG];turn=bpy.data.objects[TURN];axe=bpy.data.objects[AXE];b=read('build_receipt.json');sc.frame_set(0);bpy.context.view_layer.update()
if sc.rigidbody_world:bpy.ops.rigidbody.world_remove()
collection=bpy.data.collections.new('Owned one-way axe Bullet authoring');sc.collection.children.link(collection)
segments=['pelvis','spine_01','spine_02','spine_03','Head']+[p+'_'+side for side in 'lr' for p in ['upperarm','lowerarm','hand','thigh','calf','foot']]
points={n:[] for n in segments};coverage={};hand_triangles=[]
for name in ['Varangian_Armour_BG','Varangian_Armour_Torso','Male_Peasant_Arms','CC0_Head_Only']:
 o=bpy.data.objects[name];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
 assignment={}
 for p in me.vertices:
  weights={}
  for g in p.groups:
   n=o.vertex_groups[g.group].name
   if n.startswith(('index_','middle_','ring_','pinky_','thumb_')):n='hand_'+n[-1]
   if n.startswith('ball_'):n='foot_'+n[-1]
   if n in points:weights[n]=weights.get(n,0)+g.weight
  if weights:
   n=max(weights,key=weights.get)
   if weights[n]>.49:points[n].append(e.matrix_world@p.co);assignment[p.index]=n
 if name=='Male_Peasant_Arms':
  me.calc_loop_triangles()
  hand_triangles.extend([[e.matrix_world@me.vertices[i].co for i in t.vertices] for t in me.loop_triangles if all(assignment.get(i)=='hand_r' for i in t.vertices)])
 e.to_mesh_clear()
for n in ['Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Coif','Varangian_Helmet_Mail']:
 o=bpy.data.objects[n];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();points['Head'].extend(e.matrix_world@p.co for p in me.vertices);e.to_mesh_clear()
def hull(name,world,frame):
 inv=frame.inverted();mesh=bpy.data.meshes.new(name);world=list(world)
 if len(world)>800:
  a=np.array(world);ids=set(range(0,len(world),max(1,len(world)//780)));ids.update(int(np.argmin(a[:,k])) for k in range(3));ids.update(int(np.argmax(a[:,k])) for k in range(3));world=[world[i] for i in sorted(ids)]
 mesh.from_pydata([inv@p for p in world],[],[]);mesh.update();bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False);bm.to_mesh(mesh);bm.free();o=bpy.data.objects.new(name,mesh);collection.objects.link(o);o.matrix_world=frame;o.hide_render=True;o.rotation_mode='QUATERNION';bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.rigidbody.object_add();rb=o.rigid_body;rb.type='ACTIVE';rb.kinematic=True;rb.collision_shape='CONVEX_HULL';rb.use_margin=True;rb.collision_margin=.003;rb.friction=.65;rb.restitution=.05;return o
proxies={}
for n in segments:
 if len(points[n])<8:continue
 frame=rig.matrix_world@rig.pose.bones[n].matrix;proxies[n]=hull('Axe collision | '+n,points[n],frame);coverage[n]={'source_points':len(points[n]),'hull_vertices':len(proxies[n].data.vertices),'contract':'Bone-rigid convex approximation of actual nonempty weighted equipped surface; no soft-skin or cloth dynamics.'}
 if n=='hand_r':
  assert len(hand_triangles)>100;inv=frame.inverted();me=bpy.data.meshes.new('Actual right fist contact surface');me.from_pydata([inv@p for tri in hand_triangles for p in tri],[],[(3*i,3*i+1,3*i+2) for i in range(len(hand_triangles))]);me.update();proxies[n].data=me;proxies[n].rigid_body.collision_shape='MESH';proxies[n].rigid_body.collision_margin=.001;coverage[n].update(contract='Actual initial right fist triangles, rigid to hand frame. Avoids filling the grasp channel with a convex hull.',triangles=len(hand_triangles))
board=bpy.data.objects[BOARD];e=board.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();proxies['shield']=hull('Axe collision | passive board',[e.matrix_world@v.co for v in me.vertices],board.matrix_world.copy());e.to_mesh_clear()
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,-.053));floor=bpy.context.object;floor.name='Axe collision | ground';floor.scale=(20,20,.1);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);floor.hide_render=True;bpy.ops.rigidbody.object_add();floor.rigid_body.type='PASSIVE';floor.rigid_body.friction=.75;floor.rigid_body.collision_margin=.001
# Head-biased mass-center assumption in original axe-local coordinates.
coords=np.array([v.co[:] for v in axe.data.vertices]);low,high=coords[:,2].min(),coords[:,2].max();head=coords[coords[:,2]>low+(high-low)*.70];haft=coords[coords[:,2]<=low+(high-low)*.70];center=Vector(.75*head.mean(0)+.25*haft.mean(0));held=[];proxykeys={n:{} for n in proxies};prev={}
for f in range(163):
 sc.frame_set(f);bpy.context.view_layer.update();heldworld=rig.matrix_world@rig.pose.bones['hand_r'].matrix@Matrix(b['mounts']['axe']);held.append(heldworld.copy())
 for n,o in proxies.items():
  m=board.matrix_world.copy() if n=='shield' else rig.matrix_world@rig.pose.bones[n].matrix;l,q,scale=m.decompose();q.make_compatible(prev.get(n,q));prev[n]=q.copy()
  for path,values in [('location',l),('rotation_quaternion',q),('scale',scale)]:
   for j,v in enumerate(values):proxykeys[n].setdefault((path,j),[]).extend([f,float(v)])
for n,o in proxies.items():ac.write_keys('Kinematic source fall collider '+n,o,proxykeys[n])
sc.frame_set(0);bpy.context.view_layer.update();axe.matrix_world=held[0];frame=held[0]@Matrix.Translation(center);physical=hull('Released head-heavy axe | native Bullet',[held[0]@Vector(p) for p in coords],frame);physical.rigid_body.mass=1.6;physical.rigid_body.linear_damping=.12;physical.rigid_body.angular_damping=.35;physical.rigid_body.friction=.65;physical.rigid_body.restitution=.08;physical.rigid_body.collision_margin=.002
offset=held[0].inverted()@frame;pk={};last=None
# R5 excludes the intentional closed fist/handle seam. The actual native probe
# found only this pair overlapping at entry; treating it as an impact launched
# the axe. A free Generic pair exclusion supplies no forces or movement limits.
seam=bpy.data.objects.new('Intentional closed right grip seam - no forces',None);collection.objects.link(seam);bpy.context.view_layer.objects.active=seam;bpy.ops.rigidbody.constraint_add();c=seam.rigid_body_constraint;c.type='GENERIC';c.object1=proxies['hand_r'];c.object2=physical;c.disable_collisions=True
for axis in 'xyz':setattr(c,'use_limit_lin_'+axis,False);setattr(c,'use_limit_ang_'+axis,False)
for f in [0,1]:
 m=held[f]@offset;l,q,scale=m.decompose();q.make_compatible(last or q);last=q.copy()
 for path,values in [('location',l),('rotation_quaternion',q),('scale',scale)]:
  for j,v in enumerate(values):pk.setdefault((path,j),[]).extend([f,float(v)])
ac.write_keys('Held axe before native release',physical,pk);physical.rigid_body.kinematic=True;physical.keyframe_insert('rigid_body.kinematic',frame=1);physical.rigid_body.kinematic=False;physical.keyframe_insert('rigid_body.kinematic',frame=2)
for c in physical.animation_data.action.fcurves:
 if c.data_path=='rigid_body.kinematic':
  for k in c.keyframe_points:k.interpolation='CONSTANT'
for f,g in [(0,0),(1,0),(2,-4),(6,-4),(7,0),(162,0)]:sc.gravity=(0,g,-9.81);sc.keyframe_insert('gravity',frame=f)
for fc in sc.animation_data.action.fcurves:
 if fc.data_path=='gravity':
  for k in fc.keyframe_points:k.interpolation='CONSTANT'
world=sc.rigidbody_world;world.substeps_per_frame=60;world.solver_iterations=120;world.point_cache.frame_start=0;world.point_cache.frame_end=162;sc.frame_start=0;sc.frame_end=162;sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(O/'Axe_Bullet_Authoring.blend'),compress=True)
rows=[]
for f in range(163):
 sc.frame_set(f);dg=bpy.context.evaluated_depsgraph_get();m=physical.evaluated_get(dg).matrix_world@offset.inverted();rows.append({'frame':f,'matrix':mat(m)})
 if f%20==0:print('AXE_BULLET',f,list(m.translation),flush=True)
maximum_step=max((Matrix(rows[i]['matrix']).translation-Matrix(rows[i-1]['matrix']).translation).length for i in range(1,len(rows)))
write('axe_motion_gate.json',{'maximum_integer_origin_step_m':maximum_step,'initial_origin':list(held[0].translation),'last_origin':list(Matrix(rows[-1]['matrix']).translation),'intentional_grip_pair_excluded':True})
assert maximum_step<.35 and (Matrix(rows[-1]['matrix']).translation-held[0].translation).length<4,'Reject explosive proxy launch before freezing'
# Freeze physical samples without retaining a live solver in the candidate.
bpy.ops.rigidbody.world_remove()
for o in list(proxies.values())+[physical,floor,seam]:
 for col in list(o.users_collection):col.objects.unlink(o)
axe.animation_data_clear();axe.parent=turn;axe.parent_type='OBJECT';axe.parent_bone='';axe.matrix_parent_inverse=Matrix.Identity(4);axe.rotation_mode='QUATERNION';keys={};previous=None
for row in rows:
 l,q,scale=(turn.matrix_world.inverted()@Matrix(row['matrix'])).decompose();q.make_compatible(previous or q);previous=q.copy()
 for path,values in [('location',l),('rotation_quaternion',q),('scale',scale)]:
  for j,v in enumerate(values):keys.setdefault((path,j),[]).extend([row['frame'],float(v)])
ac.write_keys('Released one-handed axe - native Bullet samples',axe,keys);sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(O/'candidate.blend'),compress=True)
write('axe_physics.json',{'candidate':'candidate.blend','candidate_sha256':sha(O/'candidate.blend'),'input_sha256':s['sha256'],'authoring_sha256':sha(O/'Axe_Bullet_Authoring.blend'),'release_frame':2,'engine':'Blender4.4 native Bullet','mass_kg':1.6,'mass_center_axe_local':list(center),'mass_center_assumption':'75percent mass at upper30percent head region centroid,25percent at remaining haft centroid. Stylized artist approximation, not measured composite inertia.','force_pulse':'Same declared source4m/s2 horizontal acceleration2..6, ordinary gravity thereafter; body motion remains frozen and receives no feedback.','colliders':coverage,'rows':rows,'limits':['Animated bone-rigid convex equipped surrogates and board/floor; actual triangle surfaces checked after bake.','Weapon is an independent finite-mass solve against prescribed source motion; not a new coupled body impact simulation.','Linear interpolation of native integer physical samples; final hold and every rendered frame still require visual review.']});print('AXE_NATIVE_RELEASE_READY',flush=True)
