"""Hoplite actual Bullet ragdoll; immutable base, physics and baked candidates."""
import bpy, sys, json, math, hashlib
from pathlib import Path
from mathutils import Matrix, Vector, Quaternion
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import b1_common as b1
import b2_common as b2
import b3_common
import b2_death as d2
import b3_death as d3
ac=b1.ac
KIND=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'forward'
assert KIND == 'forward', 'R2 ranged death is approved and protected'
BASE=HERE.parents[1]/'buckle_metal_candidate/hoplite_buckle_metal.blend'
SHA='F17D6E84B4CA11E3836CD70D8B1ED469CD8E38CCB559BC8D7493B867CC3BE132'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()
assert sha(BASE)==SHA
OUT=HERE/'out'/KIND;OUT.mkdir(parents=True,exist_ok=True)
RELEASE=24
SIM_END=82
END=SIM_END+30
def frame(f):
 bpy.context.scene.frame_set(int(f),subframe=f-int(f))
def put(keys,path,val,f):
 for i,v in enumerate(val):keys.setdefault((path,i),[]).extend((f,float(v)))
def flat(m):return [float(v) for row in m for v in row]
def orient(rig,pb,q):
 base=rig.matrix_world@(pb.parent.matrix@pb.parent.bone.matrix_local.inverted()@pb.bone.matrix_local if pb.parent else pb.bone.matrix_local)
 pb.rotation_quaternion=base.to_quaternion().inverted()@q
 bpy.context.view_layer.update()
def move_pelvis(ctx,target):
 pb=ctx.rig.pose.bones['pelvis']; base=pb.parent.matrix@pb.parent.bone.matrix_local.inverted()@pb.bone.matrix_local
 pb.location=base.to_3x3().inverted()@(ctx.rig.matrix_world.inverted()@target-base.translation)
 bpy.context.view_layer.update()
def floor(ctx,clear=.006):
 pts=[ac.world_mesh(o)[0] for o in ctx.skinned+[ctx.props[b1.HELMET]]]
 minimum=min(float(p[:,2].min()) for p in pts)
 lift=max(0,b1.GROUND_Z+clear-minimum)
 if lift:move_pelvis(ctx,ctx.rig.matrix_world@ctx.rig.pose.bones['pelvis'].head+Vector((0,0,lift)))
 return minimum,lift

bpy.ops.wm.open_mainfile(filepath=str(BASE))
ctx=b1.Ctx();scene=ctx.scene;rig=ctx.rig
ctx.turntable.rotation_euler.z=0;ctx.turntable.animation_data_clear();ctx.detach()
saved_fingers={n:q.copy() for n,q in ctx.finger_pose.items()}
saved_scales={b.name:b.scale.copy() for b in rig.pose.bones}
rest={b.name:dict(length=b.length,matrix=flat(b.matrix_local)) for b in rig.data.bones}
def geom_hash(o):
 return hashlib.sha256(repr(([(tuple(v.co)) for v in o.data.vertices],[(tuple(p.vertices),p.material_index) for p in o.data.polygons],[m.name if m else None for m in o.data.materials])).encode()).hexdigest()
