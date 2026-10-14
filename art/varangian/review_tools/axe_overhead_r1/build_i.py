"""Complete controlled axe chop from approved stance and inspected sword checkpoint."""
import bpy,json,sys,math,hashlib
import numpy as np
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_overhead_r1';sys.path[:0]=[str(H),str(R/'art/varangian/review/danish_straight_legs_r5'),str(R/'art/varangian/review_tools/axe_combat_idle_r1'),str(R/'art/tools')]
import migrate_e as migrate,arm_fk_i as arm_fk,arm_controls as arm,stance,controls,geometry,anim_cookbook as ac
from grip_proxy import displayed_hand
from rigid_grip_b import RigidGrasp
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();read=lambda p:json.loads(p.read_text());md=lambda a,b:max(abs(x-y) for ar,br in zip(a,b) for x,y in zip(ar,br));x=read(O/'inventory.json');sources=read(H/'SOURCES.json')
for n,d in sources['files'].items():assert sha(R/n)==d,n
assert read(O/'guard_regression_e.json')['state']=='COMPLETE_PREAUTHOR_NATIVE_ATTACK_GUARD_REGRESSION';S=R/x['source'];C=O/'candidate_i.blend';assert not C.exists();bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];rig.animation_data.action=None;profile=migrate.install(rig,x['profile']);assert profile==read(H/'ATTACK_PROFILE_E.json');start_basis={p.name:p.matrix_basis.copy() for p in rig.pose.bones};setups=x['leg_profiles'];weapon=bpy.data.objects[x['axe']['weapon_name']];mount=Matrix(x['props'][weapon.name]['mount']);model=arm_fk.Arm(rig,profile,mount);initial=model.start();model0=model.fk(initial);initial_axis=model0['weapon'][:3,2];initial_wrist=model0['HandDriver'][:3,3];initial_upper=(model0['LowerDriver'][:3,3]-model0['UpperDriver'][:3,3]);initial_upper/=np.linalg.norm(initial_upper);foot0={s:rig.matrix_world@rig.pose.bones['foot_'+s].matrix for s in 'lr'}
def reparent(ob,bone,mount):
 desired=(rig.matrix_world@rig.pose.bones[bone].matrix)@mount;ob.animation_data_clear();ob.parent=rig;ob.parent_type='BONE';ob.parent_bone=bone;ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=Matrix.Identity(4);bpy.context.view_layer.update();native=ob.matrix_world.copy();ob.matrix_basis=native.inverted()@desired;bpy.context.view_layer.update();assert md(ob.matrix_world,desired)<3e-6
for n,d in x['props'].items():
 if n!=weapon.name:reparent(bpy.data.objects[n],d['bone'],Matrix(d['mount']))
donor=x['donor']['samples'];d0=donor[0];dm=read(R/'art/varangian/review_tools/sword_backswing_r4/manifest.json');dw=Matrix(dm['mounts']['Varangian_Core_sword_shield_Weapon'])
def smooth(u):u=max(0.,min(1.,u));return u*u*u*(10+u*(-15+6*u))
def phase(t):
 if t<=26:return 25+18*t/26
 if t<=36:return 43+(t-26)*12/10
 if t<=43:return 55+(t-36)*5/7
 return 60+(t-43)*13/21
def sample(f):
 i=max(0.,min(96.,(f-25)*2));a=int(i);b=min(a+1,96);u=i-a;out={}
 for n in d0['basis']:
  la,qa,sa=Matrix(donor[a]['basis'][n]).decompose();lb,qb,sb=Matrix(donor[b]['basis'][n]).decompose();qb.make_compatible(qa);out[n]=Matrix.LocRotScale(la.lerp(lb,u),qa.slerp(qb,u),sa.lerp(sb,u))
 pose={}
 for n in donor[a]['pose']:
  la,qa,sa=Matrix(donor[a]['pose'][n]).decompose();lb,qb,sb=Matrix(donor[b]['pose'][n]).decompose();qb.make_compatible(qa);pose[n]=Matrix.LocRotScale(la.lerp(lb,u),qa.slerp(qb,u),sa.lerp(sb,u))
 return out,pose
source_pelvis=rig.pose.bones['pelvis'].matrix.copy();donor_chest0=Matrix(d0['pose']['spine_03']).to_quaternion();register_chest=rig.pose.bones['spine_03'].matrix.to_quaternion()@donor_chest0.inverted()
body_names=['pelvis'];keys={};previous={};rows=[];fail=[];legstart=None;armstart=initial.copy();reference_grasp=None
def add(path,value,t):
 for i,v in enumerate(value):keys.setdefault((path,i),[]).extend([float(t),float(v)])
