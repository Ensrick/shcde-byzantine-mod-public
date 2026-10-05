"""Lord left-arm candidate controls, calibrated in the preserved A-pose.

No triangle-fitting orient() call is used. A fixed, source-calibrated hinge
drives the elbow. Angles are local authoring limits, not medical certification.
"""
import bpy,math
from mathutils import Vector,Matrix
PREFIX='LORD_R8_R_';ROT='R7 calibrated rotation bounds';LOC='R7 no joint translation';SCALE='R7 fixed joint scale'
BOUNDS={'Shoulder':((-25,-50,-25),(60,50,25)),
        'Elbow':((5,0,0),(120,0,0)),
        'Forearm':((0,-90,0),(0,90,0)),
        'Wrist':((-12,0,-10),(12,0,10))}
def frame(x,y):
 y=Vector(y).normalized();x=Vector(x)-y*Vector(x).dot(y);x.normalize()
 return Matrix((x,y,x.cross(y))).transposed()
def rigid(M):return Matrix.LocRotScale(M.translation,M.to_quaternion(),Vector((1,1,1)))
def bounds(pb,lo,hi,scale=(1,1,1)):
 pb.rotation_mode='XYZ';pb.lock_location=(True,)*3;pb.lock_scale=(True,)*3
 c=pb.constraints.new('LIMIT_ROTATION');c.name=ROT;c.owner_space='LOCAL';c.euler_order='XYZ';c.use_transform_limit=True
 for axis,a,b in zip('xyz',lo,hi):
  setattr(c,'use_limit_'+axis,True);setattr(c,'min_'+axis,math.radians(a));setattr(c,'max_'+axis,math.radians(b))
 pb.lock_rotation=tuple(a==b for a,b in zip(lo,hi))
 for kind,label,values in [('LIMIT_LOCATION',LOC,(0,0,0)),('LIMIT_SCALE',SCALE,scale)]:
  c=pb.constraints.new(kind);c.name=label;c.owner_space='LOCAL'
  for axis,value in zip('xyz',values):
   setattr(c,'use_min_'+axis,True);setattr(c,'use_max_'+axis,True);setattr(c,'min_'+axis,value);setattr(c,'max_'+axis,value)
def copy_pose(pb,target):
 c=pb.constraints.new('COPY_TRANSFORMS');c.name='R7 native pose driver';c.target=pb.id_data;c.subtarget=target;c.owner_space='POSE';c.target_space='POSE'
def install(rig,glove_long_hand_local):
 original=('upperarm_r','lowerarm_r','hand_r');pose={n:rig.pose.bones[n].matrix.copy() for n in original}
 rest={b.name:b.matrix_local.copy() for b in rig.data.bones}
 S,E,W=[pose[n].translation for n in original];U=(E-S).normalized();F=(W-E).normalized();H=U.cross(F)
 assert H.length>.05,'Calibrate elbow direction from a non-collinear reference, not a target triangle'
 H.normalize();flex=math.degrees(U.angle(F))
 names={key:PREFIX+key for key in ['Shoulder','UpperDriver','Elbow','LowerDriver','Forearm','TwistDriver','TwistSkin','Wrist','HandDriver']}
 # Desired neutral controller frames are in the measured posed rig space.
 desired={'Shoulder':Matrix.Translation(S)@frame(H,U).to_4x4(),
          'UpperDriver':rigid(pose[original[0]]),
          'Elbow':Matrix.Translation(E)@frame(H,F).to_4x4(),
          'LowerDriver':rigid(pose[original[1]]),
          'Forearm':Matrix.Translation(E)@frame(H,F).to_4x4(),
          'TwistDriver':rigid(pose[original[1]])}
 radial=rig.pose.bones['index_01_r'].head-rig.pose.bones['pinky_01_r'].head
 desired['Wrist']=Matrix.Translation(W)@frame(radial,F).to_4x4();desired['HandDriver']=rigid(pose[original[2]])
 parents={'Shoulder':rig.data.bones[original[0]].parent.name,'UpperDriver':names['Shoulder'],
          'Elbow':names['UpperDriver'],'LowerDriver':names['Elbow'],'Forearm':names['LowerDriver'],
          'TwistDriver':names['Forearm'],'Wrist':names['Forearm'],'HandDriver':names['Wrist']}
 bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT');eb=rig.data.edit_bones
 actual={};calculated={}
 for key,M in desired.items():
  parent=parents[key]
  parent_rest=calculated[parent] if parent in calculated else rest[parent]
  parent_pose=actual[parent] if parent in actual else rig.pose.bones[parent].matrix
  R=parent_rest@parent_pose.inverted()@M
  b=eb.new(names[key]);b.head=R.translation;b.tail=R.translation+R.col[1].to_3d()*.12;b.align_roll(R.col[2].to_3d())
  b.parent=eb[parent];b.use_connect=False;b.use_deform=False
  actual[b.name]=M;calculated[b.name]=b.matrix.copy()
 # The skin helper retains the ORIGINAL lower-arm bind, so zero twist is
 # deformation-identical despite our controllers using pose-space calibration.
 b=eb.new(names['TwistSkin']);lo=eb['lowerarm_r']
 b.head=lo.head.copy();b.tail=lo.tail.copy();b.align_roll(lo.matrix.col[2].to_3d());b.parent=lo.parent;b.use_connect=False;b.use_deform=True
 bpy.ops.object.mode_set(mode='OBJECT');bpy.context.view_layer.update()
 for key in desired:
  lo,hi=BOUNDS.get(key,((0,0,0),(0,0,0)))
  if key=='Elbow':lo=(lo[0]-flex,0,0);hi=(hi[0]-flex,0,0)
  p=rig.pose.bones[names[key]];p.matrix_basis=Matrix.Identity(4)
  scale=pose['hand_r'].to_scale() if key=='HandDriver' else Vector((1,1,1))
  p.scale=scale;bounds(p,lo,hi,scale)
 for n,key in zip(original,['UpperDriver','LowerDriver','HandDriver']):
  pb=rig.pose.bones[n];pb.matrix_basis=Matrix.Identity(4);bounds(pb,(0,0,0),(0,0,0));copy_pose(pb,names[key])
 pb=rig.pose.bones[names['TwistSkin']];pb.matrix_basis=Matrix.Identity(4);bounds(pb,(0,0,0),(0,0,0));copy_pose(pb,names['TwistDriver'])
 bpy.context.view_layer.update()
 maxerror=max(max(abs(pose[n][i][j]-rig.pose.bones[n].matrix[i][j]) for i in range(4) for j in range(4)) for n in original)
 assert maxerror<3e-6,('neutral controller calibration',maxerror)
 for n,M in rest.items():assert max(abs(M[i][j]-rig.data.bones[n].matrix_local[i][j]) for i in range(4) for j in range(4))<2e-6,n
 setup={'names':names,'neutral_flex_deg':flex,'neutral_hinge_axis_rig':list(H),'neutral_matrices':{n:[list(row) for row in M] for n,M in pose.items()},
        'original_rest':{n:[list(row) for row in M] for n,M in rest.items()},'parents':{n:rig.data.bones[n].parent.name for n in names.values()},
        'constraints':{n:[(c.name,c.type) for c in rig.pose.bones[n].constraints] for n in list(names.values())+list(original)},
        'neutral_max_matrix_error':maxerror,'guard_profile':{'elbow_below_shoulder_m':.13,'elbow_outside_m':[.025,.15],
        'elbow_forward_m':[-.03,.16],'upperarm_from_down_deg':55,'glove_to_forearm_max_deg':8},
        'glove_long_hand_local':list(glove_long_hand_local),'protected_nonleft_joints':None}
 return setup