protected={o.name:geom_hash(o) for o in ctx.meshes}
b2.attach_spear_to_palm(ctx)
ctx.finger_pose=saved_fingers
checkpoint=HERE.parent/'death_physics_r1'/('death_'+KIND+'.json')
prior=json.loads(checkpoint.read_text());prior_action=next(iter(prior['actions'].values()))
donor=[{n:(Quaternion(prior_action['rotation_quaternion'][n][i]),Vector(prior_action['location'].get(n,[[0,0,0]]*len(prior_action['frames']))[i])) for n in b1.BODY} for i in range(len(prior_action['frames']))]
ready=donor[0]
reference=json.loads((HERE/'reference_pose.json').read_text());rows=reference['poses']
donor=[{n:(Quaternion(rows['rotation_quaternion'][n][i]),Vector(rows['location'].get(n,[[0,0,0]]*22)[i])) for n in b1.BODY} for i in range(22)]
donor_info=reference['source_info']
b1.apply_pose(ctx,ready)
ready_world={n:(rig.matrix_world@rig.pose.bones[n].matrix).to_quaternion() for n in b1.BODY}
pelvis_reference=ready_world['pelvis'].copy()
ctx.finger_pose=saved_fingers
# Reference-led onset, Bullet collapse, then a bounded late torso settle correction.
lead=[]
for b in rig.pose.bones:b.scale=saved_scales[b.name]
for f in range(RELEASE):
 onset=b1.interp(donor,min(f,18))
 pose={n:(onset[n][0],onset[n][1]) for n in b1.BODY}
 b1.apply_pose(ctx,pose)
 # A small directional imbalance at loss of support chooses the fall; Bullet handles impact.
 w=b1.smoothstep(15,RELEASE-1,f)
 pelvis=rig.pose.bones['pelvis']; pos=rig.matrix_world@pelvis.head
 direction=1 if KIND=='forward' else -1
 tilt=Quaternion(Vector((1,0,0)),math.radians(direction*9*w))
 orient(rig,pelvis,tilt@(rig.matrix_world@pelvis.matrix).to_quaternion())
 move_pelvis(ctx,pos+Vector((0,-direction*.025*w,0)))
 # The human reference drops onto the right knee. Bring the left leg down
 # beside it over the descent, using mirrored world joint directions.
 leg_before=b1.capture(rig);left_before={n:rig.pose.bones[n].rotation_quaternion.copy() for n in ['thigh_l','calf_l','foot_l']}
 def mirrored(v):return Vector((2*pos.x-v.x,v.y,v.z))
 targets={n:mirrored(rig.matrix_world@rig.pose.bones[n+'_r'].head) for n in ['calf','foot']}
 targets['toe']=mirrored(rig.matrix_world@rig.pose.bones['foot_r'].tail)
 b1.aim(rig,'thigh_l',rig.pose.bones['calf_l'].head.copy(),rig.matrix_world.inverted()@targets['calf'])
 b1.aim(rig,'calf_l',rig.pose.bones['foot_l'].head.copy(),rig.matrix_world.inverted()@targets['foot'])
 b1.aim(rig,'foot_l',rig.pose.bones['foot_l'].tail.copy(),rig.matrix_world.inverted()@targets['toe'])
 left_target={n:rig.pose.bones[n].rotation_quaternion.copy() for n in left_before}
 for n in left_before:rig.pose.bones[n].rotation_quaternion=left_before[n].slerp(left_target[n],b1.smoothstep(7,18,f))
 bpy.context.view_layer.update()
 # Limited wound/collapse flex; retain the armor-supported torso proportions.
 delta=(rig.matrix_world@pelvis.matrix).to_quaternion()@pelvis_reference.inverted()
 for name in ['spine_01','spine_02','spine_03','clavicle_l','clavicle_r','neck_01','Head']:
  flex={'spine_01':4,'spine_02':8,'spine_03':12,'clavicle_l':12,'clavicle_r':12,'neck_01':16,'Head':20}[name]
  orient(rig,rig.pose.bones[name],delta@Quaternion(Vector((1,0,0)),math.radians(flex*w))@ready_world[name])
 before=b1.capture(rig)
 for side,sign in [('l',1),('r',-1)]:
  arm,fore=rig.pose.bones['upperarm_'+side],rig.pose.bones['lowerarm_'+side]
  target=arm.head+rig.matrix_world.to_3x3().inverted()@(delta@Vector((sign*.15,-.09,-.23)))
  b1.aim(rig,arm.name,fore.head.copy(),target)
  hand=rig.pose.bones['hand_'+side]
  target=fore.head+rig.matrix_world.to_3x3().inverted()@(delta@Vector((sign*.10,-.06,-.23)))
  b1.aim(rig,fore.name,hand.head.copy(),target)
 targetpose=b1.capture(rig);aw=b1.smoothstep(RELEASE-4,RELEASE-1,f)
 for side in 'lr':
  for part in ['upperarm','lowerarm']:
   name=part+'_'+side;rig.pose.bones[name].rotation_quaternion=before[name][0].slerp(targetpose[name][0],aw)
 bpy.context.view_layer.update()
 floor(ctx)
 lead.append(b1.capture(rig))
