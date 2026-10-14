"""Separate additive rest motion; whole-chain guarded arm, rigid original grip."""
from pathlib import Path
import sys,json,math
import bpy,numpy as np
from mathutils import Vector,Quaternion,Matrix
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'design_r99'));import motion as a
SOURCE=json.loads((H.parent/'design_r104/scene_receipt.json').read_text(encoding='utf-8'))
NAMES=[a.ACTOR,a.HORSE,a.SWORD,a.SHIELD]
def open_source():
 assert a.g.sha(SOURCE['scene'])==SOURCE['scene_sha256']
 bpy.ops.wm.open_mainfile(filepath=SOURCE['scene']);a.frame(1)
 r=bpy.data.objects[a.ACTOR];w=bpy.data.objects[a.SWORD];sh=bpy.data.objects[a.SHIELD]
 profile=json.loads(r['cataphract_arm_guard_setup']);a.controls.validate(r,profile)
 mount=(r.matrix_world@r.pose.bones['hand_r'].matrix).inverted()@w.matrix_world
 shield=(r.matrix_world@r.pose.bones['lowerarm_l'].matrix).inverted()@sh.matrix_world
 hand=(r.matrix_world@r.pose.bones['hand_r'].matrix).translation
 points=a.surface(w);tip=Vector(points[np.argmax(np.linalg.norm(points-np.array(hand),axis=1))]);localtip=w.matrix_world.inverted()@tip
 grip=w.matrix_world.inverted()@hand
 actions={n:bpy.data.objects[n].animation_data.action for n in NAMES}
 return dict(r=r,w=w,sh=sh,profile=profile,mount=mount,shield=shield,localtip=localtip,grip=grip,source=SOURCE,actions=actions)
def arm(x,values):
 r=x['r'];a.controls.set_pose(r,x['profile'],proximal=values[:3],flex=float(values[3]),twist=float(values[4]),end=(float(values[5]),0,float(values[6])))
 x['w'].matrix_world=(r.matrix_world@r.pose.bones['hand_r'].matrix)@x['mount'];bpy.context.view_layer.update()
