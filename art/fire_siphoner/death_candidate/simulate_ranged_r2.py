"""Human lead-in, then actual constrained Bullet bodies; write baked motion data."""
import bpy,sys,json,math,hashlib
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;ART=HERE.parent.parent;OUT=HERE/'r2'
sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/actions'),str(HERE.parent/'carry_candidate')]
import b1_common as b1,anim_cookbook as ac,gear_kit as gk,closer_carry_common as cc
kind=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'arrow';assert kind in ('arrow','forward')
release=57;end=90;last=end+30
scene=bpy.context.scene;scene.render.fps=30;scene.frame_start=1;scene.frame_end=last
rig=bpy.data.objects[b1.RIG];prop=bpy.data.objects['Sol_Hand_Siphon'];source=Path(bpy.data.filepath);source_sha=hashlib.sha256(source.read_bytes()).hexdigest()
ac.play(rig,bpy.data.actions['FS_Alert_Idle_R1']);ac.play(prop,bpy.data.actions['FS_Alert_Idle_R1_Prop']);scene.frame_set(1);ctx=b1.Ctx();base=b1.capture(rig);mount=prop.matrix_basis.copy();ctx.detach();prop.animation_data_clear()
donors=json.loads((HERE/'r1/donors.json').read_text(encoding='utf-8'));clip='Death01' if kind=='arrow' else 'Fixing_Kneeling';raw=[{k:(Quaternion(q),Vector(l)) for k,(q,l) in p.items()} for p in donors[clip]['poses']];ref=raw[0]
visible=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and o!=prop and not any(s in o.name for s in ('Death','Blood','Ground')) and (any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers) or (o.parent==rig and o.parent_bone=='Head'))]
assert len(visible)>5
def frame(t):scene.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update()
def minimum(objects):
 z=[]
 for o in objects:
  ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();z.append(min((ev.matrix_world@v.co).z for v in me.vertices));ev.to_mesh_clear()
 return min(z)
def lift_root(amount):
 p=rig.pose.bones['pelvis'];frame0=rig.matrix_world@(p.parent.matrix@p.parent.bone.matrix_local.inverted()@p.bone.matrix_local if p.parent else p.bone.matrix_local)
 p.location+=frame0.to_3x3().inverted()@Vector((0,0,amount));bpy.context.view_layer.update()
lead=[];held=[];lead_lifts=[]
for f in range(1,release):
 t=max(0,(f-4)*.9);d=b1.interp(raw,t)
 arm_blend=min(1,max(0,(f-4)/12));arm_blend=arm_blend*arm_blend*(3-2*arm_blend)
 # Full donor coordination for lower body; preserve the bimanual hold until release.
 p=b1.layer(d,ref,{k:q for k,(q,l) in base.items()},{'core':1.,'spine':1.,'neck':.7,'legs':1.,'arm_l':arm_blend,'arm_r':arm_blend},{k:l for k,(q,l) in base.items()})
 u=min(1,max(0,(f-3)/8));u=u*u*(3-2*u)
 for k in b1.BODY:
  if b1.REGION[k]=='legs':p[k]=(base[k][0].slerp(d[k][0],u),base[k][1].copy())
 b1.apply_pose(ctx,p);prop.matrix_basis=mount.copy();bpy.context.view_layer.update()
 clearance=.003 if kind=='arrow' else .006
 lift=max(0,b1.GROUND_Z+clearance-minimum(visible if kind=='arrow' else visible+[prop]));lift_root(lift)
 bpy.context.view_layer.update();lead.append(b1.capture(rig));held.append(prop.matrix_world.copy());lead_lifts.append(lift)
 if f in (1,release-1):print('LEAD',kind,f,'head',list(rig.matrix_world@rig.pose.bones['Head'].head),'floor lift',lift,flush=True)
leadkeys={}
for f,p in enumerate(lead,1):
 for n,(q,l) in p.items():
  for field,vs in [('rotation_quaternion',q),('location',l)]:
   for i,v in enumerate(vs):leadkeys.setdefault((f'pose.bones["{n}"].{field}',i),[]).extend([f,float(v)])