lead_action=b1.write_action(ctx,'Hoplite_Ragdoll_'+KIND+'_Lead',range(RELEASE),lead)
ac.play(rig,lead_action);frame(RELEASE-1)
mounts={key:(rig.matrix_world@rig.pose.bones[obj.parent_bone].matrix).inverted()@obj.matrix_world for key,obj in [('spear',ctx.props[b2.SPEAR]),('shield',ctx.props[b2.SHIELD])]}
propbones={'spear':'hand_r','shield':'lowerarm_l'}
collection=bpy.data.collections.new('Hoplite Bullet authoring');scene.collection.children.link(collection)
def active(obj,mass,shape):
 matrix=obj.matrix_world.copy()
 bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj
 bpy.ops.rigidbody.object_add()
 rb=obj.rigid_body;rb.mass=mass;rb.collision_shape=shape;rb.use_margin=True;rb.collision_margin=.002
 rb.friction=.72;rb.restitution=.01;rb.linear_damping=.22;rb.angular_damping=.32;rb.kinematic=True
 obj.rotation_mode='QUATERNION';obj.hide_render=True
 obj.matrix_world=matrix
 for col in list(obj.users_collection):
  if col!=scene.rigidbody_world.collection:col.objects.unlink(obj)
 collection.objects.link(obj)
spec={'pelvis':(.14,12),'spine_01':(.12,8),'spine_02':(.135,8),'spine_03':(.15,12),'neck_01':(.052,1),'Head':(.13,5)}
for side in ('l','r'):
 for part,r,m in [('clavicle',.045,.6),('upperarm',.06,2.5),('lowerarm',.047,1.5),('hand',.04,.5),('thigh',.079,7),('calf',.058,3.5),('foot',.041,1)]:spec[f'{part}_{side}']=(r,m)
proxies={};offsets={};propcoords={}
fix=Quaternion(Vector((1,0,0)),-math.pi/2).to_matrix().to_4x4()
for name,(radius,mass) in spec.items():
 bone=rig.pose.bones[name];length=bone.bone.length
 offset=Matrix.Translation((0,length/2,0))@fix
 bpy.ops.mesh.primitive_cube_add(size=2);obj=bpy.context.object;obj.name='Ragdoll '+name
 for v in obj.data.vertices:v.co=Vector((v.co.x*radius,v.co.y*radius,v.co.z*(length/2+radius)))
 shape='CAPSULE'
 if name in ['pelvis','spine_01','spine_02','spine_03']:
  # Broad front/back contact surfaces discourage side rolling. This anatomical
  # frame follows the pelvis while keeping the neutral armor/torso geometry.
  axial=(rig.matrix_world@rig.pose.bones['pelvis'].matrix).to_quaternion()@pelvis_reference.inverted()
  center=rig.matrix_world@bone.head+(rig.matrix_world@bone.matrix).to_quaternion()@Vector((0,length/2,0))+axial@Vector((0,-.015,0))
  world=Matrix.Translation(center)@axial.to_matrix().to_4x4()
  offset=(rig.matrix_world@bone.matrix).inverted()@world
  width={'pelvis':.17,'spine_01':.17,'spine_02':.195,'spine_03':.205}[name]
  for v in obj.data.vertices:
   v.co=Vector((math.copysign(width,v.co.x),math.copysign(.115,v.co.y),math.copysign(length/2+.035,v.co.z)))
  shape='BOX'
 if name=='Head':
  points=ac.world_mesh(ctx.props[b1.HELMET])[0]
  coords=[(rig.matrix_world@bone.matrix).inverted()@Vector(p) for p in points]
  center=sum(coords,Vector())/len(coords);offset=Matrix.Translation(center)
  mesh=bpy.data.meshes.new('Helmet collision');mesh.from_pydata([list(v-center) for v in coords],[],[]);obj.data=mesh;shape='CONVEX_HULL'
 obj.matrix_world=rig.matrix_world@bone.matrix@offset
 active(obj,mass,shape);proxies[name]=obj;offsets[name]=offset

