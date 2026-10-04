"""Whole-body backward load and trajectory-led throw; isolated R75 candidate."""
import bpy,json,sys,math,hashlib,importlib.util
import numpy as np
from pathlib import Path
from types import SimpleNamespace
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate'),str(REPO/'art/tools')]
import common as h,gear_kit as gk
spec=importlib.util.spec_from_file_location('r74_leg',REPO/'art/hoplite/actions/b6_rest_relaxed/build.py');legs=importlib.util.module_from_spec(spec);spec.loader.exec_module(legs)
src=json.loads((HERE.parent/'javelin_review_r73/manifest.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(bpy.data.filepath)==src['sha256'];scene=bpy.context.scene;rig=bpy.data.objects[src['rig']];ps=rig.pose.bones
h.c.ac.play(rig,bpy.data.actions[src['action']]);scene.frame_set(1);bpy.context.view_layer.update()
fingers={n:Quaternion(q) for n,q in src['preserved_fingers'].items()}
ctx=SimpleNamespace(rig=rig,scene=scene,finger_pose=fingers)
base=h.c.b1.capture(rig);scales={n:p.scale.copy() for n,p in ps.items()};locs={n:p.location.copy() for n,p in ps.items()}
geometry={n:h.geometry_signature(bpy.data.objects[n]) for n in src['preserved_geometry']}
ankles={s:rig.matrix_world@ps['foot_'+s].head for s in 'lr'};foot_rot={s:ps['foot_'+s].matrix.to_quaternion() for s in 'lr'}
grip0=h.palm(rig);wrist_l0=rig.matrix_world@ps['hand_l'].head;left_rot=ps['hand_l'].matrix.to_3x3().normalized()
left_rest=h.b2.arm_rest(rig,'l');left_rest['C']=h.b2._np(ps['lowerarm_l'].matrix.to_3x3().normalized().inverted()@ps['hand_l'].matrix.to_3x3().normalized())
lib=REPO/'art/shared_humanoid/assets/UAL2_Standard.glb';assert sha(lib)=='8cee20ab1bc55130092447e810e26df22dd2803eccc54f52137a7d54d7ab88a8'
before_o=set(bpy.data.objects);before_a=set(bpy.data.actions);bpy.ops.import_scene.gltf(filepath=str(lib));added=[o for o in bpy.data.objects if o not in before_o];donor_rig=next(o for o in added if o.type=='ARMATURE')
clip=next(a for a in bpy.data.actions if a not in before_a and a.name.split('.')[0]=='OverhandThrow');h.c.ac.play(donor_rig,clip)
for o in added:o.hide_render=True
raw=h.c.ac.retarget_action(donor_rig,rig,range(41),'R75_Original_OverhandThrow_Retarget');raw.use_fake_user=True
poses=h.c.b1.sample(ctx,raw,list(range(41)));ref=poses[0]
for o in added:o.hide_set(True)
def curve(f,knots):
 # Monotone cubic interpolation: smooth velocity, no stops at transit keys.
 x=np.array([k[0] for k in knots],float);y=np.array([k[1] for k in knots],float);d=np.diff(y)/np.diff(x);m=np.zeros(len(x))
 for i in range(1,len(x)-1):
  if d[i-1]*d[i]>0:
   h0=x[i]-x[i-1];h1=x[i+1]-x[i];w1=2*h1+h0;w2=h1+2*h0;m[i]=(w1+w2)/(w1/d[i-1]+w2/d[i])
 i=max(0,min(len(x)-2,int(np.searchsorted(x,f)-1)));t=(f-x[i])/(x[i+1]-x[i]);dt=x[i+1]-x[i]
 return (2*t**3-3*t*t+1)*y[i]+(t**3-2*t*t+t)*dt*m[i]+(-2*t**3+3*t*t)*y[i+1]+(t**3-t*t)*dt*m[i+1]
def k(f,vals):return curve(f,vals)
plans={'phase':[(1,0),(30,6),(40,8),(52,10),(58,12),(72,22),(97,40)],'step':[(1,0),(6,0),(30,.30),(72,.30),(97,0)],'root_y':[(1,0),(30,.16),(40,.16),(58,.02),(72,.02),(97,0)],'root_z':[(1,0),(30,-.045),(58,-.085),(72,-.08),(97,0)],'yaw':[(1,0),(30,-38),(40,-38),(58,7),(72,4),(97,0)],'x':[(1,grip0.translation.x),(8,-.47),(18,-.47),(30,-.40),(40,-.40),(58,-.42),(66,-.48),(72,-.44),(97,grip0.translation.x)],'y':[(1,grip0.translation.y),(15,.36),(30,.54),(40,.54),(58,-.22),(66,-.28),(78,-.22),(97,grip0.translation.y)],'z':[(1,grip0.translation.z),(15,1.48),(30,1.50),(40,1.50),(58,1.58),(68,1.23),(80,1.05),(97,grip0.translation.z)]}
aim=Vector((0,-1,.16)).normalized();inv=rig.matrix_world.inverted();invR=h.b2._np(inv.to_3x3().normalized());rest=h.b2.arm_rest(rig,'r')
throw=bpy.data.objects['Vanguard_Javelin_Throw'];throw.animation_data_clear();throw.hide_viewport=False
previous=None;rows=[];keys={};last={};first_arm=None;recovery_arm=None
boot=bpy.data.objects['Male_Peasant_Feet'];ids={s:[v.index for v in boot.data.vertices if (v.co.x>.015 if s=='l' else v.co.x<-.015)] for s in 'lr'}
def solve_right(target,axis,prev):
 rots=h.b2.shaft_frames(np.array([list(axis)]),np.arange(-180,180,3))[0];rot,t=h.b2._socket_np('r')
 # Vanguard power-grip frame; no finger changes.
 sm=h.b2.L(h.c.PALM);rot=h.b2._np(sm.to_3x3());t=np.array(sm.translation)
 hr=invR@rots@rot.T
 def evaluate(point):
  wr=np.asarray(inv@point)-hr@t
  c=h.b2.arm_candidates(rest,np.asarray(ps['upperarm_r'].head),wr,hr,np.array((-.7,.3,.4)),h.b2.torso_frame(ctx),np.arange(-130,131,3),twist_max=80,mats=True)
  v=(c['short']<.0002)&(c['bend']>=8)&(c['bend']<=135)&(c['wrist_deg']<=25)&(c['pen']<.01)
  return c,v
 cand,valid=evaluate(target);requested=target.copy()
 if not valid.any():
  # Project a hand TARGET to the nearest feasible whole-arm solution. Never
  # relax wrist/hinge bounds or deform fingers to satisfy an unreachable path.
  directions=[Vector(v).normalized() for v in [(-1,0,0),(0,1,0),(0,0,1),(0,0,-1),(-1,1,0),(-1,0,1),(0,1,1),(0,1,-1),(0,-1,0)]]
  for distance in (.025,.05,.075,.10,.125):
   solutions=[]
   for direction in directions:
    point=requested+direction*distance;c,v=evaluate(point)
    if v.any():solutions.append((float(c['wrist_deg'][v].min()),point,c,v))
   if solutions:
    _,target,cand,valid=min(solutions,key=lambda item:item[0]);break
 score=cand['wrist_deg']*3+np.abs(cand['swivel'])*.12+np.abs(cand['twist'])*.05+cand['pen']*2000
 if prev:
  for key in ('r_up','r_lo'):
   ang=np.degrees(np.arccos(np.clip((np.sum(cand[key]*prev[key],axis=(-1,-2))-1)/2,-1,1)));score+=ang*2
 if not valid.any():
  detail={'frame':f,'target':list(target),'shoulder':list(rig.matrix_world@ps['upperarm_r'].head),'short_min':float(cand['short'].min()),'wrist_min':float(cand['wrist_deg'].min()),'valid_ignoring_wrist':int(((cand['short']<.0002)&(cand['bend']<=135)&(cand['pen']<.01)).sum())}
  (HERE/'failed_target.json').write_text(json.dumps(detail,indent=2));raise ValueError(detail)
 i,j=np.unravel_index(np.where(valid,score,np.inf).argmin(),score.shape)
 val={'r_up':cand['r_up'][i,j],'r_lo':cand['r_lo'][i,j],'hand_rot':hr[i]};h.b2.apply_arm(ctx,'r',val)
 return val,{'wrist_deg':float(cand['wrist_deg'][i,j]),'bend_deg':float(cand['bend'][i,j]),'twist_deg':float(cand['twist'][i,j]),'reach_shortfall_m':float(cand['short'][i,j]),'target_correction_m':(target-requested).length,'feasible_target':list(target)}
for f in range(1,98):
 phase=k(f,plans['phase']);d=h.c.b1.interp(poses,phase);blend=math.sin(math.pi*(f-1)/96)**.5
 p=h.c.b1.layer(d,ref,{n:q for n,(q,l) in base.items()},{'core':.15*blend,'spine':.10*blend,'neck':.15*blend,'legs':0,'arm_l':0,'arm_r':0},{n:l for n,(q,l) in base.items()});h.c.b1.apply_pose(ctx,p)
 for pb in ps:pb.scale=scales[pb.name]
 ps['root'].location=base['root'][1]+inv.to_3x3()@Vector((0,k(f,plans['root_y']),k(f,plans['root_z'])));bpy.context.view_layer.update()
 yaw=math.radians(k(f,plans['yaw']));h.c.b1.rotate_local(rig,'pelvis',Vector((0,0,1)),yaw*.45)
 for n,w in [('spine_01',.15),('spine_02',.20),('spine_03',.20)]:h.c.b1.rotate_local(rig,n,Vector((0,0,1)),yaw*w)
 # The front foot stays planted; rear foot lifts, withdraws and later returns.
 leg_errors={}
 for s in 'lr':
  target=ankles[s].copy()
  if s=='r':
   target.y+=k(f,plans['step']);target.z+=.065*math.sin(math.pi*(f-6)/24)**2 if 6<f<30 else (.055*math.sin(math.pi*(f-72)/25)**2 if 72<f<97 else 0)
  leg_errors[s]=legs.solve_leg_hinge(ctx,s,target,foot_rot[s],Vector((0,-1,.15)))
  for n in h.c.b1.LEGS[s]:ps[n].location=locs[n];ps[n].scale=scales[n]
  bpy.context.view_layer.update()
 assert max(leg_errors.values())<.002,(f,leg_errors)
 # Keep the shield-arm wrist below shoulder level; world hand frame avoids
 # the donor's raised free-arm gesture swinging the shield through the weapon.
 guard_forward=k(f,[(1,0),(20,0),(58,.035),(80,.035),(97,0)])
 wl=wrist_l0+Vector((.015*blend,k(f,plans['root_y'])*.35-guard_forward,-.04*blend));hr=h.b2._np(left_rot)
 lc=h.b2.arm_candidates(left_rest,np.asarray(ps['upperarm_l'].head),np.asarray(inv@wl)[None,:],hr[None,:,:],np.array((.65,.2,-.7)),h.b2.torso_frame(ctx),np.arange(-130,131,3),twist_max=80,mats=True)
 lv=(lc['short']<.001)&(lc['wrist_deg']<22)&(lc['bend']<140)&(lc['pen']<.01);assert lv.any(),('left guard',f,float(lc['wrist_deg'].min()))
 li,lj=np.unravel_index(np.where(lv,lc['wrist_deg']*4+np.abs(lc['swivel'])*.1,np.inf).argmin(),lv.shape)
 h.b2.apply_arm(ctx,'l',{'r_up':lc['r_up'][li,lj],'r_lo':lc['r_lo'][li,lj],'hand_rot':hr})
 target=Vector(tuple(k(f,plans[n]) for n in ('x','y','z')))
 if 9<f<15:target.z+=.025*math.sin(math.pi*(f-9)/6)**2
 a=min(1,max(0,(f-5)/13));a=a*a*(3-2*a)
 if f>72:
  recovery=(f-72)/25;a*=1-recovery*recovery*(3-2*recovery)
 axis=grip0.to_3x3().col[2].normalized().slerp(aim,a)
 if f<=72:
  previous,metrics=solve_right(target,axis,previous)
  arm={n:ps[n].rotation_quaternion.copy() for n in h.c.b1.ARMS['r']}
  if f==1:first_arm=arm
  if f==72:recovery_arm=arm
 else:
  a=(f-72)/25;a=a*a*(3-2*a)
  for n in h.c.b1.ARMS['r']:ps[n].rotation_quaternion=recovery_arm[n].slerp(first_arm[n],a)
  bpy.context.view_layer.update()
  # No held javelin after release. Return the complete arm as a shortest-path
  # chain between two checked poses, rather than solving an irrelevant shaft
  # orientation that can switch the elbow to another branch.
  target=h.palm(rig).translation.copy();metrics={'recovery':'whole-arm shortest-path blend to exact initial grip','feasible_target':list(target),'target_correction_m':0}
 for n in h.c.b1.ARMS['r']+h.c.b1.ARMS['l']:ps[n].location=locs[n];ps[n].scale=scales[n]
 for n,q in fingers.items():ps[n].rotation_quaternion=q
 bpy.context.view_layer.update()
 palm=h.palm(rig);throw.matrix_world=palm;throw.hide_render=f>=58
 for field in ('location','rotation_quaternion','scale','hide_render'):throw.keyframe_insert(field,frame=f)
 for n,pb in ps.items():
  q=pb.rotation_quaternion.copy()
  if n in last:q.make_compatible(last[n])
  last[n]=q.copy()
  for field,values in [('rotation_quaternion',q),('location',pb.location),('scale',pb.scale)]:
   for i,v in enumerate(values):keys.setdefault((f'pose.bones["{n}"].{field}',i),[]).extend((f,v))
 rows.append({'frame':f,'donor_phase':phase,'root_back_m':k(f,plans['root_y']),'right_step_back_m':k(f,plans['step']),'target_grip':list(target),'grip_error_m':(palm.translation-Vector(metrics['feasible_target'])).length,'aim_error_deg':math.degrees(palm.to_3x3().col[2].normalized().angle(aim)),'right_arm':metrics,'leg_reach_errors':leg_errors,'shield_top_z':float(gk.world_mesh(bpy.data.objects['Vanguard_Kite_Shield'])[0][:,2].max())})
 if f%16==1:print('## R75 full-body phase solved',f,flush=True)
action=h.c.ac.write_keys('Vanguard_R75_Backstep_Javelin_Throw',rig,keys);h.c.ac.play(rig,action)
scene.frame_start=1;scene.frame_end=97;scene.render.fps=40;scene.frame_set(1);bpy.context.view_layer.update()
assert all(h.geometry_signature(bpy.data.objects[n])==v for n,v in geometry.items())
out=HERE/'vanguard_backstep_javelin_r75.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
record={'scene':str(out),'sha256':sha(out),'source_scene':src['scene'],'source_sha256':src['sha256'],'appearance_source_scene':src['source_scene'],'appearance_source_sha256':src['source_sha256'],'action':action.name,'rig':rig.name,'frames':[1,97],'fps':40,'duration_seconds':2.4,'release_frame':58,'trajectory':list(aim),'motion_source':{'asset':str(lib),'sha256':sha(lib),'clip':'OverhandThrow','license':'CC0','diagnostic':'art/reference_workflow/cases/vanguard-javelin-r74-donor/receipt.json'},'plans':plans,'geometry':geometry,'fingers':{n:list(q) for n,q in fingers.items()},'rows':rows,'status':'Full action built; equipment and visual checks pending; no export/install','author_review':'pending'}
(HERE/'manifest.json').write_text(json.dumps(record,indent=2));assert sha(src['scene'])==src['sha256'];print('## R75 saved complete backward-load throw and recovery',flush=True)