a=ac.write_keys('FS_Death_Physics_Lead_'+kind,rig,leadkeys);ac.play(rig,a);frame(release-1)
collection=bpy.data.collections.new('FS ragdoll authoring only '+kind);scene.collection.children.link(collection)
def active(obj,mass,shape):
 bpy.context.view_layer.objects.active=obj;bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.ops.rigidbody.object_add();r=obj.rigid_body;r.mass=mass;r.collision_shape=shape;r.use_margin=True;r.collision_margin=.002;r.friction=.9;r.restitution=0;r.linear_damping=.45;r.angular_damping=.65;r.kinematic=True;obj.rotation_mode='QUATERNION';obj.hide_render=True
 for col in list(obj.users_collection):
  if col!=scene.rigidbody_world.collection:col.objects.unlink(obj)
 collection.objects.link(obj)
spec={'pelvis':(.11,13),'spine_01':(.105,8),'spine_02':(.115,9),'spine_03':(.135,15),'neck_01':(.045,1),'Head':(.09,6)}
for s in 'lr':
 for n,r,m in [('clavicle',.04,1),('upperarm',.052,3),('lowerarm',.048,2),('hand',.041,1),('thigh',.075,7),('calf',.054,4),('foot',.055,2)]:spec[n+'_'+s]=(r,m)
proxies={};offsets={};fix=Quaternion(Vector((1,0,0)),-math.pi/2).to_matrix().to_4x4()
for n,(r,m) in spec.items():
 pb=rig.pose.bones[n];length=pb.bone.length;offset=Matrix.Translation((0,length/2,0))@fix
 bpy.ops.mesh.primitive_cube_add(size=2);obj=bpy.context.object;obj.name='FS death physics '+n
 for v in obj.data.vertices:v.co=Vector((v.co.x*r,v.co.y*r,v.co.z*(length/2+r)))
 shape='CAPSULE'
 if n=='Head':
  coords=[]
  for o in visible:
   if o.name in ('CC0_Head_Only','IB_Helmet10_shell','FS_CC0_Black_Beard'):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();coords.extend(pb.matrix.inverted()@rig.matrix_world.inverted()@ev.matrix_world@v.co for v in me.vertices);ev.to_mesh_clear()
  assert len(coords)>50;center=sum(coords,Vector())/len(coords);offset=Matrix.Translation(center);me=bpy.data.meshes.new('FS death helmet collision hull');me.from_pydata([list(v-center) for v in coords],[],[]);obj.data=me;shape='CONVEX_HULL'
 obj.matrix_world=rig.matrix_world@pb.matrix@offset;active(obj,m,shape);proxies[n]=obj;offsets[n]=offset
def constraint(parent,n,anchor,orientation,limits,label):
 o=bpy.data.objects.new('FS death joint '+label,None);collection.objects.link(o);o.location=anchor;o.rotation_mode='QUATERNION';o.rotation_quaternion=orientation;o.hide_render=True;bpy.context.view_layer.objects.active=o;bpy.ops.rigidbody.constraint_add();c=o.rigid_body_constraint;c.type='GENERIC';c.object1=proxies[parent];c.object2=proxies[n];c.disable_collisions=True;c.use_override_solver_iterations=True;c.solver_iterations=100
 for axis in 'xyz':
  setattr(c,'use_limit_lin_'+axis,limits is not None);setattr(c,'limit_lin_'+axis+'_lower',0);setattr(c,'limit_lin_'+axis+'_upper',0);setattr(c,'use_limit_ang_'+axis,limits is not None)
  if limits:
   lo,hi=limits['xyz'.index(axis)];setattr(c,'limit_ang_'+axis+'_lower',math.radians(lo));setattr(c,'limit_ang_'+axis+'_upper',math.radians(hi))