def constraint(a,b,anchor,q,limits,label):
 obj=bpy.data.objects.new('Ragdoll joint '+label,None);collection.objects.link(obj)
 obj.location=anchor;obj.rotation_mode='QUATERNION';obj.rotation_quaternion=q;obj.hide_render=True
 bpy.context.view_layer.objects.active=obj;bpy.ops.rigidbody.constraint_add()
 c=obj.rigid_body_constraint;c.type='GENERIC';c.object1=proxies[a];c.object2=proxies[b];c.disable_collisions=True
 c.use_override_solver_iterations=True;c.solver_iterations=100
 for i,axis in enumerate('xyz'):
  setattr(c,'use_limit_lin_'+axis,limits is not None);setattr(c,'limit_lin_'+axis+'_lower',0);setattr(c,'limit_lin_'+axis+'_upper',0)
  setattr(c,'use_limit_ang_'+axis,limits is not None)
  if limits:
   setattr(c,'limit_ang_'+axis+'_lower',math.radians(limits[i][0]));setattr(c,'limit_ang_'+axis+'_upper',math.radians(limits[i][1]))
 return obj
joints=[]
for name in spec:
 pb=rig.pose.bones[name]
 if not pb.parent or pb.parent.name not in proxies:continue
 parent=pb.parent.name;q=(rig.matrix_world@pb.parent.matrix).to_quaternion()
 limits=[(-7,7),(-6,6),(-6,6)]
 if name.startswith(('calf_','lowerarm_')):
  u=rig.matrix_world.to_3x3()@(pb.parent.tail-pb.parent.head).normalized();v=rig.matrix_world.to_3x3()@(pb.tail-pb.head).normalized()
  normal=u.cross(v)
  if normal.length<.01:normal=Vector((1,0,0))
  q=normal.normalized().to_track_quat('X','Y');bend=math.degrees(u.angle(v))
  maxbend=115 if name.startswith('calf') else 90
  # Bullet's object1/object2 angular sign is opposite the geometric knee bend.
  # The earlier sign pushed the already bent shins farther toward the thighs.
  hinge=(bend-maxbend,bend-4) if name.startswith('calf') else (-bend+2,maxbend-bend)
  limits=[hinge,(-2,2),(-2,2)]
 elif name.startswith('upperarm'):
  q=(rig.matrix_world@rig.pose.bones['pelvis'].matrix).to_quaternion()@pelvis_reference.inverted()
  limits=[(-18,18),(-12,12),(-15,15)]
 elif name.startswith('thigh'):
  q=(rig.matrix_world@rig.pose.bones['pelvis'].matrix).to_quaternion()@pelvis_reference.inverted()
  limits=[(-28,28),(-12,12),(-10,10)]
 elif name.startswith(('hand','foot')):limits=[(-15,15),(-10,10),(-12,12)]
 elif name=='Head':limits=[(-22,22),(-18,18),(-25,25)]
 elif name=='neck_01':limits=[(-12,12),(-8,8),(-12,12)]
 elif name.startswith('spine_'):
  # World lateral axis at handoff: modest front/back flex, little twist.
  q=(rig.matrix_world@rig.pose.bones['pelvis'].matrix).to_quaternion()@pelvis_reference.inverted()
  flex={'spine_01':9,'spine_02':7,'spine_03':5}[name]
  limits=[(-flex,flex),(-3,3),(-3,3)]
 elif name.startswith('clavicle_'):
  limits=[(-8,8),(-6,6),(-6,6)]
 joint=constraint(parent,name,rig.matrix_world@pb.head,q,limits,name)
 if name.startswith('calf_'):
  c=joint.rigid_body_constraint
  c.keyframe_insert('limit_ang_x_lower',frame=RELEASE-1)
  c.limit_ang_x_lower=math.radians(bend-55)
  c.keyframe_insert('limit_ang_x_lower',frame=RELEASE+23)
  for fc in joint.animation_data.action.fcurves:
   for k in fc.keyframe_points:k.interpolation='LINEAR'
 joints.append(dict(parent=parent,child=name,type='GENERIC',limits_deg=limits))
