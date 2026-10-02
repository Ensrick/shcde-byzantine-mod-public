"""Exact-grip release into Bullet mesh collisions. No sideways clearance layer."""
import bpy,sys,json,hashlib,math
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent;ART=UNIT.parent;OUT=HERE/'r2'
sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/actions')]
import anim_cookbook as ac,b1_common as b1
kind=next((s for s in sys.argv if s in ('arrow','forward')),'forward');release=4 if kind=='arrow' else 29;end=90;last=120
d=json.loads((OUT/f'{kind}_bake.json').read_text(encoding='utf-8'));rig=bpy.data.objects[b1.RIG];prop=bpy.data.objects['Sol_Hand_Siphon'];scene=bpy.context.scene;ctx=b1.Ctx()
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==d['source_sha256']
poses=[{n:(Quaternion(q),Vector(l)) for n,(q,l) in p.items()} for p in d['poses']]
body=b1.write_action(ctx,'FS R2 DROP BODY TEMP',range(1,last+1),poses);ac.play(rig,body);ac.play(prop,bpy.data.actions['FS_Alert_Idle_R1_Prop'])
held=[]
for f in range(1,release+1):scene.frame_set(f);bpy.context.view_layer.update();held.append(prop.matrix_world.copy())
scene.frame_set(1)
colliders=[]
targets=[]
def rigid(o,typ,shape):
 bpy.context.view_layer.objects.active=o;bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.ops.rigidbody.object_add();r=o.rigid_body;r.type=typ;r.collision_shape=shape;r.kinematic=True;r.friction=.45;r.restitution=0;r.use_margin=True;r.collision_margin=.001;o.hide_render=True;return r
for n in targets:
 o=bpy.data.objects[n].copy();o.data=o.data.copy();o.name='R2 physics collider '+n;scene.collection.objects.link(o);r=rigid(o,'PASSIVE','MESH');r.mesh_source='FINAL';r.use_deform=True;colliders.append(o)
if kind in ('forward','arrow'):
 fix=Quaternion(Vector((1,0,0)),-math.pi/2).to_matrix().to_4x4()
 specs={'pelvis':.14,'spine_01':.15,'spine_02':.16,'spine_03':.16,'Head':.12,'thigh_l':.075,'thigh_r':.075,'calf_l':.055,'calf_r':.055}
 for n,radius in specs.items():
  pb=rig.pose.bones[n];length=pb.bone.length;offset=Matrix.Translation((0,length/2,0))@fix;bpy.ops.mesh.primitive_cube_add(size=2);o=bpy.context.object;o.name='R2 smooth body collider '+n
  for v in o.data.vertices:v.co=Vector((v.co.x*radius,v.co.y*radius,v.co.z*(length/2+radius)))
  o.rotation_mode='QUATERNION';cr=rigid(o,'PASSIVE','CAPSULE');keys={};previous=None
  for f in range(1,end+1):
   scene.frame_set(f);m=rig.matrix_world@rig.pose.bones[n].matrix@offset;l,q,s=m.decompose()
   if previous is not None:q.make_compatible(previous)
   previous=q.copy()
   for field,vs in [('location',l),('rotation_quaternion',q)]:
    for i,v in enumerate(vs):keys.setdefault((field,i),[]).extend([f,float(v)])
  ac.write_keys('R2 collider motion '+n,o,keys);colliders.append(o)
 targets=['capsule:'+n for n in specs];scene.frame_set(1)
 if kind=='arrow':
  points,_=ac.world_mesh(bpy.data.objects['Male_Peasant_Feet'])
  for n in ('foot_l','foot_r'):
   pb=rig.pose.bones[n];m0=rig.matrix_world@pb.matrix;side=1 if m0.translation.x>0 else -1
   local=[list(m0.inverted()@Vector(v)) for v in points if v[0]*side>0];assert len(local)>30
   me=bpy.data.meshes.new('R2 fitted boot hull');me.from_pydata(local,[],[]);o=bpy.data.objects.new('R2 smooth boot collider '+n,me);scene.collection.objects.link(o);o.rotation_mode='QUATERNION';cr=rigid(o,'PASSIVE','CONVEX_HULL');cr.collision_margin=.001;keys={};previous=None
   for f in range(1,end+1):
    scene.frame_set(f);m=rig.matrix_world@rig.pose.bones[n].matrix;l,q,scale=m.decompose()
    if previous is not None:q.make_compatible(previous)
    previous=q.copy()
    for field,vs in [('location',l),('rotation_quaternion',q)]:
     for i,v in enumerate(vs):keys.setdefault((field,i),[]).extend([f,float(v)])
   ac.write_keys('R2 boot collider motion '+n,o,keys);colliders.append(o);targets.append('fitted_boot_hull:'+n);scene.frame_set(1)

