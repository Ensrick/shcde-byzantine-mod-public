"""Ground-only native axe drop, seeded from the approved sword's release velocity.

The prescribed kinematic body cannot impart infinite-mass proxy kicks. Actual
visible body contacts are a separate reopened acceptance check, not ignored.
"""
import bpy,bmesh,sys,numpy as np,json
from pathlib import Path
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
sys.path.insert(0,str(R/'art/tools'));import anim_cookbook as ac
s=read('shield_receipt.json');assert sha(O/s['candidate'])==s['sha256'];assert not (O/'candidate.blend').exists();b=read('build_receipt.json')
bpy.ops.wm.open_mainfile(filepath=str(O/s['candidate']),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects[RIG];turn=bpy.data.objects[TURN];axe=bpy.data.objects[AXE];held=[]
for f in [0,1]:sc.frame_set(f);bpy.context.view_layer.update();held.append(rig.matrix_world@rig.pose.bones['hand_r'].matrix@Matrix(b['mounts']['axe']))
sc.frame_set(0);bpy.context.view_layer.update()
if sc.rigidbody_world:bpy.ops.rigidbody.world_remove()
inv=read('inventory.json')['fall']['samples'];src0=Matrix(inv[0]['props']['Varangian_Core_sword_shield_Weapon']);src2=Matrix(next(x for x in inv if x['frame']==2)['props']['Varangian_Core_sword_shield_Weapon']);velocity=(src2.translation-src0.translation)*15
coords=np.array([v.co[:] for v in axe.data.vertices]);lo,hi=coords[:,2].min(),coords[:,2].max();head=coords[coords[:,2]>lo+(hi-lo)*.7];haft=coords[coords[:,2]<=lo+(hi-lo)*.7];center=Vector(.75*head.mean(0)+.25*haft.mean(0));offset=Matrix.Translation(center);frame=held[0]@offset
me=bpy.data.meshes.new('Head-biased axe convex collision hull');me.from_pydata([Vector(v)-center for v in coords],[],[]);me.update();bm=bmesh.new();bm.from_mesh(me);bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False);bm.to_mesh(me);bm.free();physical=bpy.data.objects.new('Owned free released axe',me);sc.collection.objects.link(physical);physical.matrix_world=frame;physical.rotation_mode='QUATERNION';physical.hide_render=True;bpy.context.view_layer.objects.active=physical;physical.select_set(True);bpy.ops.rigidbody.object_add();rb=physical.rigid_body;rb.mass=1.6;rb.kinematic=True;rb.collision_shape='CONVEX_HULL';rb.use_margin=True;rb.collision_margin=.002;rb.friction=.65;rb.restitution=.08;rb.linear_damping=.12;rb.angular_damping=.35
pk={};prev=None
for f in [0,1]:
 m=frame.copy();m.translation+=velocity*(f/30);l,q,scale=m.decompose();q.make_compatible(prev or q);prev=q.copy()
 for path,values in [('location',l),('rotation_quaternion',q),('scale',scale)]:
  for j,v in enumerate(values):pk.setdefault((path,j),[]).extend([f,float(v)])
ac.write_keys('Source-derived release velocity seed (proxy only)',physical,pk);rb.kinematic=True;physical.keyframe_insert('rigid_body.kinematic',frame=1);rb.kinematic=False;physical.keyframe_insert('rigid_body.kinematic',frame=2)
for fc in physical.animation_data.action.fcurves:
 if fc.data_path=='rigid_body.kinematic':
  for key in fc.keyframe_points:key.interpolation='CONSTANT'
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,-.053));floor=bpy.context.object;floor.name='Owned axe ground';floor.scale=(20,20,.1);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);floor.hide_render=True;bpy.ops.rigidbody.object_add();floor.rigid_body.type='PASSIVE';floor.rigid_body.friction=.75;floor.rigid_body.collision_margin=.001
for f,g in [(0,0),(1,0),(2,-4),(6,-4),(7,0),(162,0)]:sc.gravity=(0,g,-9.81);sc.keyframe_insert('gravity',frame=f)
for fc in sc.animation_data.action.fcurves:
 if fc.data_path=='gravity':
  for key in fc.keyframe_points:key.interpolation='CONSTANT'
world=sc.rigidbody_world;world.substeps_per_frame=60;world.solver_iterations=120;world.point_cache.frame_start=0;world.point_cache.frame_end=162;sc.frame_start=0;sc.frame_end=162;sc.render.fps=30;sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(O/'Axe_Bullet_Authoring.blend'),compress=True)
rows=[]
for f in range(163):
 sc.frame_set(f);m=physical.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world@offset.inverted();m=held[f] if f<2 else m;rows.append({'frame':f,'matrix':mat(m)})
maximum=max((Matrix(rows[i]['matrix']).translation-Matrix(rows[i-1]['matrix']).translation).length for i in range(1,163));write('axe_motion_gate.json',{'maximum_integer_origin_step_m':maximum,'initial_origin':list(held[0].translation),'last_origin':list(Matrix(rows[-1]['matrix']).translation),'source_observed_release_velocity_m_s':list(velocity),'ground_only_native_solve':True});assert maximum<.35 and (Matrix(rows[-1]['matrix']).translation-held[0].translation).length<4
bpy.ops.rigidbody.world_remove()
for o in [physical,floor]:bpy.data.objects.remove(o,do_unlink=True)
axe.animation_data_clear();axe.parent=turn;axe.parent_type='OBJECT';axe.parent_bone='';axe.matrix_parent_inverse=Matrix.Identity(4);axe.rotation_mode='QUATERNION';keys={};prev=None
for row in rows:
 l,q,scale=(turn.matrix_world.inverted()@Matrix(row['matrix'])).decompose();q.make_compatible(prev or q);prev=q.copy()
 for path,values in [('location',l),('rotation_quaternion',q),('scale',scale)]:
  for j,v in enumerate(values):keys.setdefault((path,j),[]).extend([row['frame'],float(v)])
ac.write_keys('Native free axe drop and floor impact',axe,keys);sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(O/'candidate.blend'),compress=True)
write('axe_physics.json',{'candidate':'candidate.blend','candidate_sha256':sha(O/'candidate.blend'),'input_sha256':s['sha256'],'authoring_sha256':sha(O/'Axe_Bullet_Authoring.blend'),'release_frame':2,'engine':'Blender4.4 Bullet, floor-only axe drop','mass_kg':1.6,'mass_center_axe_local':list(center),'source_observed_release_velocity_m_s':list(velocity),'rows':rows,'limits':['Native ground-only axe solve; actual visible body/board/cloth intersections independently checked after freezing. Not coupled body collision physics.','Release velocity estimated from approved sword origin0..2; proxy seeds it0..1, displayed held samples0..1 remain exact, release begins2.','Head-biased origin assumes75percent head/25percent haft mass; convex inertia and force pulse are artist approximations.','Body/cloth replay remain exact; no feedback can fling the body.']});print('GROUND_DROP_SAVED',maximum,list(Matrix(rows[-1]['matrix']).translation),flush=True)
