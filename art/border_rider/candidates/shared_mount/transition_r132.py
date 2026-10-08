"""Isolated mounted bow-to-spear target-driven prototype, original fists.

UAL1 PickUp_Table is inspected as timing/body-weight reference only; it is
not an exact mounted donor. Both calibrated whole arm chains are fitted to
reachable weapon frames. Original fixed model, saddle case and source scenes
remain unchanged. Limits are local conservative art guides, not clinical ROM.
"""
import sys,json,math,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(H),str(R/'art/border_rider')]
import br_common as br
from bow_case_r122 import world_co,rigid
O=R/'art/border_rider/review/transition_r132';W=O/'_work'
START=R/'art/border_rider/review/empty_case_r131/_work/Border_Rider_Standing_Shot_Empty_Case_R131.blend'
END=R/'art/border_rider/review/head_target_r130/_work/Border_Rider_Medium_Target_Gaze_R130.blend'
NATIVE=R/'art/border_rider/review/head_target_r130/_work/Border_Rider_Medium_Gaze_Native_R130.blend'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def smooth(u):
 u=max(0,min(1,u));return u*u*u*(10-15*u+6*u*u)
def blend(a,b,u):
 la,qa,sa=a.decompose();lb,qb,sb=b.decompose()
 if qa.dot(qb)<0:qb.negate()
 return Matrix.LocRotScale(la.lerp(lb,u),qa.slerp(qb,u),sa.lerp(sb,u))
def axes(y,h):
 y=y.normalized();h=(h-y*h.dot(y)).normalized();return Matrix((h,y,h.cross(y))).transposed()
def physical(p,side):
 w=p.head('hand_'+side);pts=[p.head(n+'_01_'+side) for n in ('index','middle','ring','pinky')]
 y=(sum(pts,Vector())/4-w).normalized();x=pts[0]-pts[-1];x=(x-y*x.dot(y)).normalized();return Matrix((x,y,x.cross(y))).transposed()
def calibrate(p,side):
 up,lo,ha=('upperarm_'+side,'lowerarm_'+side,'hand_'+side)
 u=(p.head(lo)-p.head(up)).normalized();f=(p.head(ha)-p.head(lo)).normalized();h=u.cross(f).normalized()
 assert h.length>.9
 return dict(hinge_upper=p.m[up].to_3x3().inverted()@h,hinge_lower=p.m[lo].to_3x3().inverted()@h,radial=p.m[lo].to_3x3().inverted()@physical(p,side).col[0])
def metrics(p,side,cal):
 up,lo,ha=('upperarm_'+side,'lowerarm_'+side,'hand_'+side)
 u=(p.head(lo)-p.head(up)).normalized();f=(p.head(ha)-p.head(lo)).normalized();ph=physical(p,side)
 radial=ph.col[0]-f*ph.col[0].dot(f);ref=p.m[lo].to_3x3()@cal['radial'];ref-=f*ref.dot(f)
 radial.normalize();ref.normalize()
 return dict(flex_deg=math.degrees(u.angle(f)),wrist_bend_deg=math.degrees(ph.col[1].angle(f)),wrist_twist_deg=math.degrees(math.atan2(f.dot(ref.cross(radial)),ref.dot(radial))),hinge_error_deg=math.degrees(u.cross(f).normalized().angle((p.m[up].to_3x3()@cal['hinge_upper']).normalized())))