def validate(rig,setup):
 names=setup['names']
 for n,parent in setup['parents'].items():
  if n not in rig.data.bones or rig.data.bones[n].parent.name!=parent:raise ValueError('Changed control hierarchy '+n)
 for n,M in setup['original_rest'].items():
  if max(abs(M[i][j]-rig.data.bones[n].matrix_local[i][j]) for i in range(4) for j in range(4))>2e-6:raise ValueError('Changed bind frame '+n)
 for key,n in names.items():
  lo,hi=BOUNDS.get(key,((0,0,0),(0,0,0)))
  if key=='Elbow':lo=(lo[0]-setup['neutral_flex_deg'],0,0);hi=(hi[0]-setup['neutral_flex_deg'],0,0)
  pb=rig.pose.bones[n];c=pb.constraints.get(ROT)
  if pb.rotation_mode!='XYZ' or not all(pb.lock_location) or not all(pb.lock_scale):raise ValueError('Changed controller transform mode '+n)
  if tuple(pb.lock_rotation)!=tuple(a==b for a,b in zip(lo,hi)):raise ValueError('Changed controller axis locks '+n)
  if not c or c.mute or c.influence!=1 or c.owner_space!='LOCAL' or c.euler_order!='XYZ':raise ValueError('Missing rotation guard '+n)
  for a,x,y in zip('xyz',lo,hi):
   if not getattr(c,'use_limit_'+a) or abs(getattr(c,'min_'+a)-math.radians(x))>1e-6 or abs(getattr(c,'max_'+a)-math.radians(y))>1e-6:raise ValueError('Altered rotation limits '+n)
  for label,value in [(LOC,(0,0,0)),(SCALE,(1,1,1))]:
   c=pb.constraints.get(label)
   if not c or c.mute or c.influence!=1 or c.owner_space!='LOCAL':raise ValueError('Disabled translation/scale guard '+n)
   expected=Matrix(setup['neutral_matrices']['hand_r']).to_scale() if key=='HandDriver' and label==SCALE else value
   for a,v in zip('xyz',expected):
    if not getattr(c,'use_min_'+a) or not getattr(c,'use_max_'+a) or abs(getattr(c,'min_'+a)-v)>1e-6 or abs(getattr(c,'max_'+a)-v)>1e-6:raise ValueError('Altered fixed transform '+n)
 for n in ['upperarm_r','lowerarm_r','hand_r',names['TwistSkin']]:
  p=rig.pose.bones[n]
  if p.rotation_mode!='XYZ' or not all(p.lock_location) or not all(p.lock_rotation) or not all(p.lock_scale):raise ValueError('Changed original-bone locks '+n)
  for label in [ROT,LOC,SCALE]:
   c=p.constraints.get(label)
   if not c or c.mute or c.influence!=1 or c.owner_space!='LOCAL':raise ValueError('Disabled original-bone guard '+n)
   if label==ROT:
    if c.euler_order!='XYZ':raise ValueError('Changed original-bone rotation mode '+n)
    for a in 'xyz':
     if not getattr(c,'use_limit_'+a) or abs(getattr(c,'min_'+a))>1e-6 or abs(getattr(c,'max_'+a))>1e-6:raise ValueError('Widened original-bone rotation guard '+n)
   else:
    value=1 if label==SCALE else 0
    for a in 'xyz':
     if not getattr(c,'use_min_'+a) or not getattr(c,'use_max_'+a) or abs(getattr(c,'min_'+a)-value)>1e-6 or abs(getattr(c,'max_'+a)-value)>1e-6:raise ValueError('Widened original-bone fixed transform '+n)
  expected={'upperarm_r':names['UpperDriver'],'lowerarm_r':names['LowerDriver'],'hand_r':names['HandDriver'],names['TwistSkin']:names['TwistDriver']}[n]
  c=p.constraints.get('R7 native pose driver')
  if not c or c.mute or c.influence!=1 or c.target!=rig or c.subtarget!=expected or c.owner_space!='POSE' or c.target_space!='POSE':raise ValueError('Disabled calibrated driver '+n)
