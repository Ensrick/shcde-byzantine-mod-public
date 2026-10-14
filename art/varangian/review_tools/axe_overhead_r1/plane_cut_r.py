"""Fit native whole chain to accelerating head arc and fixed cutting plane."""
import bpy,json,sys,math,hashlib
import numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_overhead_r1';sys.path[:0]=[str(H),str(R/'art/tools'),str(R/'art/varangian/review_tools/axe_combat_idle_r1')];import arm_fk_i as fk,arm_controls as arm,migrate_e,geometry,anim_cookbook as ac
b=json.loads((O/'build_receipt_p.json').read_text());old=json.loads((O/'manifest_l.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(O/b['candidate']),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];weapon=bpy.data.objects[b['weapon']];turn=bpy.data.objects['Shared_Humanoid_Height'];keys={(fc.data_path,fc.array_index):[v for p in fc.keyframe_points for v in [float(p.co.x),float(p.co.y)]] for fc in rig.animation_data.action.fcurves};snap=[];shoulders=[]
for j in range(129):
 f=j/2;sc.frame_set(int(f),subframe=f%1);turn.rotation_euler.z=0;bpy.context.view_layer.update();snap.append({p.name:p.matrix_basis.copy() for p in rig.pose.bones});shoulders.append(np.array((rig.matrix_world@rig.pose.bones['upperarm_r'].matrix).translation))
sc.frame_set(0);bpy.context.view_layer.update();model=fk.Arm(rig,b['profile'],Matrix(b['weapon_mount']));start=model.start();rig.animation_data.action=None;head0=np.array(weapon.matrix_world@Vector((0,.20,.55)));normal0=np.array((weapon.matrix_world.to_3x3()@Vector((1,0,0))).normalized());normal=np.array([-1.,0,0]);prime=np.array(old['rows'][52]['head']);impact=np.array(old['rows'][72]['head']);prime[0]=impact[0]=float((rig.matrix_world@rig.pose.bones['hand_r'].matrix).translation.x);a0=math.atan2(prime[2]-shoulders[52][2],prime[1]-shoulders[52][1]);a1=math.atan2(impact[2]-shoulders[72][2],impact[1]-shoulders[72][1]);
while a1<a0:a1+=2*math.pi
r0=np.linalg.norm((prime-shoulders[52])[1:]);r1=np.linalg.norm((impact-shoulders[72])[1:]);follow_angle=a1+(a1-a0)*1.85/10*7/3
def smooth(u):u=max(0,min(1,u));return u*u*u*(10+u*(-15+6*u))
prev=start.copy();rows=[];fail=[];requests=[];rw=np.array(rig.matrix_world)
for j in range(129):
 t=j/2;sc.frame_set(int(t),subframe=t%1)
 for n,m in snap[j].items():rig.pose.bones[n].matrix_basis=m
 bpy.context.view_layer.update();model.update_parent()
 if t<=26:
  u=smooth(t/26);target=head0*(1-u)+prime*u;target[2]+=.16*math.sin(math.pi*t/26);desired_normal=normal0*(1-u)+normal*u
 elif t<=36:
  u=(t-26)/10;angle=a0+(a1-a0)*(.15*u+.85*u*u);radius=r0+(r1-r0)*u;target=shoulders[j]+np.array([0,radius*math.cos(angle),radius*math.sin(angle)]);target[0]=prime[0];desired_normal=normal
 elif t<=43:
  u=(t-36)/7;angle=a1+(follow_angle-a1)*(1-(1-u)**3);target=shoulders[j]+np.array([0,r1*math.cos(angle),r1*math.sin(angle)]);target[0]=prime[0];desired_normal=normal
 else:
  u=smooth((t-43)/21);follow=shoulders[86]+np.array([0,r1*math.cos(follow_angle),r1*math.sin(follow_angle)]);follow[0]=prime[0];target=follow*(1-u)+head0*u;desired_normal=normal*(1-u)+normal0*u
 desired_normal/=np.linalg.norm(desired_normal);right=np.array((rig.pose.bones['clavicle_r'].head-rig.pose.bones['clavicle_l'].head).normalized())
 def residual(q):
  m=model.fk(q);w=rw@m['weapon'];actual=(w@np.array([0,.20,.55,1]))[:3];e=m['LowerDriver'][:3,3];s=m['UpperDriver'][:3,3];out=(e-s)@right;recovery=15*smooth((t-43)/21)
  return np.r_[250*(actual-target),55*(w[:3,0]-desired_normal),1000*max(0,.055-out),.8*(q-prev),recovery*(q-start)]
 q,cost=model.fit(residual,prev,180)
 if t in [0,64]:q=start.copy()
 arm.set_request(rig,b['profile'],model.values(q));prev=q;g=geometry.elbow_report(rig)
 try:migrate_e.validate(rig,b['profile'],g)
 except ValueError as e:fail.append({'frame':t,'error':str(e)})
 values=model.values(q);requests.append(values);rows.append({'frame':t,'controls':values,'geometry':g,'actual_wrist':list((rig.matrix_world@rig.pose.bones['hand_r'].matrix).translation),'actual_head':list(weapon.matrix_world@Vector((0,.20,.55))),'actual_axis':list((weapon.matrix_world.to_3x3()@Vector((0,0,1))).normalized()),'head_target':list(target),'normal_target':list(desired_normal),'cost':cost})
 if j%16==0:print('PLANAR_NATIVE_CHOP',t,len(fail),round(cost,2),flush=True)
n=b['profile']['names']
for k in ['swing_x','swing_z','twist']:keys[(f'pose.bones["{n["Shoulder"]}"]["{k}"]',0)]=[v for j,r in enumerate(requests) for v in [j/2,r[k]]]
keys[(f'pose.bones["{n["Elbow"]}"].rotation_euler',0)]=[v for j,r in enumerate(requests) for v in [j/2,math.radians(r['flex_deg']-b['profile']['neutral_flex_deg'])]];keys[(f'pose.bones["{n["ForearmRoll"]}"].rotation_euler',1)]=[v for j,r in enumerate(requests) for v in [j/2,math.radians(r['forearm_roll_deg'])]];ac.play(rig,ac.write_keys('Varangian one-hand overhead R accelerating planar chop',rig,keys));sc.frame_set(0);bpy.context.view_layer.update();C=O/'candidate_r.blend';assert not C.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(C),compress=True);sha=hashlib.file_digest(C.open('rb'),'sha256').hexdigest();(O/'prekey_r.json').write_text(json.dumps({'rows':rows,'failures':fail,'scope':'Actual head arc and fixed cutting-plane fit, no local wrist/finger or prop-mount changes.'},indent=2)+'\n');b.update(candidate=C.name,candidate_sha256=sha,prekey_source='prekey_r.json');(O/'build_receipt_r.json').write_text(json.dumps(b,indent=2)+'\n');print('PLANAR_R_SAVED',sha,fail,flush=True)