joints=[]
for n in spec:
 pb=rig.pose.bones[n]
 if not pb.parent or pb.parent.name not in proxies:continue
 parent=pb.parent.name;orientation=(rig.matrix_world@pb.parent.matrix).to_quaternion();limits=[(-15,15),(-12,12),(-15,15)]
 if n.startswith(('calf','lowerarm')):
  u=(pb.parent.tail-pb.parent.head).normalized();v=(pb.tail-pb.head).normalized();normal=u.cross(v)
  if normal.length<.01:normal=Vector((1,0,0))
  orientation=(rig.matrix_world.to_3x3()@normal.normalized()).to_track_quat('X','Y');bend=math.degrees(u.angle(v));limits=[(min(0,10-bend),max(0,(100 if n.startswith('calf') else 120)-bend)),(-5,5),(-5,5)]
 elif n.startswith('upperarm'):limits=[(-85,85),(-55,55),(-75,75)] if kind=='forward' else [(-75,75),(-50,50),(-65,65)]
 elif n.startswith('thigh'):limits=[(-55,55),(-35,35),(-45,45)]
 elif n.startswith(('hand','foot')):limits=[(-20,20),(-15,15),(-15,15)]
 elif n.startswith('clavicle'):limits=[(-8,8),(-8,8),(-8,8)]
 constraint(parent,n,rig.matrix_world@pb.head,orientation,limits,n);joints.append({'parent':parent,'child':n,'relative_limits_degrees':limits})
core=list(spec)
for i,p in enumerate(core):
 for n in core[i+1:]:
  if not any({j['parent'],j['child']}=={p,n} for j in joints):constraint(p,n,Vector(),Quaternion(),None,'no core self collision '+p+' '+n)
frame(release-1);handoff={n:(rig.matrix_world@rig.pose.bones[n].matrix).copy() for n in spec};propworld=held[-1]
coords=[v.co.copy() for v in prop.data.vertices];center=sum(coords,Vector())/len(coords);prop_offset=Matrix.Translation(center);me=bpy.data.meshes.new('FS siphon death collision hull');me.from_pydata([list(v-center) for v in coords],[],[]);drop=bpy.data.objects.new('FS death physics siphon',me);scene.collection.objects.link(drop);drop.matrix_world=propworld@prop_offset;active(drop,3,'CONVEX_HULL')
# Grip contact is intentional. A coarse convex hull must not launch the mitten
# hand/body on release. Solve against the floor; test real released geometry later.
proxies['Siphon']=drop
for n in spec:constraint(n,'Siphon',Vector(),Quaternion(),None,'no prop body collision '+n)
del proxies['Siphon']
bpy.ops.mesh.primitive_cube_add(size=2,location=(0,0,b1.GROUND_Z-.1));ground=bpy.context.object;ground.name='FS death physics ground';ground.scale=(8,8,.1);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);active(ground,1,'BOX');ground.rigid_body.type='PASSIVE';ground.rigid_body.friction=1
for n,obj in list(proxies.items())+[('Siphon',drop)]:
 keys={};previous=None
 for f in (release-2,release-1):
  frame(f);matrix=(held[f-1]@prop_offset if n=='Siphon' else rig.matrix_world@rig.pose.bones[n].matrix@offsets[n])
  # A modest outward release velocity clears the torso; this is not a thrown weapon.
  if n=='Siphon' and f==release-2:matrix.translation+=Vector((.05,.008,0))
  if n!='Siphon' and f==release-2:matrix.translation.y+=(.015 if kind=='forward' else -.02)
  loc,q,scale=matrix.decompose()
  if previous is not None:q.make_compatible(previous)
  previous=q.copy()
  for field,vs in [('location',loc),('rotation_quaternion',q)]:
   for i,v in enumerate(vs):keys.setdefault((field,i),[]).extend([f,float(v)])
 ac.write_keys('FS physics kinematic '+n,obj,keys);obj.rigid_body.kinematic=True;obj.keyframe_insert('rigid_body.kinematic',frame=release-1);obj.rigid_body.kinematic=False;obj.keyframe_insert('rigid_body.kinematic',frame=release)
