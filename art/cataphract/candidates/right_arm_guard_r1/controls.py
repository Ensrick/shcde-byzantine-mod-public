"""Candidate-only calibrated native FK limbs. Reject unsafe authoring requests."""
import bpy,math
from mathutils import Vector,Matrix
PREFIX='CAT_R1_';ROT='Cataphract anatomical bounds';LOC='Cataphract no joint translation';SCALE='Cataphract no limb stretch'
def frame(x,y):
 y=y.normalized();x=(x-y*x.dot(y)).normalized();return Matrix((x,y,x.cross(y))).transposed()
def limit(pb,lo,hi):
 c=pb.constraints.new('LIMIT_ROTATION');c.name=ROT;c.owner_space='LOCAL';c.euler_order='XYZ';c.use_transform_limit=True
 for axis,a,b in zip('xyz',lo,hi):
  setattr(c,'use_limit_'+axis,True);setattr(c,'min_'+axis,math.radians(a));setattr(c,'max_'+axis,math.radians(b))
 pb.lock_rotation=tuple(a==b for a,b in zip(lo,hi))
def frozen(pb):
 pb.lock_location=(True,)*3;pb.lock_scale=(True,)*3
 for kind,label,value in [('LIMIT_LOCATION',LOC,0),('LIMIT_SCALE',SCALE,1)]:
  c=pb.constraints.new(kind);c.name=label;c.owner_space='LOCAL'
  for axis in 'xyz':
   setattr(c,'use_min_'+axis,True);setattr(c,'use_max_'+axis,True);setattr(c,'min_'+axis,value);setattr(c,'max_'+axis,value)
def install(rig,kind,side,neutral_end):
 stems=('upperarm','lowerarm','hand') if kind=='arm' else ('thigh','calf','foot')
 originals=tuple(n+'_'+side for n in stems);up,lo,end=originals;bones=rig.data.bones
 rest={n:bones[n].matrix_local.copy() for n in originals};s,e,w=[bones[n].head_local.copy() for n in originals]
 u=(e-s).normalized();f=(w-e).normalized();h=u.cross(f);assert h.length>.01;h.normalize()
 flex=math.degrees(u.angle(f));keys=['Proximal','Hinge']+(['Twist'] if kind=='arm' else [])+['End','EndDriver']
 names={k:PREFIX+kind.upper()+'_'+side.upper()+'_'+k for k in keys}
 radial=bones['index_01_'+side].head_local-bones['pinky_01_'+side].head_local if kind=='arm' else Vector((1,0,0))
 # Arm wrist axes are radial/flexion and forearm length, independently of
 # the asymmetric source hand bind. Foot axes use its forward sole frame.
 end_y=f if kind=='arm' else Vector((0,-1,0))
 bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT');eb=rig.data.edit_bones
 def add(key,pos,r,length,parent,deform=False):
  b=eb.new(names[key]);b.head=pos;b.tail=pos+r.col[1]*length;b.align_roll(r.col[2]);b.parent=eb[parent];b.use_connect=False;b.use_deform=deform
 add('Proximal',s,frame(h,u),.12,eb[up].parent.name)
 eb[up].use_connect=False;eb[up].parent=eb[names['Proximal']]
 add('Hinge',e,frame(h,f),.12,up);eb[lo].use_connect=False;eb[lo].parent=eb[names['Hinge']]
 parent=lo
 if kind=='arm':add('Twist',e,frame(h,f),(w-e).length,lo,True);parent=names['Twist']
 add('End',w,frame(radial,end_y),.1,parent)
 add('EndDriver',w,neutral_end,.09,names['End'])
 for n,m in rest.items():eb[n].matrix=m
 bpy.ops.object.mode_set(mode='POSE')
 for n in originals:
  pb=rig.pose.bones[n];pb.rotation_mode='XYZ';pb.matrix_basis=Matrix.Identity(4);limit(pb,(0,0,0),(0,0,0));frozen(pb)
 # A native driver copies the calibrated neutral end frame without modifying
 # the original hand/foot bind or fingers. It also blocks direct deform writes.
 c=rig.pose.bones[end].constraints.new('COPY_TRANSFORMS');c.name='VG calibrated end driver';c.target=rig;c.subtarget=names['EndDriver'];c.owner_space='POSE';c.target_space='POSE'
 bounds={'Proximal':([ -110,-75,-100],[110,75,100]) if kind=='arm' else ([-60,-40,-45],[60,40,45]),
  'Hinge':([5-flex,0,0],[130-flex,0,0]) if kind=='arm' else ([2-flex,0,0],[135-flex,0,0]),
  'End':([-25,0,-15],[25,0,15]) if kind=='arm' else ([-35,-10,-25],[35,10,25]),'EndDriver':([0,0,0],[0,0,0])}
 if kind=='arm':bounds['Twist']=([0,-50,0],[0,50,0])
 for key,name in names.items():
  pb=rig.pose.bones[name];pb.rotation_mode='XYZ';pb.matrix_basis=Matrix.Identity(4);limit(pb,*bounds[key]);frozen(pb);pb['role']=kind+' '+side+' '+key
 skin=[]
 if kind=='arm':
  for obj in bpy.data.objects:
   if obj.type!='MESH' or not any(m.type=='ARMATURE' and m.object==rig for m in obj.modifiers):continue
   group=obj.vertex_groups.get(lo)
   if group is None:continue
   selected=[(v.index,next((g.weight for g in v.groups if g.group==group.index),0)) for v in obj.data.vertices]
   selected=[(i,v) for i,v in selected if v>1e-7]
   if not selected:continue
   target=obj.vertex_groups.new(name=names['Twist']);to_rig=rig.matrix_world.inverted()@obj.matrix_world
   for i,weight in selected:
    t=((to_rig@obj.data.vertices[i].co-e).dot(f))/(w-e).length;t=min(1,max(0,(t-.25)/.55));t=t*t*(3-2*t)
    group.add([i],weight*(1-t),'REPLACE')
    if t>0:target.add([i],weight*t,'REPLACE')
   skin.append(dict(mesh=obj.name,vertices=len(selected)))
  assert skin,'No actual forearm weights'
 for n,m in rest.items():assert max(abs(m[i][j]-rig.data.bones[n].matrix_local[i][j]) for i in range(4) for j in range(4))<2e-6,n
 bpy.ops.object.mode_set(mode='OBJECT');bpy.context.view_layer.update()
 setup=dict(kind=kind,side=side,controls=names,originals=originals,limits_deg=bounds,rest_flex_deg=flex,rest_hinge=list(h),skin=skin,
  parents={n:rig.data.bones[n].parent.name for n in list(names.values())+list(originals)},
  original_rest={n:[list(row) for row in rig.data.bones[n].matrix_local] for n in originals})
 rig['VG_anatomical_'+kind+'_'+side]=True
 return setup