def measure(rig,setup):
 S=rig.pose.bones['upperarm_r'].head;E=rig.pose.bones['lowerarm_r'].head;W=rig.pose.bones['hand_r'].head
 left=(rig.pose.bones['upperarm_r'].head-rig.pose.bones['upperarm_l'].head).normalized()
 up=(rig.pose.bones['Head'].head-rig.pose.bones['pelvis'].head).normalized();forward=-left.cross(up).normalized()
 U=(E-S).normalized();F=(W-E).normalized();hinge=rig.pose.bones[setup['names']['Elbow']].matrix.col[0].to_3d().normalized()
 glove=(rig.pose.bones['hand_r'].matrix.to_3x3()@Vector(setup['glove_long_hand_local'])).normalized()
 return {'elbow_below_shoulder_m':(S-E).dot(up),'elbow_outside_m':(E-S).dot(left),
         'elbow_forward_m':(E-S).dot(forward),'upperarm_from_down_deg':math.degrees(U.angle(-up)),
         'signed_elbow_flex_deg':math.degrees(math.atan2(hinge.dot(U.cross(F)),U.dot(F))),
         'elbow_plane_residual':abs(F.dot(hinge)),'actual_glove_to_forearm_deg':math.degrees(glove.angle(F)),
         'positions':{'shoulder':list(S),'elbow':list(E),'wrist':list(W)}}
def profile(rig,setup):
 d=measure(rig,setup);p=setup['guard_profile']
 print('## Right evaluated guard profile',d,flush=True)
 if d['elbow_below_shoulder_m']<p['elbow_below_shoulder_m']:raise ValueError('Guard elbow raised too high')
 if not p['elbow_outside_m'][0]<=d['elbow_outside_m']<=p['elbow_outside_m'][1]:raise ValueError('Guard elbow sideways/inside chest')
 if not p['elbow_forward_m'][0]<=d['elbow_forward_m']<=p['elbow_forward_m'][1]:raise ValueError('Guard elbow forward/back profile')
 if d['upperarm_from_down_deg']>p['upperarm_from_down_deg']:raise ValueError('Guard upper arm too elevated')
 if not 4.9<=d['signed_elbow_flex_deg']<=120.1 or d['elbow_plane_residual']>1e-5:raise ValueError('Signed elbow hinge violated')
 if d['actual_glove_to_forearm_deg']>p['glove_to_forearm_max_deg']+.001:raise ValueError('Actual glove/wrist bends beyond idle profile')
 return d
def set_pose(rig,setup,shoulder=(0,0,0),flex=None,forearm=0,wrist=(0,0,0)):
 validate(rig,setup);flex=setup['neutral_flex_deg'] if flex is None else flex
 values={'Shoulder':shoulder,'Elbow':(flex,0,0),'Forearm':(0,forearm,0),'Wrist':wrist}
 for k,v in values.items():
  lo,hi=BOUNDS[k]
  if len(v)!=3 or any(not math.isfinite(x) or x<a or x>b for x,a,b in zip(v,lo,hi)):raise ValueError('Invalid '+k+' input '+str(v))
 before={n:rig.pose.bones[n].matrix_basis.copy() for n in setup['names'].values()}
 try:
  for key,values in values.items():
   if key=='Elbow':values=(values[0]-setup['neutral_flex_deg'],0,0)
   rig.pose.bones[setup['names'][key]].rotation_euler=tuple(math.radians(x) for x in values)
  bpy.context.view_layer.update();return profile(rig,setup)
 except Exception:
  for n,M in before.items():rig.pose.bones[n].matrix_basis=M
  bpy.context.view_layer.update();raise
