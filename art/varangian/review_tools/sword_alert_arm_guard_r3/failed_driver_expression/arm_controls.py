"""Candidate-only arm controls; fixed shoulder swing cone and hinge enforcement.

Calibrated from the author's normal-fist E, never a failed trial. Original bind,
weights, hierarchy and fingers stay intact. Source deform channels are preserved
but driven by an explicit nondeforming control chain in this candidate only.
Bounds are local alert-production safeguards, not universal clinical ROM.
"""
import bpy,math,json
from mathutils import Vector,Matrix,Quaternion
PREFIX='VG_ALERT_R3_'
def frame(x,y):
 y=y.normalized();x=(x-y*x.dot(y)).normalized();return Matrix((x,y,x.cross(y))).transposed()
def matrix_at(p,r):
 m=r.to_4x4();m.translation=p;return m
def freeze(pb,loc=(0,0,0)):
 pb.lock_location=(True,)*3;pb.lock_scale=(True,)*3
 for typ,label,values in [('LIMIT_LOCATION','R3 fixed joint position',loc),('LIMIT_SCALE','R3 fixed segment scale',(1,1,1))]:
  c=pb.constraints.new(typ);c.name=label;c.owner_space='LOCAL';c.use_transform_limit=True
  for a,v in zip('xyz',values):setattr(c,'use_min_'+a,True);setattr(c,'use_max_'+a,True);setattr(c,'min_'+a,v);setattr(c,'max_'+a,v)
def ring(name,radius):
 # Blender bone custom shapes are meshes. This wire ring is a control only.
 verts=[(radius*math.cos(i*math.tau/32),0,radius*math.sin(i*math.tau/32)) for i in range(32)];mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[(i,(i+1)%32) for i in range(32)],[]);ob=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(ob);ob.hide_render=True;ob.hide_set(True);return ob