def fit_arm(x):
 for n in NAMES:bpy.data.objects[n].animation_data.action=None
 # Named current actual joint positions and original fitted palm/handle mount.
 target_hand=np.array([-.45,-.47,1.70]);target_elbow=np.array([-.30,-.26,1.77]);direction=np.array([-.15,-.35,-.924]);direction/=np.linalg.norm(direction)
 p=x['profile'];bounds=np.array([p['limits_deg']['Proximal'][0]+[25,-49,-20,-14],p['limits_deg']['Proximal'][1]+[115,49,20,14]],float)
 original=np.array([-32.1046,-10.4477,-26.9019,81.1895,6.59816,0,0])
 def residual(v):
  arm(x,v);r=x['r'];hand=np.array((r.matrix_world@r.pose.bones['hand_r'].matrix).translation);elbow=np.array(r.matrix_world@r.pose.bones['lowerarm_r'].matrix.translation)
  tip=np.array(x['w'].matrix_world@x['localtip']);axis=tip-hand;axis/=np.linalg.norm(axis)
  return np.r_[(hand-target_hand)*6,(elbow-target_elbow)*6,(axis-direction)*3,(v-original)/np.array([1200,1200,1200,1200,800,400,400])]
 history=[];best=(1e9,None)
 seeds=[[10,-15,-40,60,-35,5,0],[-10,60,-10,80,49,0,0],[10,-50,-60,90,49,0,0],[-20,60,20,70,-49,0,0],[50,65,-65,60,40,0,0]]
 for branch,seed in enumerate(seeds):
  v=np.clip(np.array(seed,float),bounds[0],bounds[1])
  for iteration in range(65):
   y=residual(v);score=float(y@y)
   if score<best[0]:best=(score,v.copy())
   jac=np.stack([(residual(v+np.eye(7)[j]*.12)-y)/.12 for j in range(7)],axis=1)
   step=np.linalg.solve(jac.T@jac+np.eye(7)*.0001,-jac.T@y);step=np.clip(step,-10,10)
   accepted=False
   for fraction in [1,.5,.2,.08]:
    trial=np.clip(v+step*fraction,bounds[0],bounds[1]);q=residual(trial)
    if float(q@q)<score:v=trial;accepted=True;break
   history.append({'branch':branch,'iteration':iteration,'cost':score,'values':v.tolist()})
   if not accepted or np.max(np.abs(step))<.002:break
 # Refine active bounds with projected coordinate steps; the joint solve must
 # not keep an outward Jacobian step pinned forever at one control limit.
 v=best[1].copy()
 for step_size in [4,2,1,.5,.2]:
  for repeat in range(15):
   changed=False
   for j in range(7):
    for sign in [-1,1]:
     trial=v.copy();trial[j]=np.clip(v[j]+sign*step_size,bounds[0,j],bounds[1,j]);q=residual(trial);score=float(q@q)
     if score<best[0]:best=(score,trial.copy());v=trial;changed=True
   if not changed:break
 values=best[1];arm(x,values)
 r=x['r'];hand=np.array((r.matrix_world@r.pose.bones['hand_r'].matrix).translation);tip=np.array(x['w'].matrix_world@x['localtip']);axis=tip-hand;axis/=np.linalg.norm(axis)
 receipt={'native_guarded_arm':values.tolist(),'target_hand':target_hand.tolist(),'target_elbow':target_elbow.tolist(),'target_blade_direction':direction.tolist(),'actual_hand':hand.tolist(),'actual_tip':tip.tolist(),'actual_blade_direction':axis.tolist(),'fit_cost':best[0],'iterations':history,'operation':'Seven calibrated native controls fitted together; original hand shape, fingers, palm-relative saber attachment and native guard retained. No joint translation, stretch or change to original deform bones.'}
 (H/'arm_fit.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');return values
def glance(t):
 # Eight-second loop: neutral, look-right/hold, return/pause, look-left/hold,
 # return/pause. Quintic smooth steps give zero velocity/acceleration at holds.
 knots=[(0,0),(.7,0),(1.5,1),(2.3,1),(3.2,0),(4.0,0),(4.9,-1),(5.8,-1),(6.8,0),(8,0)]
 for (u,a0),(v,b0) in zip(knots,knots[1:]):
  if u<=t<=v:
   q=(t-u)/(v-u);q=q*q*q*(q*(q*6-15)+10);return a0+(b0-a0)*q
 return 0
def edit(x,source_frame,seconds,values):
 for n in NAMES:bpy.data.objects[n].animation_data.action=x['actions'][n]
 a.frame(source_frame)
 for n in NAMES:bpy.data.objects[n].animation_data.action=None
 apply_edit(x,seconds,values)
def apply_edit(x,seconds,values):
 r=x['r'];g=glance(seconds*8/7.2);up=Vector((0,0,1))
 # Add to the complete source action, preserving its supporting mounted motion.
 # Axis calibrated in each actual posed bone frame, not guessed Euler axes.
 for n,degrees in [('spine_01',1.5),('spine_02',2),('spine_03',2.5),('neck_01',10),('Head',13)]:
  b=r.pose.bones[n];axis=(r.matrix_world@b.matrix).to_quaternion().inverted()@up
  loc,rot,scale=b.matrix_basis.decompose();b.matrix_basis=Matrix.LocRotScale(loc,rot@Quaternion(axis,math.radians(degrees*g)),scale);bpy.context.view_layer.update()
 # Constant lowered arm with tiny breath variation, carried by torso and saddle.
 v=np.array(values).copy();v[3]+=1.5*math.sin(2*math.pi*seconds/3.6)**2
 arm(x,v)
 x['sh'].matrix_world=(r.matrix_world@r.pose.bones['lowerarm_l'].matrix)@x['shield'];bpy.context.view_layer.update()