with displayed_hand(bpy.data.objects['Male_Peasant_Arms']) as (hand,handproof):
 grasp=RigidGrasp(rig,hand,weapon)
 for j in range(129):
  t=j/2;ds,dp=sample(phase(t));enter=smooth(t/8);leave=1-smooth((t-52)/12);weight=enter*leave
  for n,m in start_basis.items():rig.pose.bones[n].matrix_basis=m
  for n in body_names:
   pb=rig.pose.bones[n];_,q0,_=Matrix(d0['basis'][n]).decompose();_,qd,_=ds[n].decompose();dq=q0.inverted()@qd;chest_delta=register_chest@(dp['spine_03'].to_quaternion()@donor_chest0.inverted())@register_chest.inverted();chest_delta.normalize();body_rotation=Quaternion().slerp(chest_delta,weight*.45);desired_body=body_rotation.to_matrix().to_4x4()@source_pelvis;desired_body.translation=source_pelvis.translation;pb.matrix=desired_body;pb.location=start_basis[n].translation;pb.scale=start_basis[n].to_scale()
  power=smooth((t-26)/10)*(1-smooth((t-43)/21));load=smooth(t/26)*(1-smooth((t-26)/10));pel=rig.pose.bones['pelvis'];pel.location=start_basis['pelvis'].translation+Vector((0,-.04*power,.014*load-.012*power));bpy.context.view_layer.update()
  targets={s:m.copy() for s,m in foot0.items()};advance=.10*power;targets['r'].translation+=Vector((0,-advance,0));step_up=.025*math.sin(math.pi*max(0.,min(1.,(t-26)/10))) if 26<t<36 else (.025*math.sin(math.pi*max(0.,min(1.,(t-43)/21))) if 43<t<64 else 0);targets['r'].translation.z+=step_up
  leg,legstart=stance.legs(rig,setups,targets,legstart);model.update_parent();dc=dp['clavicle_r'].to_3x3();cc=rig.pose.bones['clavicle_r'].matrix.to_3x3();register=np.array(cc@dc.inverted());shoulder=(model.fk(armstart)['UpperDriver'][:3,3]);wdelta=np.array(dp['hand_r'].translation-dp['upperarm_r'].translation);desired=shoulder+register@wdelta;shaft=np.array((dp['hand_r']@dw).to_3x3()@Vector((0,0,1)));desired_axis=register@shaft;desired_axis/=np.linalg.norm(desired_axis);du=register@np.array((dp['lowerarm_r'].translation-dp['upperarm_r'].translation).normalized());wrist=initial_wrist*(1-weight)+desired*weight;axis=initial_axis*(1-weight)+desired_axis*weight;axis/=np.linalg.norm(axis);upper=initial_upper*(1-weight)+du*weight;upper/=np.linalg.norm(upper)
  # Direct rising windup from approved guard to inspected peak, bypassing the
  # old sword's low guard that put this newer fitted sleeve into the chest.
  if t<=26:
   _,peak_pose=sample(43);peak_register=np.array(cc@peak_pose['clavicle_r'].to_3x3().inverted());peak_delta=np.array(peak_pose['hand_r'].translation-peak_pose['upperarm_r'].translation);peak_wrist=shoulder+peak_register@peak_delta;u=smooth(t/26);wrist=initial_wrist*(1-u)+peak_wrist*u
   # A modest outboard arc keeps forearm/cuff clear without stretching joints.
   out=np.array((rig.pose.bones['clavicle_r'].head-rig.pose.bones['clavicle_l'].head).normalized());wrist+=out*(.04*math.sin(math.pi*t/26))
   peak_axis=peak_register@np.array((peak_pose['hand_r']@dw).to_3x3()@Vector((0,0,1)));peak_axis/=np.linalg.norm(peak_axis);q=Vector(initial_axis).rotation_difference(Vector(peak_axis));axis=np.array(Quaternion().slerp(q,u)@Vector(initial_axis));axis/=np.linalg.norm(axis)
  # Stable whole-chain fit; no donor deform-arm rotations or wrist posing.
  right=np.array((rig.pose.bones['clavicle_r'].head-rig.pose.bones['clavicle_l'].head).normalized());minimum_wrist_out=.11*smooth(t/12)*(1-smooth((t-48)/16));wrist+=right*max(0.,minimum_wrist_out-(wrist-shoulder)@right)
  def residual(q):
   m=model.fk(q);u=m['LowerDriver'][:3,3]-m['UpperDriver'][:3,3];u/=np.linalg.norm(u);outward=(m['LowerDriver'][:3,3]-m['UpperDriver'][:3,3])@right
   return np.r_[300*(m['HandDriver'][:3,3]-wrist),30*(m['weapon'][:3,2]-axis),3*(u-upper),5000*max(0.,(.0835+.045*smooth(t/10)*(1-smooth((t-48)/16)))-outward),8*(q-armstart)]
  fitted,cost=model.fit(residual,armstart,180)
  if t in [0,64]:fitted=initial.copy()
  values=model.values(fitted);arm.set_request(rig,profile,values);armstart=fitted
  g=geometry.elbow_report(rig)
  try:obs=migrate.validate(rig,profile,g)
  except ValueError as e:fail.append({'frame':t,'kind':'arm_or_equipped_elbow','message':str(e)});obs=arm.observe(rig,profile)
  try:gr=grasp.check()
  except AssertionError as e:fail.append({'frame':t,'kind':'original_grasp','message':str(e)});gr={'passes_enclosure_gate':False,'error':str(e)}
  fitted_fk=model.fk(fitted);native=rig.pose.bones[profile['names']['HandDriver']].matrix;error=md(Matrix(fitted_fk['HandDriver'].tolist()),native);assert error<4e-6,error
  if t==64:
   for n,m in start_basis.items():
    if n not in profile['names'].values():rig.pose.bones[n].matrix_basis=m
   bpy.context.view_layer.update()
  for n,pb in rig.pose.bones.items():
   if n==profile['names']['Shoulder']:continue
   path='rotation_quaternion' if pb.rotation_mode=='QUATERNION' else 'rotation_euler';v=getattr(pb,path).copy()
   if path=='rotation_quaternion':v.make_compatible(previous.get(n,v));previous[n]=v.copy()
   for channel,val in [(path,v),('location',pb.location),('scale',pb.scale)]:add(f'pose.bones["{n}"].{channel}',val,t)
  for k in ['swing_x','swing_z','twist']:add(f'pose.bones["{profile["names"]["Shoulder"]}"]["{k}"]',[values[k]],t)
  rows.append({'frame':t,'reference_frame':phase(t),'controls':values,'arm':obs,'geometry':g,'grasp':gr,'legs':leg,'fit_cost':cost,'native_fk_error':error,'actual_axis':list((weapon.matrix_world.to_3x3()@Vector((0,0,1))).normalized()),'actual_head':list(weapon.matrix_world@Vector((0,.20,.55))),'actual_wrist':list((rig.matrix_world@rig.pose.bones['hand_r'].matrix).translation)})
  if j%16==0:print('AXE_PREKEY',t,len(fail),round(values['flex_deg'],1),flush=True)