def fit(p,target,side,cal,prior,rolls=None,socket=None,weapon=None,free_hand=None,pole_goal=None,goal_weight=0,pole_start=None):
 up,lo,ha=('upperarm_'+side,'lowerarm_'+side,'hand_'+side);choices=[];S=p.head(up);a=p.length[up];b=p.length[lo]
 hand_targets=[(0,target)] if rolls is None else [(roll,weapon@Matrix.Rotation(math.radians(roll),4,'Z')@socket.inverted()) for roll in rolls]
 for roll,t in hand_targets:
  d=t.translation-S;distance=d.length
  if not abs(a-b)+.002<distance<a+b-.002:continue
  axis=d.normalized();oldpole=(pole_start if pole_start is not None else prior.head(lo))-S;pole=oldpole-axis*oldpole.dot(axis)
  if pole.length<.01:pole=Vector((1 if side=='l' else -1,.1,-.5));pole-=axis*pole.dot(axis)
  pole.normalize()
  if pole_goal is not None:
   gp=pole_goal-S;gp-=axis*gp.dot(axis);gp.normalize()
   angle=math.atan2(axis.dot(pole.cross(gp)),pole.dot(gp));pole=Quaternion(axis,angle*goal_weight)@pole
  along=(a*a+distance*distance-b*b)/(2*distance);radius=math.sqrt(max(0,a*a-along*along))
  for deg in sorted(set(list(range(-100,101,2))+[-1,1])):
   guide=Quaternion(axis,math.radians(deg))@pole;E=S+axis*along+guide*radius;q=p.clone();yu=(E-S).normalized();yl=(t.translation-E).normalized();hinge=yu.cross(yl).normalized()
   for bone,y,h in ((up,yu,cal['hinge_upper']),(lo,yl,cal['hinge_lower'])):q.set(bone,Matrix.Translation(q.head(bone))@(axes(y,hinge)@axes(Vector((0,1,0)),h).inverted()).to_4x4())
   rot=t.to_3x3() if free_hand is None else q.m[lo].to_3x3()@free_hand
   q.set(ha,Matrix.Translation(q.head(ha))@rot.to_4x4());m=metrics(q,side,cal)
   if not (10<=m['flex_deg']<=138 and m['wrist_bend_deg']<=35.01 and abs(m['wrist_twist_deg'])<=70.01 and m['hinge_error_deg']<.12):continue
   # Keep the elbow on its side of the torso, and avoid a large discontinuous
   # swivel branch. These are scoped anatomical guides, not collision proof.
   outward=(q.head('upperarm_'+side)-q.head('upperarm_'+('r' if side=='l' else 'l'))).normalized()
   if (E-S).dot(outward)<-.025:continue
   turns=[min(math.degrees(q.m[n].to_quaternion().rotation_difference(prior.m[n].to_quaternion()).angle),360-math.degrees(q.m[n].to_quaternion().rotation_difference(prior.m[n].to_quaternion()).angle)) for n in (up,lo,ha)]
   desired_angle=math.degrees(q.m[ha].to_quaternion().rotation_difference(t.to_quaternion()).angle)
   desired_angle=min(desired_angle,360-desired_angle)
   cost=sum(v*v for v in turns)*.02+m['wrist_bend_deg']*.18+abs(m['wrist_twist_deg'])*.06+abs(roll)*.005+(desired_angle*.2 if free_hand is not None else 0)+abs(deg)*goal_weight*20
   choices.append((cost,q,dict(**m,grip_roll_deg=roll,hand_target_error_m=(q.head(ha)-t.translation).length)))
 if not choices:return None
 _,q,m=min(choices,key=lambda x:x[0]);return q,m

def reach_body(p,amount,side=35,yaw=20,back=20):
 for n,w in [('spine_01',.30),('spine_02',.35),('spine_03',.35)]:
  for axis,angle in ((Vector((0,0,1)),yaw),(Vector((1,0,0)),-back),(Vector((0,1,0)),side)):
   p.rotate(n,Quaternion(axis,math.radians(angle*amount*w)))
 return p
