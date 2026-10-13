"""Candidate-only arm controls; fixed shoulder swing cone and hinge enforcement.

Calibrated from the author's normal-fist E, never a failed trial. Original bind,
weights, hierarchy and fingers stay intact. Source deform channels are preserved
but driven by an explicit nondeforming control chain in this candidate only.
Bounds are local alert-production safeguards, not universal clinical ROM.
"""
import bpy,math,json
from mathutils import Vector,Matrix,Quaternion
PREFIX='VG_NATURAL_R4_'
def frame(x,y):
 y=y.normalized();x=(x-y*x.dot(y)).normalized();return Matrix((x,y,x.cross(y))).transposed()
def matrix_at(p,r):
 m=r.to_4x4();m.translation=p;return m
def freeze(pb,loc=(0,0,0)):
 pb.lock_location=(True,)*3;pb.lock_scale=(True,)*3
 for typ,label,values in [('LIMIT_LOCATION','R4 fixed joint position',loc),('LIMIT_SCALE','R4 fixed segment scale',(1,1,1))]:
  c=pb.constraints.new(typ);c.name=label;c.owner_space='LOCAL';c.use_transform_limit=True
  for a,v in zip('xyz',values):setattr(c,'use_min_'+a,True);setattr(c,'use_max_'+a,True);setattr(c,'min_'+a,v);setattr(c,'max_'+a,v)
def ring(name,radius):
 # Blender bone custom shapes are meshes. This wire ring is a control only.
 verts=[(radius*math.cos(i*math.tau/32),0,radius*math.sin(i*math.tau/32)) for i in range(32)];mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[(i,(i+1)%32) for i in range(32)],[]);ob=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(ob);ob.hide_render=True;ob.hide_set(True);return ob