core=list(spec)
# Capsules for neighboring meshes overlap deliberately. Exclude those pairs at
# handoff, while retaining self-contact between initially separated limbs.
def segment_distance(a,b,c,d):
 u=b-a;v=d-c;w=a-c;aa=u.dot(u);bb=u.dot(v);cc=v.dot(v);dd=u.dot(w);ee=v.dot(w)
 den=aa*cc-bb*bb;s=max(0,min(1,(bb*ee-cc*dd)/den)) if den>1e-9 else 0
 t=max(0,min(1,(bb*s+ee)/cc));s=max(0,min(1,(bb*t-dd)/aa))
 return (a+u*s-c-v*t).length
collision_pairs=[];axial={'pelvis','spine_01','spine_02','spine_03','neck_01','Head','clavicle_l','clavicle_r'}
for i,a in enumerate(core):
 for b in core[i+1:]:
  if any({j['parent'],j['child']}=={a,b} for j in joints):continue
  pa,pb=rig.pose.bones[a],rig.pose.bones[b]
  separation=segment_distance(rig.matrix_world@pa.head,rig.matrix_world@pa.tail,rig.matrix_world@pb.head,rig.matrix_world@pb.tail)-spec[a][0]-spec[b][0]
  if separation>.025 and not (a in axial and b in axial):
   collision_pairs.append([a,b]);continue
  constraint(a,b,Vector(),Quaternion(),None,'overlap pair '+a+' '+b)
for key,meshobj,mass in [('spear',ctx.props[b2.SPEAR],1.2),('shield',ctx.props[b2.SHIELD],3)]:
 w=meshobj.matrix_world.copy();coords=[w.inverted()@Vector(p) for p in ac.world_mesh(meshobj)[0]]
 center=sum(coords,Vector())/len(coords);offset=Matrix.Translation(center)
 mesh=bpy.data.meshes.new('Released '+key+' collision');mesh.from_pydata([list(v-center) for v in coords],[],[])
 obj=bpy.data.objects.new('Ragdoll '+key,mesh);scene.collection.objects.link(obj);obj.matrix_world=w@offset
 active(obj,mass,'CONVEX_HULL');proxies[key]=obj;offsets[key]=offset;propcoords[key]=coords
 # Released equipment may contact floor, but its initial strapped overlap must not explode the body.
 # Body-prop collisions are disabled explicitly; final intersections are audited separately.
 for name in spec:constraint(name,key,Vector(),Quaternion(),None,'equipment pair '+name+' '+key)
bpy.ops.mesh.primitive_cube_add(size=2,location=(0,0,b1.GROUND_Z-.25));ground=bpy.context.object
ground.scale=(8,8,.25);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
active(ground,1,'BOX');ground.rigid_body.type='PASSIVE';ground.name='Ragdoll ground'

# Calibrate the Bullet world at one stationary handoff pose. Starting its cache
# with moving proxies and fixed joint anchors creates spurious joint impulses.
handoff={};prop_release=RELEASE-3
for name,obj in proxies.items():
 release=prop_release if name in propbones else RELEASE;keys={};prev=None;shield_release_matrix=None
 for f in (range(release-3,release) if name=='shield' else [release-1]):
  frame(f)
  if name in propbones:
   matrix=rig.matrix_world@rig.pose.bones[propbones[name]].matrix@mounts[name]@offsets[name]
   if name=='shield':
    if shield_release_matrix is None:shield_release_matrix=matrix.copy()
    matrix=shield_release_matrix.copy()
   matrix.translation+=Vector((0,0,.01))
   if name=='shield':
    dt=(f-(release-3))/30
    matrix.translation.x+=1.2*dt
    matrix.translation.z-=.5*9.81*dt*dt
   actual=matrix@offsets[name].inverted()
   matrix.translation.z+=max(0,b1.GROUND_Z+.01-min((actual@v).z for v in propcoords[name]))
  else:
   frame(RELEASE-1)
   matrix=rig.matrix_world@rig.pose.bones[name].matrix@offsets[name]
  loc,q,scale=matrix.decompose()
  if prev:q.make_compatible(prev)
  prev=q.copy();put(keys,'location',loc,f);put(keys,'rotation_quaternion',q,f)
 ac.write_keys('Ragdoll kinematic '+name,obj,keys)
 obj.rigid_body.kinematic=True;obj.keyframe_insert('rigid_body.kinematic',frame=release-1)
 obj.rigid_body.kinematic=False;obj.keyframe_insert('rigid_body.kinematic',frame=release)