ac.play(rig,ac.write_keys('Varangian one-handed axe overhead R1 I',rig,keys));sc.frame_start=0;sc.frame_end=64;sc.render.fps=30;sc.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(C),compress=True)
(O/'prekey_i.json').write_text(json.dumps({'state':'PREKEY_FAILED' if fail else 'COMPLETE_PREKEY_SAVED_CHECK_PENDING','failures':fail,'rows':rows,'hand_proxy':handproof},indent=2)+'\n');(O/'build_receipt_i.json').write_text(json.dumps({'state':'PROPOSED_SAVED_CHECK_PENDING','candidate':C.name,'candidate_sha256':sha(C),'source':x['source'],'source_sha256':sha(S),'profile':profile,'leg_profiles':setups,'frames':[0,64],'fps':30,'native_unique_frames':64,'action':rig.animation_data.action.name,'weapon':weapon.name,'weapon_mount':x['props'][weapon.name]['mount'],'props':x['props'],'original_basis':x['basis'],'allowed_body_bones':body_names,'allowed_translation':['pelvis'],'step':'right foot100mm forward26..36 with25mm lift; planted left and same flat entry/landing orientation; return43..64','left_arm':'Source local channels untouched; shield and hardware follow original lowerarm mount','fingers_wrists':'Original source local pose; rigid native axe mount retained','cloak':'Inherited fitted kinematic torso attachments, no fresh cloth simulation','prekey_failures':fail,'reference':'Approved sword R4 start; original human action inspection separately documented; no direct raw donor wrist/arm transfer.'},indent=2)+'\n');print('AXE_A_SAVED',sha(C),'prekey failures',len(fail),flush=True)