def install(rig,neutral):
 names={k:PREFIX+k for k in ['Shoulder','Elbow','ForearmRoll','UpperDriver','LowerDriver','HandDriver']};assert not any(n in rig.data.bones for n in names.values())
 u,l,w=[Matrix(neutral[n]) for n in ['upperarm_r','lowerarm_r','hand_r']];s,e,p=[m.translation.copy() for m in [u,l,w]];ua=(e-s).normalized();fa=(p-e).normalized();h=ua.cross(fa).normalized();flex=math.degrees(ua.angle(fa));assert 15<flex<80
 anchored_shoulder=rig.pose.bones['upperarm_r'].head.copy();shift=rig.data.bones['upperarm_r'].head_local-s
 mats={'Shoulder':matrix_at(s,frame(h,ua)),'Elbow':matrix_at(e,frame(h,fa)),'ForearmRoll':matrix_at(e,frame(h,fa)),'UpperDriver':u.copy(),'LowerDriver':l.copy(),'HandDriver':w.copy()}
 for m in mats.values():m.translation+=shift
 parents={'Shoulder':'clavicle_r','Elbow':names['Shoulder'],'ForearmRoll':names['Elbow'],'UpperDriver':names['Shoulder'],'LowerDriver':names['ForearmRoll'],'HandDriver':names['ForearmRoll']}
 rest={b.name:b.matrix_local.copy() for b in rig.data.bones};original_parents={b.name:b.parent.name if b.parent else None for b in rig.data.bones}
 bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
 for k,n in names.items():
  b=rig.data.edit_bones.new(n);m=mats[k];b.head=m.translation;b.tail=m.translation+m.to_3x3().col[1]*.08;b.align_roll(m.to_3x3().col[2]);b.use_deform=False;b.parent=rig.data.edit_bones[parents[k]];b.use_connect=False
 bpy.ops.object.mode_set(mode='OBJECT');bpy.context.view_layer.update();shoulder=rig.pose.bones[names['Shoulder']];shoulder.rotation_mode='QUATERNION';target=mats['Shoulder'].copy();target.translation=anchored_shoulder;shoulder.matrix=target;bpy.context.view_layer.update();q0=shoulder.rotation_quaternion.copy();loc=shoulder.location.copy();freeze(shoulder,loc)
 profile={'schema':'varangian_natural_arm_guard/1','names':names,'neutral_flex_deg':flex,'shoulder_reference_q':list(q0),'shoulder_reference_location':list(loc),'swing_cone_deg':80,'shoulder_twist_deg':[-40,40],'native_elbow_flex_deg':[5,125],'forearm_roll_deg':[-80,80],'alert_elbow_flex_deg':[45,100],'elbow_outward_min_m':.035,'elbow_surface_clearance_min_m':.045,'original_rest':{n:[list(x) for x in m] for n,m in rest.items()},'original_parents':original_parents,'neutral':neutral}
 for k in ['swing_x','swing_z','twist']:
  shoulder[k]=0.;shoulder.id_properties_ui(k).update(min=-math.radians(80 if k!='twist' else 40),max=math.radians(80 if k!='twist' else 40),description='R4 constrained shoulder '+k)
 shoulder['swing_cone_deg']=80.;shoulder['twist_limit_deg']=40.
 # Native expression drivers project swing-vector magnitude onto an80deg cone,
 # clamp independent axial twist, and compose q0 * swing * twist. No Python handler.
 a='sqrt(sx*sx+sz*sz)';angle='min('+a+',1.3962634015954636)';t='max(-0.6981317007977318,min(0.6981317007977318,tw))';cw='cos(('+angle+')/2)';k='sin(('+angle+')/2)/max('+a+',0.000000001)';ct='cos(('+t+')/2)';st='sin(('+t+')/2)'
 q=[f'({cw})*({ct})',f'({k})*(sx*({ct})-sz*({st}))',f'({cw})*({st})',f'({k})*(sz*({ct})+sx*({st}))']
 w0,x0,y0,z0=q0;expressions=[f'{w0}*({q[0]})-{x0}*({q[1]})-{y0}*({q[2]})-{z0}*({q[3]})',f'{w0}*({q[1]})+{x0}*({q[0]})+{y0}*({q[3]})-{z0}*({q[2]})',f'{w0}*({q[2]})-{x0}*({q[3]})+{y0}*({q[0]})+{z0}*({q[1]})',f'{w0}*({q[3]})+{x0}*({q[2]})-{y0}*({q[1]})+{z0}*({q[0]})']
 def drive(path,index,expr,variables):
  assert len(expr)<255,('Native expression too long',len(expr));fc=shoulder.driver_add(path) if index is None else shoulder.driver_add(path,index);d=fc.driver;d.type='SCRIPTED';d.expression=expr
  for vname,prop in variables:
   v=d.variables.new();v.name=vname;v.type='SINGLE_PROP';v.targets[0].id=rig;v.targets[0].data_path=f'pose.bones["{shoulder.name}"]["{prop}"]'
 # Short native intermediate expressions avoid Blender's255-character field.
 basic={'sw':cw,'sx':f'({k})*sx','sz':f'({k})*sz','ct':ct,'st':st}
 for name,expr in basic.items():
  shoulder['guard_'+name]=0.;drive('["guard_'+name+'"]',None,expr,[('sx','swing_x'),('sz','swing_z'),('tw','twist')])
 combined={'qw':'sw*ct','qx':'sx*ct-sz*st','qy':'sw*st','qz':'sz*ct+sx*st'}
 for name,expr in combined.items():
  shoulder['guard_'+name]=0.;drive('["guard_'+name+'"]',None,expr,[(n,'guard_'+n) for n in basic])
 expressions=[f'({w0})*qw-({x0})*qx-({y0})*qy-({z0})*qz',f'({w0})*qx+({x0})*qw+({y0})*qz-({z0})*qy',f'({w0})*qy-({x0})*qz+({y0})*qw+({z0})*qx',f'({w0})*qz+({x0})*qy-({y0})*qx+({z0})*qw']
 for i,expr in enumerate(expressions):drive('rotation_quaternion',i,expr,[(n,'guard_'+n) for n in combined])
 elbow=rig.pose.bones[names['Elbow']];elbow.rotation_mode='XYZ';freeze(elbow);elbow.lock_rotation=(False,True,True);c=elbow.constraints.new('LIMIT_ROTATION');c.name='R4 single elbow hinge';c.owner_space='LOCAL';c.euler_order='XYZ';c.use_transform_limit=True
 for axis,lo,hi in [('x',5-flex,125-flex),('y',0,0),('z',0,0)]:setattr(c,'use_limit_'+axis,True);setattr(c,'min_'+axis,math.radians(lo));setattr(c,'max_'+axis,math.radians(hi))
 roll=rig.pose.bones[names['ForearmRoll']];roll.rotation_mode='XYZ';freeze(roll);roll.lock_rotation=(True,False,True);c=roll.constraints.new('LIMIT_ROTATION');c.name='R4 measured forearm axial turn';c.owner_space='LOCAL';c.euler_order='XYZ';c.use_transform_limit=True
 for axis,lo,hi in [('x',0,0),('y',-80,80),('z',0,0)]:setattr(c,'use_limit_'+axis,True);setattr(c,'min_'+axis,math.radians(lo));setattr(c,'max_'+axis,math.radians(hi))
 for k,n in [('UpperDriver','upperarm_r'),('LowerDriver','lowerarm_r'),('HandDriver','hand_r')]:
  pb=rig.pose.bones[names[k]];pb.rotation_mode='XYZ';freeze(pb);c=pb.constraints.new('LIMIT_ROTATION');c.name='R4 frozen driver offset';c.owner_space='LOCAL';c.euler_order='XYZ';c.use_transform_limit=True
  for axis in 'xyz':setattr(c,'use_limit_'+axis,True);setattr(c,'min_'+axis,0);setattr(c,'max_'+axis,0)
  original=rig.pose.bones[n];c=original.constraints.new('COPY_TRANSFORMS');c.name='R4 constrained arm output';c.target=rig;c.subtarget=names[k];c.owner_space='POSE';c.target_space='POSE';original.lock_location=(True,)*3;original.lock_scale=(True,)*3
 shoulder.custom_shape=ring(PREFIX+'ShoulderRing',.3);elbow.custom_shape=ring(PREFIX+'ElbowRing',.2);roll.custom_shape=ring(PREFIX+'ForearmRing',.18);bpy.context.view_layer.update()
 profile['drivers']=[{'data_path':fc.data_path,'array_index':fc.array_index,'expression':fc.driver.expression,'variables':[(v.name,v.type,v.targets[0].id.name,v.targets[0].data_path) for v in fc.driver.variables]} for fc in rig.animation_data.drivers]
 profile['constraint_signatures']={n:constraint_signature(rig.pose.bones[n]) for n in list(names.values())+['upperarm_r','lowerarm_r','hand_r']};profile['shape_names']={k:rig.pose.bones[names[k]].custom_shape.name for k in ['Shoulder','Elbow','ForearmRoll']};profile=json.loads(json.dumps(profile));rig['R4_arm_profile']=json.dumps(profile)
 for n,m in rest.items():assert max(abs(a-b) for ra,rb in zip(m,rig.data.bones[n].matrix_local) for a,b in zip(ra,rb))<1e-6 and original_parents[n]==(rig.data.bones[n].parent.name if rig.data.bones[n].parent else None)
 return profile