world=scene.rigidbody_world;assert len(world.collection.objects)==len(proxies)+2;world.substeps_per_frame=15;world.solver_iterations=100;world.point_cache.frame_start=release-2;world.point_cache.frame_end=end;scene.gravity=(0,0,-9.81);frame(release-2)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/f'{kind}_physics.blend'));trajectory={}
for f in range(release-2,end+1):
 frame(f);dg=bpy.context.evaluated_depsgraph_get();trajectory[f]={n:[list(row) for row in o.evaluated_get(dg).matrix_world] for n,o in list(proxies.items())+[('Siphon',drop)]}
head_drop=trajectory[release]['Head'][2][3]-trajectory[end]['Head'][2][3];assert head_drop>.04,head_drop
assert trajectory[end]['pelvis'][2][3]<.30,('Pelvis did not settle',trajectory[end]['pelvis'])
assert trajectory[end]['Head'][2][3]<.30,('Head did not settle',trajectory[end]['Head'])
def orient(pb,q):
 baseframe=rig.matrix_world@(pb.parent.matrix@pb.parent.bone.matrix_local.inverted()@pb.bone.matrix_local if pb.parent else pb.bone.matrix_local);pb.rotation_quaternion=baseframe.to_quaternion().inverted()@q;bpy.context.view_layer.update()
rig.animation_data_clear();poses=[];drops=[];lifts=[]
for f in range(1,last+1):
 b1.apply_pose(ctx,lead[min(f-1,len(lead)-1)])
 if f>=release:
  u=min(1,(f-(release-1))/4);u=u*u*(3-2*u)
  for n in spec:
   pb=rig.pose.bones[n];target=Matrix(trajectory[min(f,end)][n])@offsets[n].inverted();orient(pb,handoff[n].to_quaternion().slerp(target.to_quaternion(),u))
   if n=='pelvis':
    targetpos=rig.matrix_world.inverted()@handoff[n].translation.lerp(target.translation,u);bf=pb.parent.matrix@pb.parent.bone.matrix_local.inverted()@pb.bone.matrix_local;pb.location=bf.to_3x3().inverted()@(targetpos-bf.translation);bpy.context.view_layer.update()
 lift=max(0,b1.GROUND_Z+.003-minimum(visible));lift_root(lift);lifts.append(lift);poses.append(b1.capture(rig))
 if f<release:prop.matrix_basis=mount.copy();bpy.context.view_layer.update();m=prop.matrix_world.copy()
 else:
  m=Matrix(trajectory[min(f,end)]['Siphon'])@prop_offset.inverted();m.translation.z+=max(0,b1.GROUND_Z+.004-min((m@v).z for v in coords))
 drops.append([list(row) for row in m])
record={'source':str(source),'source_sha256':source_sha,'kind':kind,'donor':clip,'donor_license':'CC0','frames':[1,last],'fps_preview':30,'release':release,'settled_frame':end,'hold_frames':[end,last],'physics':{'engine':'Blender 4.4 Bullet rigid bodies','proxies':len(proxies),'gravity':list(scene.gravity),'substeps':15,'iterations':100,'joint_specs':joints,'head_drop_m':head_drop,'handoff_blend_frames':4},'ground':b1.GROUND_Z,'lead_floor_lifts':lead_lifts,'baked_floor_lifts':lifts,'poses':[{k:[list(q),list(l)] for k,(q,l) in p.items()} for p in poses],'siphon_world':drops}
(OUT/f'{kind}_bake.json').write_text(json.dumps(record,indent=2),encoding='utf-8');(OUT/f'{kind}_trajectory.json').write_text(json.dumps(trajectory),encoding='utf-8');assert hashlib.sha256(source.read_bytes()).hexdigest()==source_sha;print('RAGDOLL BAKED',kind,'drop',head_drop,'maximum clearance correction',max(lifts),flush=True)