bpy.ops.mesh.primitive_cube_add(size=2,location=(0,0,b1.GROUND_Z-.1));ground=bpy.context.object;ground.name='R2 physics floor';ground.scale=(8,8,.1);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);rigid(ground,'PASSIVE','BOX');ground.rigid_body.friction=.65 if kind=='arrow' else .18
com=Vector()
if kind=='arrow':
 prop.data.calc_loop_triangles();volume=0.;moment=Vector()
 for tri in prop.data.loop_triangles:
  v0,v1,v2=[prop.data.vertices[i].co for i in tri.vertices];dv=v0.dot(v1.cross(v2))/6;volume+=dv;moment+=(v0+v1+v2)*(dv/4)
 assert abs(volume)>1e-6
 com=moment/volume;assert 0<com.z<.9 and abs(com.x)<.1 and abs(com.y)<.1,tuple(com)
 print('WEAPON VOLUME CENTROID',list(com),flush=True)
drop=prop.copy();drop.data=prop.data.copy();drop.animation_data_clear();drop.name='R2 siphon compound physics';drop.parent=None;drop.parent_type='OBJECT';drop.parent_bone='';drop.matrix_parent_inverse=Matrix.Identity(4);scene.collection.objects.link(drop);drop.matrix_world=held[0]@Matrix.Translation(com)
for v in drop.data.vertices:v.co-=com
drop.rotation_mode='QUATERNION';r=rigid(drop,'ACTIVE','COMPOUND');r.mesh_source='BASE';r.mass=3;r.linear_damping=.2;r.angular_damping=.35
# Per-connected-part hulls preserve the open spaces between chamber, grips and
# guard, unlike one hull spanning the entire weapon.
links=[set() for v in prop.data.vertices]
for edge in prop.data.edges:
 a,b=edge.vertices;links[a].add(b);links[b].add(a)
remaining=set(range(len(links)));islands=[]
while remaining:
 todo=[remaining.pop()];ids=set(todo)
 while todo:
  for j in links[todo.pop()]:
   if j in remaining:remaining.remove(j);ids.add(j);todo.append(j)
 islands.append(sorted(ids))
assert len(islands)>3,len(islands)
for index,ids in enumerate(islands):
 center=sum((prop.data.vertices[i].co for i in ids),Vector())/len(ids);me=bpy.data.meshes.new('R2 weapon part hull');me.from_pydata([list(prop.data.vertices[i].co-center) for i in ids],[],[])
 child=bpy.data.objects.new('R2 weapon compound part '+str(index),me);scene.collection.objects.link(child);child.parent=drop;child.matrix_parent_inverse=Matrix.Identity(4);child.location=center-com;cr=rigid(child,'ACTIVE','CONVEX_HULL');cr.kinematic=False;cr.mass=.1
keys={};previous=None
for f,original in enumerate(held,1):
 m=original@Matrix.Translation(com);l,q,s=m.decompose()
 if previous is not None:q.make_compatible(previous)
 previous=q.copy()
 for field,vs in [('location',l),('rotation_quaternion',q),('scale',s)]:
  for i,v in enumerate(vs):keys.setdefault((field,i),[]).extend([f,float(v)])
a=ac.write_keys('R2 held-to-dynamic siphon',drop,keys);ac.play(drop,a)
drop.rigid_body.kinematic=True;drop.keyframe_insert('rigid_body.kinematic',frame=1);drop.keyframe_insert('rigid_body.kinematic',frame=release);drop.rigid_body.kinematic=False;drop.keyframe_insert('rigid_body.kinematic',frame=release+1)
scene.render.fps=30;scene.frame_start=1;scene.frame_end=last;scene.gravity=(0,0,-9.81);w=scene.rigidbody_world;w.substeps_per_frame=20;w.solver_iterations=100;w.point_cache.frame_start=1;w.point_cache.frame_end=end;scene.frame_set(1)
bpy.ops.ptcache.free_bake_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/f'{kind}_drop_physics.blend'))
mats=[];clearance=[]
for f in range(1,end+1):
 scene.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();m=(held[f-1] if f<=release else drop.evaluated_get(dg).matrix_world.copy()@Matrix.Translation(-com));low=min((m@v.co).z for v in prop.data.vertices);mats.append(m.copy());clearance.append(low-b1.GROUND_Z)
 if f in (release,release+1,release+3,end):print('EXACT DROP',kind,f,list(m.translation),'floor',low-b1.GROUND_Z,flush=True)
for f in range(end+1,last+1):mats.append(mats[-1].copy())
assert max((m.translation-held[release-1].translation).length for m in mats[release:])<2.5,'Weapon was launched away'
record={'kind':kind,'release':release,'range':[1,last],'physics':'Blender 4.4 Bullet compound connected-part weapon hulls with animated passive body capsules and floor','dynamic_volume_centroid_local':list(com),'weapon_hull_parts':len(islands),'colliders':targets,'excluded':'Arms/hands excluded because grip penetration is intentional; inspect released arm clearance separately. Each part hull fills its own concavities.','source_sha256':d['source_sha256'],'body_bake_sha256':hashlib.sha256((OUT/f'{kind}_bake.json').read_bytes()).hexdigest(),'sideways_offset':False,'floor_clearance_m':clearance,'siphon_world':[[list(row) for row in m] for m in mats]}
(OUT/f'{kind}_drop.json').write_text(json.dumps(record,indent=2),encoding='utf-8');print('EXACT DROP BAKED',kind,flush=True)