def requested_from_target(rig,profile,upper_direction,forearm_direction):
 neutral=profile['neutral'];u,l,w=[Matrix(neutral[n]) for n in ['upperarm_r','lowerarm_r','hand_r']];u0=(l.translation-u.translation).normalized();f0=(w.translation-l.translation).normalized();h0=u0.cross(f0).normalized();ut=Vector(upper_direction).normalized();ft=Vector(forearm_direction).normalized();ht=ut.cross(ft).normalized();q=u0.rotation_difference(ut);hm=q@h0;tw=math.atan2(ut.dot(hm.cross(ht)),hm.dot(ht));q=Quaternion(ut,tw)@q
 ctrl=rig.pose.bones[profile['names']['Shoulder']];desired=matrix_at(u.translation,q.to_matrix()@frame(h0,u0));local=ctrl.bone.convert_local_to_pose(desired,ctrl.bone.matrix_local,parent_matrix=ctrl.parent.matrix,parent_matrix_local=ctrl.parent.bone.matrix_local,invert=True).to_quaternion();delta=Quaternion(profile['shoulder_reference_q']).inverted()@local;delta.normalize();twist=Quaternion((delta.w,0,delta.y,0));twist.normalize();swing=delta@twist.inverted();swing.normalize();axis,angle=swing.to_axis_angle()
 return {'swing_x':axis.x*angle,'swing_z':axis.z*angle,'twist':2*math.atan2(twist.y,twist.w),'flex_deg':math.degrees(ut.angle(ft))}