frame(RELEASE-1)
for n in spec:handoff[n]=rig.matrix_world@rig.pose.bones[n].matrix
world=scene.rigidbody_world;world.substeps_per_frame=20;world.solver_iterations=100
world.point_cache.frame_start=prop_release-3;world.point_cache.frame_end=SIM_END
scene.gravity=(0,0,-9.81);scene.frame_start=0;scene.frame_end=END
frame(world.point_cache.frame_start)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'physics.blend'))
trajectory={}
for f in range(world.point_cache.frame_start,SIM_END+1):
 frame(f);dg=bpy.context.evaluated_depsgraph_get()
 trajectory[f]={n:[list(row) for row in o.evaluated_get(dg).matrix_world] for n,o in proxies.items()}
(OUT/'trajectory.json').write_text(json.dumps(trajectory))
fall=trajectory[RELEASE]['Head'][2][3]-trajectory[SIM_END]['Head'][2][3]
assert fall>.65,('Physics did not collapse',fall)
ctx.detach();rig.animation_data_clear()
baked=[];props={'spear':[],'shield':[]};lifts=[];bone_error=[];settle_cleanup=[]
ordered=sorted(spec,key=lambda n:len(rig.pose.bones[n].parent_recursive))
for f in range(END+1):
 frame(f);b1.apply_pose(ctx,lead[min(f,RELEASE-1)])
 if f>=RELEASE:
  for name in ordered:
   pb=rig.pose.bones[name];bw=Matrix(trajectory[min(f,SIM_END)][name])@offsets[name].inverted()
   orient(rig,pb,bw.to_quaternion())
   if name=='pelvis':move_pelvis(ctx,bw.translation)
  bone_error.append(max(((rig.matrix_world@rig.pose.bones[n].matrix).translation-(Matrix(trajectory[min(f,SIM_END)][n])@offsets[n].inverted()).translation).length for n in spec))
  # Keep the freely solved buckle/impact. After contact, ease out part of the
  # armor's residual waist curl so the torso lies flat instead of arching up.
  # This is explicit art cleanup of the bake, not an additional physics claim.
  relax=.7*b1.smoothstep(32,52,min(f,SIM_END))
  if relax:
   positions={n:rig.matrix_world@rig.pose.bones[n].head for n in spec}
   pelvis=rig.pose.bones['pelvis'];pq=(rig.matrix_world@pelvis.matrix).to_quaternion()
   facing=(pq@pelvis_reference.inverted())@Vector((0,-1,0))
   flatten=facing.normalized().rotation_difference(Vector((0,0,-1)))
   orient(rig,pelvis,pq.slerp(flatten@pq,.5*relax))
   axial=(rig.matrix_world@rig.pose.bones['pelvis'].matrix).to_quaternion()@pelvis_reference.inverted()
   for n in ['spine_01','spine_02','spine_03']:
    pb=rig.pose.bones[n];q=(rig.matrix_world@pb.matrix).to_quaternion()
    orient(rig,pb,q.slerp(axial@ready_world[n],relax))
   for n in ordered:
    if n=='pelvis' or n.startswith('spine_'):continue
    orient(rig,rig.pose.bones[n],(Matrix(trajectory[min(f,SIM_END)][n])@offsets[n].inverted()).to_quaternion())
   settle_cleanup.append(dict(frame=f,weight=relax,max_joint_shift_m=max(((rig.matrix_world@rig.pose.bones[n].head)-positions[n]).length for n in spec)))
 minimum,lift=floor(ctx);lifts.append(lift);baked.append(b1.capture(rig))
 for key in props:
  if f<(prop_release-3 if key=='shield' else prop_release):matrix=rig.matrix_world@rig.pose.bones[propbones[key]].matrix@mounts[key]
  else:matrix=Matrix(trajectory[min(f,SIM_END)][key])@offsets[key].inverted()
  matrix.translation.z+=max(0,b1.GROUND_Z+.003-min((matrix@v).z for v in propcoords[key]))
  props[key].append(matrix.copy())