def install(rig,neutral):
 names={k:PREFIX+k for k in ['Shoulder','Elbow','UpperDriver','LowerDriver','HandDriver']};assert not any(n in rig.data.bones for n in names.values())
 u,l,w=[Matrix(neutral[n]) for n in ['upperarm_r','lowerarm_r','hand_r']];s,e,p=[m.translation.copy() for m in [u,l,w]];ua=(e-s).normalized();fa=(p-e).normalized();h=ua.cross(fa).normalized();flex=math.degrees(ua.angle(fa));assert 15<flex<80
 mats={'Shoulder':matrix_at(s,frame(h,ua)),'Elbow':matrix_at(e,frame(h,fa)),'UpperDriver':u,'LowerDriver':l,'HandDriver':w};parents={'Shoulder':'clavicle_r','Elbow':names['Shoulder'],'UpperDriver':names['Shoulder'],'LowerDriver':names['Elbow'],'HandDriver':names['Elbow']}
 rest={b.name:b.matrix_local.copy() for b in rig.data.bones};original_parents={b.name:b.parent.name if b.parent else None for b in rig.data.bones}
 bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
 for k,n in names.items():
  b=rig.data.edit_bones.new(n);m=mats[k];b.head=m.translation;b.tail=m.translation+m.to_3x3().col[1]*.08;b.align_roll(m.to_3x3().col[2]);b.use_deform=False;b.parent=rig.data.edit_bones[parents[k]];b.use_connect=False
 bpy.ops.object.mode_set(mode='OBJECT');bpy.context.view_layer.update();shoulder=rig.pose.bones[names['Shoulder']];shoulder.rotation_mode='QUATERNION';shoulder.matrix=mats['Shoulder'];bpy.context.view_layer.update();q0=shoulder.rotation_quaternion.copy();loc=shoulder.location.copy();freeze(shoulder,loc)
 profile={'schema':'varangian_alert_arm_guard/1','names':names,'neutral_flex_deg':flex,'shoulder_reference_q':list(q0),'shoulder_reference_location':list(loc),'swing_cone_deg':80,'shoulder_twist_deg':[-40,40],'native_elbow_flex_deg':[5,125],'alert_elbow_flex_deg':[45,100],'elbow_outward_min_m':.035,'elbow_surface_clearance_min_m':.045,'original_rest':{n:[list(x) for x in m] for n,m in rest.items()},'original_parents':original_parents,'neutral':neutral}
 for k in ['swing_x','swing_z','twist']:
  shoulder[k]=0.;shoulder.id_properties_ui(k).update(min=-math.radians(80 if k!='twist' else 40),max=math.radians(80 if k!='twist' else 40),description='R3 constrained shoulder '+k)
 shoulder['swing_cone_deg']=80.;shoulder['twist_limit_deg']=40.
 # Native expression drivers project swing-vector magnitude onto an80deg cone,
 # clamp independent axial twist, and compose q0 * swing * twist. No Python handler.
 a='sqrt(sx*sx+sz*sz)';angle='min('+a+',1.3962634015954636)';t='max(-0.6981317007977318,min(0.6981317007977318,tw))';cw='cos(('+angle+')/2)';k='sin(('+angle+')/2)/max('+a+',0.000000001)';ct='cos(('+t+')/2)';st='sin(('+t+')/2)'
 q=[f'({cw})*({ct})',f'({k})*(sx*({ct})-sz*({st}))',f'({cw})*({st})',f'({k})*(sz*({ct})+sx*({st}))']
 w0,x0,y0,z0=q0;expressions=[f'{w0}*({q[0]})-{x0}*({q[1]})-{y0}*({q[2]})-{z0}*({q[3]})',f'{w0}*({q[1]})+{x0}*({q[0]})+{y0}*({q[3]})-{z0}*({q[2]})',f'{w0}*({q[2]})-{x0}*({q[3]})+{y0}*({q[0]})+{z0}*({q[1]})',f'{w0}*({q[3]})+{x0}*({q[2]})-{y0}*({q[1]})+{z0}*({q[0]})']
 for i,expr in enumerate(expressions):
  d=shoulder.driver_add('rotation_quaternion',i).driver;d.type='SCRIPTED';d.expression=expr
  for vname,prop in [('sx','swing_x'),('sz','swing_z'),('tw','twist')]:
   v=d.variables.new();v.name=vname;v.type='SINGLE_PROP';v.targets[0].id=rig;v.targets[0].data_path=f'pose.bones["{shoulder.name}"]["{prop}"]'
 elbow=rig.pose.bones[names['Elbow']];elbow.rotation_mode='XYZ';freeze(elbow);elbow.lock_rotation=(False,True,True);c=elbow.constraints.new('LIMIT_ROTATION');c.name='R3 single elbow hinge';c.owner_space='LOCAL';c.euler_order='XYZ';c.use_transform_limit=True
 for axis,lo,hi in [('x',5-flex,125-flex),('y',0,0),('z',0,0)]:setattr(c,'use_limit_'+axis,True);setattr(c,'min_'+axis,math.radians(lo));setattr(c,'max_'+axis,math.radians(hi))
 for k,n in [('UpperDriver','upperarm_r'),('LowerDriver','lowerarm_r'),('HandDriver','hand_r')]:
  pb=rig.pose.bones[names[k]];pb.rotation_mode='XYZ';freeze(pb);c=pb.constraints.new('LIMIT_ROTATION');c.name='R3 frozen driver offset';c.owner_space='LOCAL';c.euler_order='XYZ';c.use_transform_limit=True
  for axis in 'xyz':setattr(c,'use_limit_'+axis,True);setattr(c,'min_'+axis,0);setattr(c,'max_'+axis,0)
  original=rig.pose.bones[n];c=original.constraints.new('COPY_TRANSFORMS');c.name='R3 constrained arm output';c.target=rig;c.subtarget=names[k];c.owner_space='POSE';c.target_space='POSE';original.lock_location=(True,)*3;original.lock_scale=(True,)*3
 shoulder.custom_shape=ring(PREFIX+'ShoulderRing',.3);elbow.custom_shape=ring(PREFIX+'ElbowRing',.2);rig['R3_arm_profile']=json.dumps(profile);bpy.context.view_layer.update()
 for n,m in rest.items():assert max(abs(a-b) for ra,rb in zip(m,rig.data.bones[n].matrix_local) for a,b in zip(ra,rb))<1e-6 and original_parents[n]==(rig.data.bones[n].parent.name if rig.data.bones[n].parent else None)
 return profile