def set_request(rig,profile,values):
 sx,sz,tw=[values[k] for k in ['swing_x','swing_z','twist']];flex=values['flex_deg'];roll=values.get('forearm_roll_deg',0);
 if not all(math.isfinite(x) for x in [sx,sz,tw,flex,roll]):raise ValueError('Nonfinite arm request')
 if not profile['forearm_roll_deg'][0]<=roll<=profile['forearm_roll_deg'][1]:raise ValueError('Unsafe forearm axial request')
 if math.hypot(sx,sz)>math.radians(profile['swing_cone_deg']) or not math.radians(profile['shoulder_twist_deg'][0])<=tw<=math.radians(profile['shoulder_twist_deg'][1]) or not profile['alert_elbow_flex_deg'][0]<=flex<=profile['alert_elbow_flex_deg'][1]:raise ValueError('R4 unsafe authoring request '+str(values))
 pb=rig.pose.bones[profile['names']['Shoulder']]
 for k in ['swing_x','swing_z','twist']:pb[k]=values[k]
 rig.pose.bones[profile['names']['ForearmRoll']].rotation_euler=(0,math.radians(roll),0);rig.pose.bones[profile['names']['Elbow']].rotation_euler=(math.radians(flex-profile['neutral_flex_deg']),0,0);rig.update_tag(refresh={'OBJECT'});bpy.context.view_layer.update()
 assert all(fc.driver.is_valid for fc in rig.animation_data.drivers),'Invalid native guard driver'
def observe(rig,profile):
 s,e,w=[rig.matrix_world@rig.pose.bones[n].head for n in ['upperarm_r','lowerarm_r','hand_r']];out=(rig.matrix_world.to_3x3()@(rig.pose.bones['clavicle_r'].head-rig.pose.bones['clavicle_l'].head)).normalized();pb=rig.pose.bones[profile['names']['Shoulder']];delta=Quaternion(profile['shoulder_reference_q']).inverted()@pb.matrix_basis.to_quaternion();tw=Quaternion((delta.w,0,delta.y,0));tw.normalize();sw=delta@tw.inverted();sw.normalize()
 signed_tw=math.degrees(2*math.atan2(tw.y,tw.w));signed_tw=(signed_tw+180)%360-180
 rb=rig.pose.bones[profile['names']['ForearmRoll']];rlocal=rb.bone.convert_local_to_pose(rb.matrix,rb.bone.matrix_local,parent_matrix=rb.parent.matrix,parent_matrix_local=rb.parent.bone.matrix_local,invert=True).to_euler('XYZ');eb=rig.pose.bones[profile['names']['Elbow']];evaluated_local=eb.bone.convert_local_to_pose(eb.matrix,eb.bone.matrix_local,parent_matrix=eb.parent.matrix,parent_matrix_local=eb.parent.bone.matrix_local,invert=True)
 return {'shoulder':list(s),'elbow':list(e),'wrist':list(w),'elbow_outward_m':(e-s).dot(out),'upper_length_m':(e-s).length,'lower_length_m':(w-e).length,'flex_deg':math.degrees((e-s).angle(w-e)),'swing_deg':math.degrees(min(sw.angle,math.tau-sw.angle)),'twist_deg':signed_tw,'elbow_control_euler':list(evaluated_local.to_euler('XYZ')),'forearm_control_euler':list(rlocal),'forearm_roll_deg':math.degrees(rlocal.y)}