action=b1.write_action(ctx,'Hoplite_Bullet_'+KIND+'_Full',range(END+1),baked)
ac.play(rig,action)
for key,obj in [('spear',ctx.props[b2.SPEAR]),('shield',ctx.props[b2.SHIELD])]:
 obj.parent=None;obj.animation_data_clear();obj.rotation_mode='QUATERNION';keys={};prev=None
 for f,m in enumerate(props[key]):
  loc,q,scale=m.decompose()
  if prev:q.make_compatible(prev)
  prev=q.copy();put(keys,'location',loc,f);put(keys,'rotation_quaternion',q,f)
 ac.write_keys('Hoplite_Bullet_'+KIND+'_'+key,obj,keys)
if KIND=='back_arrow':
 b1.apply_pose(ctx,baked[0]);arrow,_=d2.make_arrow(ctx,baked[0]);ac.play(rig,action)
for o in list(collection.objects):bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.rigidbody.world_remove()
frame(0);bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'baked.blend'))
# Retain full physics at native cadence for review; 24-phase carrier resampling is deferred.
frames=list(range(1,END+2)); name='Hoplite_Bullet_'+KIND
state=dict(schema='hoplite_b1_state/1',state='death_'+KIND,rig=b1.RIG,fps=30,base=b2.BASE.name,
 finger_policy='original saved base finger local quaternions unchanged',meta=dict(kind=KIND,
 source='Blender Bullet constrained ragdoll after UAL1 reference-led onset, bounded late torso relaxation in bake',checks={'grip_height_m':b2.GRIP_HEIGHT,'game_px_per_m':60},
 props_armature_space_4x4_row_major={k:[flat(rig.matrix_world.inverted()@m) for m in rows] for k,rows in props.items()},
 arrow=d2.ARROW if KIND=='back_arrow' else None,blood=d2.BLOOD,physics_fps=30,release_frame=RELEASE,simulation_end=SIM_END,
 saved_fingers_wxyz={n:list(q) for n,q in saved_fingers.items()}),actions={name:dict(frames=frames,**b1.pose_rows(baked))})
(HERE/('death_'+KIND+'.json')).write_text(json.dumps(state,indent=1))
for n,d in rest.items():assert abs(rig.data.bones[n].length-d['length'])<1e-7
for n,h in protected.items():assert geom_hash(bpy.data.objects[n])==h,n
for n,q in saved_fingers.items():assert abs(abs(rig.pose.bones[n].rotation_quaternion.dot(q))-1)<1e-5,n
record=dict(kind=KIND,base=str(BASE),base_sha256=SHA,candidate=str(OUT/'baked.blend'),candidate_sha256=sha(OUT/'baked.blend'),
 reference_asset='art/shared_humanoid/assets/UAL1_Standard.glb',reference_sha256=sha(b1.ASSETS/'UAL1_Standard.glb'),reference_onset=donor_info,
 preservation_checkpoint=str(checkpoint),checkpoint_sha256=sha(checkpoint),kneel_reference_sha256=sha(HERE/'reference_pose.json'),correction='knees-first descent and brief support before soft Bullet forward collapse; R2 ranged protected',
 physics=dict(engine='Blender 4.4 Bullet',gravity=list(scene.gravity),bodies=len(spec),props=2,substeps=20,iterations=100,
 release_frame=RELEASE,prop_release_frame=prop_release,simulation_end=SIM_END,head_fall_m=fall,joints=joints,
 body_equipment_collisions=False,body_self_collision='enabled between initially separated capsules',enabled_collision_pairs=collision_pairs),
 protected_geometry=protected,rest=rest,saved_fingers={n:list(q) for n,q in saved_fingers.items()},saved_scales={n:list(s) for n,s in saved_scales.items()},
 floor_lift_max_m=max(lifts),floor_lifts=lifts,bone_sim_reconstruction_max_m=max(bone_error),late_torso_cleanup=settle_cleanup,
 status='candidate_pending_fresh_audit_and_Cycles_visual_review; not_exported_or_installed')
(HERE/(KIND+'_build.json')).write_text(json.dumps(record,indent=2))
assert sha(BASE)==SHA
print('BULLET_BAKED',KIND,'head fall',fall,'floor lift',max(lifts),'bone error',max(bone_error),flush=True)