def main():
 assert sha(START)=='c45d164a148e0ca5d74da44fa04defe20cf1fda360197d3fa8b2bc2ca46350eb'
 assert sha(END)=='414e32803cff7fd8873c64d64102c83cc6da54835840a78b05721420cdbc379e'
 assert sha(NATIVE)=='7c9b9b66e0e37be521773886475220747cc3f79a70fa56b4b852ec1defcd3d8b'
 W.mkdir(parents=True,exist_ok=True)
 bpy.ops.wm.open_mainfile(filepath=str(END));bpy.context.scene.frame_set(466)
 end_tack=world_co(bpy.data.objects['BR_R89_Display_BR_Tack']);case_bow=bpy.data.objects['BR_R122_Cased_Cavalry_Bow'].matrix_world.copy()
 bpy.ops.wm.open_mainfile(filepath=str(NATIVE));bpy.context.scene.frame_set(1);rig=bpy.data.objects[br.RIG]
 finish={p.name:rig.matrix_world@p.matrix for p in rig.pose.bones};finish_spear=bpy.data.objects['BR_Spear'].matrix_world.copy()
 bpy.ops.wm.open_mainfile(filepath=str(START));sc=bpy.context.scene;sc.frame_set(691);rig=bpy.data.objects[br.RIG]
 align,_=rigid(end_tack,world_co(bpy.data.objects['BR_R89_Display_BR_Tack']));finish={n:align@m for n,m in finish.items()};finish_spear=align@finish_spear;case_bow=align@case_bow
 p0=br.Pose(rig).fk({p.name:p.matrix_basis.copy() for p in rig.pose.bones});init=p0.basis();endbasis={}
 for n in p0.order:
  if n not in finish:endbasis[n]=init[n].copy();continue
  par=p0.parent[n];pm=finish[par]@p0.rel[n] if par in finish else p0.rel[n]
  wanted=pm.inverted()@finish[n];loc,_,scale=init[n].decompose();endbasis[n]=Matrix.LocRotScale(loc,wanted.to_quaternion(),scale)
  if n.startswith(('index_','middle_','ring_','pinky_','thumb_')):endbasis[n]=init[n].copy()
 pend=br.Pose(rig).fk(endbasis)
 bow0=bpy.data.objects['BR_Bow'].matrix_world.copy();spear0=bpy.data.objects['BR_Spear'].matrix_world.copy()
 sockets={'l':p0.m['hand_l'].inverted()@bow0,'r':pend.m['hand_r'].inverted()@finish_spear}
 rest=br.Pose(rig).fk({n:init[n] if n.startswith(('index_','middle_','ring_','pinky_','thumb_')) else Matrix.Identity(4) for n in init})
 cal={side:calibrate(rest,side) for side in 'lr'}
 print('## R132 endpoints',json.dumps(dict(start={s:metrics(p0,s,cal[s]) for s in 'lr'},finish={s:metrics(pend,s,cal[s]) for s in 'lr'},bow0=list(bow0.translation),case_bow=list(case_bow.translation),spear_take_hand=list((spear0@sockets['r'].inverted()).translation))),flush=True)
 if '--measure-right' in sys.argv:
  measurements=[]
  for yaw in (-20,-40,-60):
   for back in (0,10,20):
    p=reach_body(p0.clone(),1,0,yaw,back);carried=p.m['spine_03']@p0.m['spine_03'].inverted()@spear0
    for offset in (-.2,0,.2,.4):
     ws=carried@Matrix.Translation((0,0,offset));target=ws@sockets['r'].inverted()
     q=fit(p,target,'r',cal['r'],p0,rolls=range(-180,181,10),socket=sockets['r'],weapon=ws)
     entry=dict(yaw=yaw,back=back,shaft_offset=offset,guarded_fit=q is not None,distance=(target.translation-p.head('upperarm_r')).length)
     if q:entry['metrics']=q[1]
     measurements.append(entry)
  (W/'right_reach_measurements.json').write_text(json.dumps(measurements,indent=2))
  print('## right feasible',json.dumps([v for v in measurements if v['guarded_fit']]),flush=True);return
 if '--measure' in sys.argv:
  measurements=[]
  for side in (25,35,45):
   for yaw in (20,35,50):
    for back in (0,10,20):
     p=reach_body(p0.clone(),1,side,yaw,back);target=case_bow@sockets['l'].inverted();dist=(target.translation-p.head('upperarm_l')).length
     entry=dict(side=side,yaw=yaw,back=back,distance=dist,reach=p.length['upperarm_l']+p.length['lowerarm_l'])
     if dist<entry['reach']-.002:
      q=fit(p,target,'l',cal['l'],p0,rolls=range(-90,91,10),socket=sockets['l'],weapon=case_bow)
      entry['guarded_fit']=q is not None
      if q:entry['metrics']=q[1]
     measurements.append(entry)
  (W/'reach_measurements.json').write_text(json.dumps(measurements,indent=2))
  print('## measured candidates',json.dumps(measurements),flush=True);return
 rows=[];previous=p0;count=85;release=None;reach_start=None;grasp=None;take_pose=None;pickup_hand=None;pickup_relative=None;pickup_elbow=None
 free_right=p0.m['lowerarm_r'].to_3x3().inverted()@p0.m['hand_r'].to_3x3()
 # Solve a feasible complete pickup pose first, then prepare its palm/forearm
 # orientation during the whole reach instead of switching control modes.
 prep=br.Pose(rig).fk({n:blend(init[n],endbasis[n],smooth(1.85/2.8)) for n in init})
 reach_body(prep,smooth(1.85/.55)*(1-smooth((1.85-1.3)/.6)))
 pp_spear=prep.m['spine_03']@p0.m['spine_03'].inverted()@spear0
 pp_socket=sockets['r']@Matrix.Translation((0,0,-.2))
 pp=fit(prep,pp_spear@pp_socket.inverted(),'r',cal['r'],p0,rolls=range(-180,181,10),socket=pp_socket,weapon=pp_spear)
 assert pp is not None,'Pickup endpoint has no guarded fit'
 pickup_goal=pp[0];pickup_goal_relative=pickup_goal.m['lowerarm_r'].to_3x3().inverted()@pickup_goal.m['hand_r'].to_3x3()
 for i in range(count):
  t=i/30;u=smooth(t/2.8);basis={n:blend(init[n],endbasis[n],u) for n in init};p=br.Pose(rig).fk(basis)
  # Seated pelvis and lower body do not leave the horse. A connected waist/
  # chest lean reaches the low aft case; no arm stretching or finger edits.
  lean=smooth(t/.55)*(1-smooth((t-1.3)/.6))
  reach_body(p,lean)
  bow=blend(bow0,case_bow,smooth(t/1.2))
  if t<=1.2:
   solved=fit(p,bow@sockets['l'].inverted(),'l',cal['l'],previous,rolls=range(-90,91,10),socket=sockets['l'],weapon=bow)
  else:
   target=blend(release,pend.m['hand_l'],smooth((t-1.2)/.65));solved=fit(p,target,'l',cal['l'],previous)
  if solved is None:
   (W/'failed_fit.json').write_text(json.dumps(dict(time_s=t,stage='left case stow',bow_position=list(bow.translation),shoulder=list(p.head('upperarm_l')),limits='bend35 twist70 elbow10..138; no widening',rows=rows),indent=2));raise RuntimeError('No guarded left stow fit at '+str(t))
  p,lm=solved
  if t<=1.2:release=p.m['hand_l'].copy()
  carried=p.m['spine_03']@p0.m['spine_03'].inverted()@spear0
  pickup_socket=sockets['r']@Matrix.Translation((0,0,-.2))
  take=carried@pickup_socket.inverted()
  if t<1.3:target=p.m['hand_r'].copy();spear=carried
  elif t<=1.85:
   if reach_start is None:reach_start=previous.m['hand_r'].copy()
   target=blend(reach_start,take,smooth((t-1.3)/.55));spear=carried
  else:
   w=smooth((t-1.85)/.95)
   pickup_socket=blend(pickup_socket,sockets['r'],w)
   target=blend(pickup_hand,pend.m['hand_r'],w)
   # Sweep around the rider's right side rather than across the shoulder:
   # the rejected path folded the elbow beyond 138 degrees at mid-travel.
   target.translation.x-=.20*math.sin(math.pi*w);target.translation.z-=.14*math.sin(math.pi*w)
   delta=target.translation-p.head('upperarm_r')
   if delta.length>.445:target.translation=p.head('upperarm_r')+delta.normalized()*.445
   spear=target@pickup_socket
  free=None;pole_goal=None;pole_start=None;goal_weight=0
  if 1.3<=t<=1.85:
   rw=smooth((t-1.3)/.55)
   free=blend(free_right.to_4x4(),pickup_goal_relative.to_4x4(),rw).to_3x3()
   pole_goal=None;pole_start=None;goal_weight=0
  if t>1.85:
   finish_relative=pend.m['lowerarm_r'].to_3x3().inverted()@pend.m['hand_r'].to_3x3()
   free=blend(pickup_relative.to_4x4(),finish_relative.to_4x4(),w).to_3x3()
   # Fixed outward guide cannot collapse onto the hand ray because the hand
   # travels below the shoulder. Blend to the approved elbow only near ready.
   pole_start=p.head('upperarm_r')+Vector((-1,0,0))
   pole_goal=pend.head('lowerarm_r');goal_weight=smooth((t-2.4)/.4)
  solved=fit(p,target,'r',cal['r'],previous,socket=pickup_socket,weapon=target@pickup_socket,free_hand=free,pole_goal=pole_goal,goal_weight=goal_weight,pole_start=pole_start)
  if solved is None:
   (W/'failed_fit.json').write_text(json.dumps(dict(time_s=t,stage='right spear take',target=list(target.translation),shoulder=list(p.head('upperarm_r')),limits='bend35 twist70 elbow10..138; no widening',rows=rows),indent=2));raise RuntimeError('No guarded right reach fit at '+str(t))
  p,rm=solved
  if t>1.85:spear=p.m['hand_r']@pickup_socket
  if 1.3<=t<=1.85:
   grasp=p.m['hand_r'].inverted()@spear;take_pose=spear.copy();pickup_hand=p.m['hand_r'].copy();pickup_relative=p.m['lowerarm_r'].to_3x3().inverted()@p.m['hand_r'].to_3x3();pickup_elbow=p.head('lowerarm_r')
  if i==0:p=p0.clone();bow=bow0.copy();spear=spear0.copy()
  rows.append(dict(time_s=t,basis={n:list(map(list,m)) for n,m in p.basis().items()},bow=list(map(list,bow)),spear=list(map(list,spear)),left=lm,right=rm));previous=p
 (W/'solved_motion.json').write_text(json.dumps(dict(rows=rows,start_pose={n:list(map(list,m)) for n,m in init.items()},finish_pose={n:list(map(list,m)) for n,m in endbasis.items()},sockets={s:list(map(list,m)) for s,m in sockets.items()},source_sha256=sha(START),native_end_sha256=sha(NATIVE)),indent=2))
 print('## R132 complete target-driven native motion fitted',len(rows),flush=True)
if __name__=='__main__':main()