def constraint_signature(pb):
 out=[]
 for c in pb.constraints:
  d={'name':c.name,'type':c.type,'mute':c.mute,'influence':c.influence,'owner_space':c.owner_space,'target_space':c.target_space}
  for k in ['use_transform_limit','euler_order','subtarget','mix_mode']+[p+'_'+a for p in ['use_min','use_max','use_limit','min','max'] for a in 'xyz']:
   if hasattr(c,k):d[k]=getattr(c,k)
  if hasattr(c,'target'):d['target']=c.target.name if c.target else None
  out.append(d)
 return out
def validate(rig,profile,clearance=None):
 if json.loads(rig['R4_arm_profile'])!=profile:raise ValueError('Changed frozen R4 joint profile')
 drivers=[{'data_path':fc.data_path,'array_index':fc.array_index,'expression':fc.driver.expression,'variables':[(v.name,v.type,v.targets[0].id.name,v.targets[0].data_path) for v in fc.driver.variables]} for fc in rig.animation_data.drivers]
 if json.dumps(drivers)!=json.dumps(profile['drivers']) or not all(fc.driver.is_valid for fc in rig.animation_data.drivers):raise ValueError('Missing/changed/invalid native shoulder drivers')
 for n,c in profile['constraint_signatures'].items():
  if constraint_signature(rig.pose.bones[n])!=c:raise ValueError('Changed R4 joint constraints '+n)
 for k,n in profile['shape_names'].items():
  if rig.pose.bones[profile['names'][k]].custom_shape.name!=n:raise ValueError('Missing arm control shape')
 x=observe(rig,profile)
 if max(abs(x['forearm_control_euler'][i]) for i in [0,2])>1e-5 or not profile['forearm_roll_deg'][0]-.001<=x['forearm_roll_deg']<=profile['forearm_roll_deg'][1]+.001:raise ValueError('Forearm axial guard violation')
 if not profile['alert_elbow_flex_deg'][0]-1e-3<=x['flex_deg']<=profile['alert_elbow_flex_deg'][1]+1e-3:raise ValueError('Elbow alert bend envelope')
 if x['elbow_outward_m']<profile['elbow_outward_min_m']:raise ValueError('Elbow inside shoulder envelope')
 if x['swing_deg']>profile['swing_cone_deg']+.001 or not profile['shoulder_twist_deg'][0]-.001<=x['twist_deg']<=profile['shoulder_twist_deg'][1]+.001:raise ValueError('Shoulder cone/twist violation')
 if max(abs(x['elbow_control_euler'][i]) for i in [1,2])>1e-5:raise ValueError('Off-axis elbow rotation')
 neutral=profile['neutral'];s,e,w=[Matrix(neutral[n]).translation for n in ['upperarm_r','lowerarm_r','hand_r']]
 if max(abs(x['upper_length_m']-(e-s).length),abs(x['lower_length_m']-(w-e).length))>3e-6:raise ValueError('Segment stretch')
 if clearance:
  if clearance['elbow_nearest_chest_m']<profile['elbow_surface_clearance_min_m'] or any(z['disjoint_chest_pairs'] for z in clearance['parts'].values()):raise ValueError('Actual mixed elbow/chest contact')
 return x