def validate(rig,setup):
 if not rig.get('VG_anatomical_'+setup['kind']+'_'+setup['side']):raise ValueError('Missing protected limb')
 for n,parent in setup['parents'].items():
  if n not in rig.data.bones or rig.data.bones[n].parent.name!=parent:raise ValueError('Changed anatomical hierarchy '+n)
 for n,expected in setup['original_rest'].items():
  if max(abs(a-b) for rowa,rowb in zip(expected,rig.data.bones[n].matrix_local) for a,b in zip(rowa,rowb))>2e-6:raise ValueError('Changed original bind '+n)
 bounds={**setup['limits_deg'],**{n:([0,0,0],[0,0,0]) for n in setup['originals']}}
 for key,(lo,hi) in bounds.items():
  name=setup['controls'].get(key,key);pb=rig.pose.bones.get(name)
  if pb is None:raise ValueError('Missing control '+name)
  if pb.rotation_mode!='XYZ':raise ValueError('Changed guarded rotation mode '+name)
  expected={ROT,LOC,SCALE}
  if name==setup['originals'][2]:expected.add('VG calibrated end driver')
  if {c.name for c in pb.constraints}!=expected:raise ValueError('Unexpected limb constraint '+name)
  c=pb.constraints.get(ROT)
  if c is None or c.type!='LIMIT_ROTATION' or c.mute or c.influence!=1 or c.owner_space!='LOCAL' or c.euler_order!='XYZ':raise ValueError('Disabled rotation guard '+name)
  for axis,a,b in zip('xyz',lo,hi):
   if not getattr(c,'use_limit_'+axis) or abs(getattr(c,'min_'+axis)-math.radians(a))>1e-6 or abs(getattr(c,'max_'+axis)-math.radians(b))>1e-6:raise ValueError('Widened bounds '+name)
  for label,value in [(LOC,0),(SCALE,1)]:
   c=pb.constraints.get(label)
   if c is None or c.mute or c.influence!=1 or c.owner_space!='LOCAL':raise ValueError('Disabled transform guard '+name)
   for axis in 'xyz':
    if not getattr(c,'use_min_'+axis) or not getattr(c,'use_max_'+axis) or abs(getattr(c,'min_'+axis)-value)>1e-6 or abs(getattr(c,'max_'+axis)-value)>1e-6:raise ValueError('Changed transform guard '+name)
 c=rig.pose.bones[setup['originals'][2]].constraints.get('VG calibrated end driver')
 if c is None or c.type!='COPY_TRANSFORMS' or c.mute or c.influence!=1 or c.target!=rig or c.subtarget!=setup['controls']['EndDriver'] or c.owner_space!='POSE' or c.target_space!='POSE':raise ValueError('Missing end driver')
def set_pose(rig,setup,proximal=(0,0,0),flex=None,twist=0,end=(0,0,0)):
 validate(rig,setup);flex=setup['rest_flex_deg'] if flex is None else flex
 values={'Proximal':proximal,'Hinge':(flex-setup['rest_flex_deg'],0,0),'End':end}
 if setup['kind']=='arm':values['Twist']=(0,twist,0)
 elif twist!=0:raise ValueError('Knee/calf axial twist prohibited')
 for key,angles in values.items():
  lo,hi=setup['limits_deg'][key]
  if len(angles)!=3 or any(not math.isfinite(v) or v<a or v>b for v,a,b in zip(angles,lo,hi)):raise ValueError('Unsafe '+key+' request '+str(angles))
 for key,angles in values.items():rig.pose.bones[setup['controls'][key]].rotation_euler=tuple(math.radians(x) for x in angles)
 bpy.context.view_layer.update()