def requested_from_target(rig,profile,upper_direction,forearm_direction):
 neutral=profile['neutral'];u,l,w=[Matrix(neutral[n]) for n in ['upperarm_r','lowerarm_r','hand_r']];u0=(l.translation-u.translation).normalized();f0=(w.translation-l.translation).normalized();h0=u0.cross(f0).normalized();ut=Vector(upper_direction).normalized();ft=Vector(forearm_direction).normalized();ht=ut.cross(ft).normalized();q=u0.rotation_difference(ut);hm=q@h0;tw=math.atan2(ut.dot(hm.cross(ht)),hm.dot(ht));q=Quaternion(ut,tw)@q
 ctrl=rig.pose.bones[profile['names']['Shoulder']];desired=matrix_at(u.translation,q.to_matrix()@frame(h0,u0));local=ctrl.bone.convert_local_to_pose(desired,ctrl.bone.matrix_local,parent_matrix=ctrl.parent.matrix,parent_matrix_local=ctrl.parent.bone.matrix_local,invert=True).to_quaternion();delta=Quaternion(profile['shoulder_reference_q']).inverted()@local;delta.normalize();twist=Quaternion((delta.w,0,delta.y,0));twist.normalize();swing=delta@twist.inverted();swing.normalize();axis,angle=swing.to_axis_angle()
 return {'swing_x':axis.x*angle,'swing_z':axis.z*angle,'twist':2*math.atan2(twist.y,twist.w),'flex_deg':math.degrees(ut.angle(ft))}
def set_request(rig,profile,values):
 sx,sz,tw=[values[k] for k in ['swing_x','swing_z','twist']];flex=values['flex_deg'];assert all(math.isfinite(x) for x in [sx,sz,tw,flex])
 if math.hypot(sx,sz)>math.radians(profile['swing_cone_deg']) or not math.radians(profile['shoulder_twist_deg'][0])<=tw<=math.radians(profile['shoulder_twist_deg'][1]) or not profile['alert_elbow_flex_deg'][0]<=flex<=profile['alert_elbow_flex_deg'][1]:raise ValueError('R3 unsafe authoring request '+str(values))
 pb=rig.pose.bones[profile['names']['Shoulder']]
 for k in ['swing_x','swing_z','twist']:pb[k]=values[k]
 rig.pose.bones[profile['names']['Elbow']].rotation_euler=(math.radians(flex-profile['neutral_flex_deg']),0,0);rig.update_tag(refresh={'OBJECT'});bpy.context.view_layer.update()
def observe(rig,profile):
 s,e,w=[rig.matrix_world@rig.pose.bones[n].head for n in ['upperarm_r','lowerarm_r','hand_r']];out=(rig.matrix_world.to_3x3()@(rig.pose.bones['clavicle_r'].head-rig.pose.bones['clavicle_l'].head)).normalized();pb=rig.pose.bones[profile['names']['Shoulder']];delta=Quaternion(profile['shoulder_reference_q']).inverted()@pb.matrix_basis.to_quaternion();tw=Quaternion((delta.w,0,delta.y,0));tw.normalize();sw=delta@tw.inverted();sw.normalize()
 return {'shoulder':list(s),'elbow':list(e),'wrist':list(w),'elbow_outward_m':(e-s).dot(out),'upper_length_m':(e-s).length,'lower_length_m':(w-e).length,'flex_deg':math.degrees((e-s).angle(w-e)),'swing_deg':math.degrees(sw.angle),'twist_deg':math.degrees(2*math.atan2(tw.y,tw.w)),'elbow_control_euler':list(rig.pose.bones[profile['names']['Elbow']].matrix_basis.to_euler('XYZ'))}
