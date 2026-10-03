"""Whole-body transition targets with exact original palm sockets and fingers."""
import bpy,sys,math,inspect,textwrap
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent;ART=UNIT.parent
sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/actions'),str(UNIT/'carry_candidate'),str(UNIT/'aim_candidate')]
import anim_cookbook as ac,gear_kit as gk,b1_common as b1,b2_common as arm,closer_carry_common as cc,elbow_coverage_r24 as ec
cc.GRIPS['l']-=Vector((0,0,.27))

def smooth(u):
 u=max(0.,min(1.,u));return u*u*u*(u*(u*6-15)+10)

def mix_matrix(a,b,u):
 la,qa,sa=a.decompose();lb,qb,sb=b.decompose()
 return Matrix.LocRotScale(la.lerp(lb,u),qa.slerp(qb,u),sa.lerp(sb,u))

class Motion:
 def __init__(self):
  self.ctx=b1.Ctx();self.rig=self.ctx.rig;self.prop=bpy.data.objects['Sol_Hand_Siphon'];self.scene=bpy.context.scene;self.rest={}
  for s in 'lr':
   data=arm.arm_rest(self.rig,s);pb=self.rig.pose.bones
   axis=(pb['hand_'+s].matrix.inverted()@((pb['index_01_'+s].head+pb['pinky_01_'+s].head)*.5)).normalized()
   C=data['lo_to_hand'].to_matrix();C=(C@axis).rotation_difference(Vector((0,1,0))).to_matrix()@C
   data['C']=np.array(C);data['lo_to_hand']=C.to_quaternion();self.rest[s]=data
  code=textwrap.dedent(inspect.getsource(b1.solve_limb)).replace('bend = (mid - root) - u * (mid - root).dot(u)','bend = Vector(bend_hint) - u * Vector(bend_hint).dot(u)')
  ns=dict(b1.__dict__);exec(code,ns);self.stable_leg=ns['solve_limb']
 def sample(self,body,prop,frame):
  ac.play(self.rig,bpy.data.actions[body]);self.prop.animation_data_clear()
  if prop:ac.play(self.prop,bpy.data.actions[prop])
  self.scene.frame_set(int(math.floor(frame)),subframe=frame%1);bpy.context.view_layer.update()
  return self.snapshot()
 def snapshot(self):
  pb=self.rig.pose.bones;mw=self.rig.matrix_world
  out={'pose':b1.capture(self.rig),'world':self.prop.matrix_world.copy(),'basis':self.prop.matrix_basis.copy(),'palms':{},'poles':{},'refs':{},'feet':{},'knee_poles':{}}
  for s in 'lr':
   out['palms'][s]=(mw@pb['hand_'+s].matrix@arm.palm_socket(s)).to_3x3().normalized()
   sh,el,wr=(pb[n+'_'+s].head for n in ('upperarm','lowerarm','hand'));axis=(wr-sh).normalized();p=el-sh-axis*(el-sh).dot(axis);assert p.length>.001
   out['poles'][s]=(mw.to_3x3()@p.normalized()).normalized()
   out['refs'][s]={n:pb[n+'_'+s].matrix.to_3x3().normalized().copy() for n in ('upperarm','lowerarm')}
   th,ca,fo=(pb[n] for n in b1.LEGS[s]);axis=(fo.head-th.head).normalized();p=ca.head-th.head-axis*(ca.head-th.head).dot(axis);assert p.length>.001
   out['knee_poles'][s]=p.normalized();out['feet'][s]={'point':mw@fo.head,'rot':fo.matrix.to_quaternion(),'sole':b1.sole_min(self.ctx,s)}
  out['grip_diagnostics']=cc.measurements(self.rig,self.prop)
  return out
 def arms(self,body,world,palms,poles,refs,previous=None,limit=10.5,validate=True):
  b1.apply_pose(self.ctx,body);self.prop.animation_data_clear();inv=self.rig.matrix_world.inverted();ir=np.array(inv.to_3x3());it=np.array(inv.translation);report={}
  for s in 'lr':
   cap=limit[s] if isinstance(limit,dict) else limit
   pr,pt=arm._socket_np(s);rot=np.array(palms[s]);hr=ir@rot@pr.T;wr=(np.array(world@cc.GRIPS[s])-rot@pr.T@pt)@ir.T+it
   candidates=arm.arm_candidates(self.rest[s],np.array(self.rig.pose.bones['upperarm_'+s].head),wr[None,:],hr[None,:,:],np.array((inv.to_3x3()@poles[s]).normalized()),arm.torso_frame(self.ctx),np.arange(-60,60.1,.5),75,mats=True)
   c=candidates;cost=arm.arm_cost(c,.08,cap,twist_range=(-65,65))
   for n,k in [('upperarm','r_up'),('lowerarm','r_lo')]:
    ref=np.array(refs[s][n]);ang=np.degrees(np.arccos(np.clip((np.trace(ref.T@c[k],axis1=-2,axis2=-1)-1)/2,-1,1)));cost+=3*ang
    if previous is not None:
     ref=np.array(previous[s][n]);ang=np.degrees(np.arccos(np.clip((np.trace(ref.T@c[k],axis1=-2,axis2=-1)-1)/2,-1,1)));cost+=2*ang
   invalid=(c['wrist_deg']>cap)|(np.abs(c['twist'])>65)|(c['bend']<15)|(c['bend']>145)|(c['short']>1e-5)|(c['pen']>.03)
   cost[invalid]=np.inf
   if not np.isfinite(cost).any():
    gates={'wrist':c['wrist_deg']<=cap,'twist':np.abs(c['twist'])<=65,'bend':(c['bend']>=15)&(c['bend']<=145),'reach':c['short']<=1e-5,'clearance':c['pen']<=.03}
    return None,{'failure':s,'min_wrist':float(c['wrist_deg'].min()),'short':float(c['short'].min()),'passing_gates':{k:int(v.sum()) for k,v in gates.items()},'best_unfiltered':{k:float(c[k].ravel()[np.argmin(c['wrist_deg'])]) for k in ('twist','bend','pen','swivel')}}
   i,j=np.unravel_index(np.argmin(cost),cost.shape);v={k:(val[i,j] if isinstance(val,np.ndarray) else val) for k,val in c.items()};v.update(hand_rot=hr,wrist=wr);arm.apply_arm(self.ctx,s,v)
   report[s]={k:float(v[k]) for k in ('wrist_deg','twist','bend','swivel','pen','short')}
  self.prop.matrix_world=world;bpy.context.view_layer.update();report['grips']=cc.measurements(self.rig,self.prop);report['contacts']=ec.contacts(cc,self.prop) if validate else {}
  return b1.capture(self.rig),report
 def bridge(self,a,b,count=49,clearance=0.,feet=True,palm_bias=(0.,0.),palm_mode='prop',validate=True,pivot=False):
  poses=[];mounts=[];rows=[];previous=None
  # Source contracts differ: R24's accepted static firing fit uses a 20-degree
  # diagnostic cap; the reviewed ready fit stays under 10.5. Never impose the
  # rest cap on that existing firing endpoint, or raise above its original cap.
  caps={s:20. if max(a['grip_diagnostics'][s]['wrist_knuckle_axis_deg'],b['grip_diagnostics'][s]['wrist_knuckle_axis_deg'])>10.5 else 10.5 for s in 'lr'}
  assert all(max(a['grip_diagnostics'][s]['wrist_knuckle_axis_deg'],b['grip_diagnostics'][s]['wrist_knuckle_axis_deg'])<=20.01 for s in 'lr')
  deltas={s:(b['feet'][s]['point']-a['feet'][s]['point']).xy.length for s in 'lr'}
  first=max('lr',key=lambda s:a['feet'][s]['sole']) if abs(a['feet']['l']['sole']-a['feet']['r']['sole'])>.01 else 'l'
  order=[first,next(s for s in 'lr' if s!=first)]
  for index in range(count):
   t=index/(count-1);u=smooth(t);body=b1.interp([a['pose'],b['pose']],u)
   if 0<index<count-1 and feet:
    b1.apply_pose(self.ctx,body)
    # Small lateral weight shift away from the currently stepping foot.
    lateral=0.
    targets={};rotations={};poles_k={}
    for number,s in enumerate(order):
     begin,end=(.06,.50) if number==0 else (.50,.94)
     if begin<t<end and deltas[s]>.025:lateral+=(-1 if s=='l' else 1)*.012*math.sin(math.pi*(t-begin)/(end-begin))
    shift=self.rig.matrix_world.inverted().to_3x3()@Vector((lateral,0,0));local=b1.parent_frame(self.rig,'pelvis').to_3x3().inverted()@shift
    body['pelvis']=(body['pelvis'][0],body['pelvis'][1]+local);b1.apply_pose(self.ctx,body)
    for number,s in enumerate(order):
     begin,end=(.06,.50) if number==0 else (.50,.94)
     progress=smooth((t-begin)/(end-begin)) if deltas[s]>.025 else u
     target=a['feet'][s]['point'].lerp(b['feet'][s]['point'],progress)
     if deltas[s]>.025 and begin<t<end:target.z+=min(.055,.025+deltas[s]*.10)*math.sin(math.pi*(t-begin)/(end-begin))**2
     targets[s]=target;poles_k[s]=a['knee_poles'][s].lerp(b['knee_poles'][s],u).normalized();rotations[s]=a['feet'][s]['rot'].slerp(b['feet'][s]['rot'],progress)
    lower=0.
    for s in 'lr':
     th,ca,fo=(self.rig.pose.bones[n] for n in b1.LEGS[s]);root=self.rig.matrix_world@th.head;length=(ca.head-th.head).length+(fo.head-ca.head).length-.0005
     xy=(root-targets[s]).xy.length;assert xy<length,('unreachable leg horizontally',s,xy,length)
     lower=max(lower,root.z-targets[s].z-math.sqrt(length*length-xy*xy))
    assert lower<.03,('pelvis support lowering',index,lower)
    if lower>0:
     shift=self.rig.matrix_world.inverted().to_3x3()@Vector((0,0,-lower));local=b1.parent_frame(self.rig,'pelvis').to_3x3().inverted()@shift
     body['pelvis']=(body['pelvis'][0],body['pelvis'][1]+local);b1.apply_pose(self.ctx,body)
    for s in 'lr':
     short=self.stable_leg(self.ctx,b1.LEGS[s],targets[s],rotations[s],poles_k[s])
     assert short<.006,('leg reach',index,s,short)
    body=b1.capture(self.rig)
   world=mix_matrix(a['world'],b['world'],u)
   if pivot:
    grip=(a['world']@cc.GRIPS['r']).lerp(b['world']@cc.GRIPS['r'],u)
    world.translation=grip-world.to_3x3()@cc.GRIPS['r']
   world.translation+=Vector((0,-clearance*math.sin(math.pi*t)**2,0))
   palms={}
   for s in 'lr':
    if palm_mode=='prop':
     pa=a['world'].to_3x3().normalized().inverted()@a['palms'][s];pb=b['world'].to_3x3().normalized().inverted()@b['palms'][s]
     palms[s]=world.to_3x3().normalized()@pa.to_quaternion().slerp(pb.to_quaternion(),u).to_matrix()
    elif palm_mode=='forearm':
     ra=a['refs'][s]['lowerarm'];rb=b['refs'][s]['lowerarm'];pr,pt=arm._socket_np(s)
     ha=self.rig.matrix_world.to_3x3().inverted()@a['palms'][s]@Matrix(pr.T.tolist());hb=self.rig.matrix_world.to_3x3().inverted()@b['palms'][s]@Matrix(pr.T.tolist())
     qa=(ra.inverted()@ha).to_quaternion();qb=(rb.inverted()@hb).to_quaternion()
     palms[s]=self.rig.matrix_world.to_3x3()@ra.to_quaternion().slerp(rb.to_quaternion(),u).to_matrix()@qa.slerp(qb,u).to_matrix()@Matrix(pr.tolist())
    else:palms[s]=a['palms'][s].to_quaternion().slerp(b['palms'][s].to_quaternion(),u).to_matrix()
   weight=math.sin(math.pi*t)**2
   axis=(world.to_3x3()@cc.UP_LOCAL).normalized();barrel=world.to_3x3().col[2].normalized()
   palms['l']=Quaternion(barrel,math.radians(palm_bias[1]*weight)).to_matrix()@Quaternion(axis,math.radians(palm_bias[0]*weight)).to_matrix()@palms['l']
   poles={s:a['poles'][s].lerp(b['poles'][s],u).normalized() for s in 'lr'}
   refs={s:{n:a['refs'][s][n].to_quaternion().slerp(b['refs'][s][n].to_quaternion(),u).to_matrix() for n in ('upperarm','lowerarm')} for s in 'lr'}
   if index in (0,count-1):
    p=a if index==0 else b;b1.apply_pose(self.ctx,p['pose']);self.prop.animation_data_clear();self.prop.matrix_basis=p['basis'];bpy.context.view_layer.update();pose=b1.capture(self.rig);r={'grips':cc.measurements(self.rig,self.prop),'contacts':ec.contacts(cc,self.prop) if validate else {},'endpoint':True}
   else:pose,r=self.arms(body,world,palms,poles,refs,previous,limit=caps,validate=validate)
   if pose is None:return None,{'frame':index+1,**r}
   if max(x['grip_error_mm'] for x in r['grips'].values())>.02 or any(r['contacts'].values()):return None,{'frame':index+1,**r}
   poses.append(pose);mounts.append(self.prop.matrix_basis.copy());previous={s:{n:self.rig.pose.bones[n+'_'+s].matrix.to_3x3().normalized().copy() for n in ('upperarm','lowerarm')} for s in 'lr'}
   rows.append({'frame':index+1,'u':u,'grips':r['grips'],'joint_caps':caps,'joints':{s:r.get(s) for s in 'lr'},'sole':{s:b1.sole_min(self.ctx,s) for s in 'lr'},'step_order':order,'contacts':r['contacts']})
  return (poses,mounts),rows
 def write(self,name,poses,mounts,fps=40):
  times=list(range(1,len(poses)+1));a=b1.write_action(self.ctx,name,times,poses);keys={}
  for n,q in self.ctx.finger_pose.items():
   for i in range(4):keys[(f'pose.bones["{n}"].rotation_quaternion',i)]=[v for t in times for v in (t,q[i])]
  ac.replace_keys(a,keys);keys={};prev=None
  for t,m in zip(times,mounts):
   loc,q,s=m.decompose()
   if prev is not None and prev.dot(q)<0:q.negate()
   prev=q.copy()
   for field,vs in [('location',loc),('rotation_quaternion',q),('scale',s)]:
    for i,v in enumerate(vs):keys.setdefault((field,i),[]).extend([t,float(v)])
  pa=ac.write_keys(name+'_Prop',self.prop,keys);a.use_fake_user=pa.use_fake_user=True
  for action in (a,pa):
   for fc in ac.channelbag(action).fcurves:
    for k in fc.keyframe_points:k.interpolation='LINEAR'
  return {'body':a.name,'prop':pa.name,'range':[1,len(poses)],'fps':fps,'seconds':(len(poses)-1)/fps}
