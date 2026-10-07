"""Fit the human carry-walk gait into native guarded legs under the approved one-handed rest upper body.

Pelvis: approved rest tilt with its relaxed-stance yaw removed (he walks facing his travel direction), plus the
donor's pelvis oscillation and translation. Feet: donor ankle trajectory and timing, stance boots calibrated to
the approved flat boots with a symmetric 6 degree toe-out. Pelvis raised within native leg reach (Danish walk R3
lesson: stand upright). Chest: approved rest orientation plus small counter-rotation; head keeps its gaze.
Arms: approved rest arms, closed fingers and grips, with a small secondary swing (shoulder, elbow, wrist lag).
"""
import json,math,copy,sys
from pathlib import Path
import numpy as np
H=Path(__file__).absolute().parent;REV=Path(sys.argv[1]) if len(sys.argv)>1 else H.parent
cal=json.loads((H/'calibration.json').read_text());S=cal['scenes']['sword'];donor=json.loads((H/'donor_samples.json').read_text());src=donor['rows']
helper=REV/'danish_arm_anatomy_r2/fit_pose.py';code=helper.read_text().split("r= Limb('arm_r')")[0];code=code.replace("HERE=Path(__file__).resolve().parent;data=json.loads((HERE/'calibration.json').read_text())",'')
data=dict(native=cal['native'],original_rest=S['original_rest']);exec(compile(code,str(helper),'exec'),globals())
models={k:Limb(k) for k in cal['native']};rest={n:np.array(m) for n,m in S['original_rest'].items()};parents=S['parents'];rig_world=np.array(S['rig_world'])
BODY=['root','pelvis','spine_01','spine_02','spine_03','neck_01','Head','clavicle_l','clavicle_r','upperarm_l','upperarm_r','lowerarm_l','lowerarm_r','hand_l','hand_r']
LEGS={n+'_'+s for n in ('thigh','calf','foot') for s in 'lr'}
def qr(q):
 w,x,y,z=np.array(q)/np.linalg.norm(q);return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def rq(m):
 k=np.array([[m[0,0]-m[1,1]-m[2,2],m[1,0]+m[0,1],m[2,0]+m[0,2],m[2,1]-m[1,2]],[m[1,0]+m[0,1],m[1,1]-m[0,0]-m[2,2],m[2,1]+m[1,2],m[0,2]-m[2,0]],[m[2,0]+m[0,2],m[2,1]+m[1,2],m[2,2]-m[0,0]-m[1,1],m[1,0]-m[0,1]],[m[2,1]-m[1,2],m[0,2]-m[2,0],m[1,0]-m[0,1],m[0,0]+m[1,1]+m[2,2]]])/3
 v=np.linalg.eigh(k)[1][:,-1];q=v[[3,0,1,2]];return q if q[0]>=0 else -q
def axis_angle(axis,deg):
 a=np.array(axis,float);a/=np.linalg.norm(a);t=math.radians(deg);K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]);return np.eye(3)+math.sin(t)*K+(1-math.cos(t))*K@K
def fractional(m,w):
 v=logrot(m);a=np.linalg.norm(v)
 return np.eye(3) if a<1e-10 else axis_angle(v,math.degrees(a*w))
def basis(p):
 b=rigid(qr(p['q']));b[:3,3]=p['loc'];return b
def fk(pose,names=None):
 out={}
 def get(n):
  if n in out:return out[n]
  p=parents[n];local=np.linalg.inv(rest[p])@rest[n] if p else rest[n];out[n]=(get(p) if p else np.eye(4))@local@basis(pose[n]);return out[n]
 for n in (names or BODY):get(n)
 return out
def set_world_rotation(pose,name,world_rotation):
 """Write a bone's local quaternion so its armature-space rotation becomes world_rotation (head stays put)."""
 bm=fk(pose,[name]);p=parents[name];pre=(bm[p] if p else np.eye(4))@(np.linalg.inv(rest[p])@rest[name] if p else rest[name])
 pose[name]['q']=rq(pre[:3,:3].T@world_rotation).tolist()
def values(model,v):
 args={'Proximal':v['proximal'],'Hinge':[v['flex']-model.setup['rest_flex_deg'],0,0],'Twist':[0,v.get('twist',0),0],'End':v['end']};return np.array([math.radians(args[k][axis]) for k in model.keys for axis,i in model.indices[k]])
def yaw_of(forward):return math.degrees(math.atan2(forward[0],-forward[1]))
REST=S['pose'];restbm=fk({n:dict(q=REST[n]['q'],loc=REST[n]['loc']) for n in REST},list(REST))
T=60.;N=len(src);times=np.array([r['frame'] for r in src])
# Donor mean pelvis orientation and position (cycle averages), used to centre its oscillation.
# Symmetric gait: each side averages its own donor path with the mirrored other side half a cycle away.
SX=np.diag([-1.,1,1,1])
def avg(a,b):
 m=rigid(a[:3,:3]@fractional(a[:3,:3].T@b[:3,:3],.5));m[:3,3]=(a[:3,3]+b[:3,3])/2;return m
def mirror(m):return SX@m@SX
n=len(src)-1;raw={k:[np.array(r['pose'][k]['matrix']) for r in src[:-1]] for k in ['pelvis','foot_l','foot_r','calf_l','calf_r']};sym={k:[] for k in raw}
for i in range(n):
 j=(i-n//2)%n;sym['pelvis'].append(avg(raw['pelvis'][i],mirror(raw['pelvis'][j])))
 for a,b in [('l','r'),('r','l')]:
  for stem in ['foot','calf']:sym[stem+'_'+a].append(avg(raw[stem+'_'+a][i],mirror(raw[stem+'_'+b][j])))
for k in sym:sym[k].append(sym[k][0])
asym={k:float(max(np.abs(raw[k][i][:3,3]-sym[k][i][:3,3]).max() for i in range(n))) for k in raw}
P=np.array(sym['pelvis'][:-1]);Pmean=P[0][:3,:3].copy()
for _ in range(8):
 m=np.mean([logrot(Pmean.T@x[:3,:3]) for x in P],0)
 if np.linalg.norm(m)>1e-12:Pmean=Pmean@axis_angle(m,math.degrees(np.linalg.norm(m)))
ploc_mean=P[:,:3,3].mean(0);print('SYMMETRY_POSITION_CHANGE_M',asym,flush=True)
# Approved pelvis tilt without the relaxed stance's turn.
R_rest_pelvis=restbm['pelvis'][:3,:3];lat=R_rest_pelvis[:,0];rest_yaw=math.degrees(math.atan2(lat[1],lat[0]));R_pelvis0=axis_angle([0,0,1],-rest_yaw)@R_rest_pelvis
R_chest_rest=restbm['spine_03'][:3,:3];R_head_rest=restbm['Head'][:3,:3]
# Stance boots: approved flat boots, common yaw removed, symmetric toe-out.
flat={}
for s,toe in [('r',-6.),('l',6.)]:
 R=restbm['foot_'+s][:3,:3]
 flat[s]=axis_angle([0,0,1],toe-yaw_of(R[:,1]))@R
neutral={};ref_frames={'l':0.,'r':30.}
for s,f in ref_frames.items():
 ref=sym['foot_'+s][int(round(f*2))][:3,:3];neutral[s]=ref.T@flat[s]
sole={s:np.c_[np.array(S['sole_local'][s]['all']),np.ones(len(S['sole_local'][s]['all']))] for s in 'lr'}
lead=np.array([REST['pelvis']['matrix']])[0][:3,3]-ploc_mean
def phase(t,peak):return 2*math.pi*(t-peak)/T
def periodic_smooth(y,sigma):
 n=len(y);k=np.arange(-int(4*sigma)-1,int(4*sigma)+2);w=np.exp(-.5*(k/sigma)**2);w/=w.sum();return np.array([sum(w[j]*y[(i+k[j])%n] for j in range(len(k))) for i in range(n)])
# Pass 1: per-sample targets (pelvis, feet, knees), floor alignment and available leg reach.
samples=[]
for i,r in enumerate(src):
 t=r['frame'];pm=sym['pelvis'][i];delta=pm[:3,:3]@Pmean.T
 Rp=delta@R_pelvis0;pp=pm[:3,3]+lead
 feet={s:sym['foot_'+s][i].copy() for s in 'lr'};knees={s:sym['calf_'+s][i][:3,3]+lead for s in 'lr'}
 for s in 'lr':feet[s][:3,3]+=lead;feet[s]=feet[s]@rigid(neutral[s])
 samples.append(dict(t=t,Rp=Rp,pp=pp,feet=feet,knees=knees,delta=delta))
def sole_floor(x,s):return float(((rig_world@x['feet'][s])@sole[s].T)[2].min())
# Floor: one constant body shift (keeps the donor's smooth vertical path) seats the left boot during its flat stance
# (frames 2-10); a constant right-boot offset seats the right boot during its flat stance (frames 32-40); a smoothed
# per-boot lift then only prevents the sole sinking during heel and toe roll.
L_WIN=list(range(4,21));R_WIN=[i+60 for i in L_WIN]
body_shift=-.0035-float(np.mean([sole_floor(samples[i],'l') for i in L_WIN]))
for x in samples:
 x['pp']=x['pp']+[0,0,body_shift];x['knees']={k:v+[0,0,body_shift] for k,v in x['knees'].items()}
 for k in 'lr':x['feet'][k][:3,3]+=[0,0,body_shift]
boot_offset={'l':0.,'r':-.0035-float(np.mean([sole_floor(samples[i],'r') for i in R_WIN]))}
for x in samples:
 x['feet']['r'][:3,3]+=[0,0,boot_offset['r']];x['knees']['r']=x['knees']['r']+[0,0,boot_offset['r']]
lift={}
for k in 'lr':
 raw_lift=np.array([max(0.,-.0035-sole_floor(x,k)) for x in samples[:-1]]);lift[k]=np.maximum(periodic_smooth(raw_lift,1.5),0)
 for i,x in enumerate(samples):
  z=lift[k][i%len(lift[k])];x['feet'][k][:3,3]+=[0,0,z];x['knees'][k]=x['knees'][k]+[0,0,z];x['lift_'+k]=float(z)
print('FLOOR',body_shift,boot_offset,{k:float(v.max()) for k,v in lift.items()},flush=True)
floor_shift=np.array([body_shift]*(len(samples)-1))
def reach(x,raise_m):
 out=[]
 for s in 'lr':
  m=models['leg_'+s];hip_local=np.linalg.inv(rest['pelvis'])@rest['thigh_'+s];pel=rigid(x['Rp']);pel[:3,3]=x['pp']+[0,0,raise_m];hip=(pel@hip_local)[:3,3];end=x['feet'][s][:3,3]
  length=sum(np.linalg.norm(rest[a+'_'+s][:3,3]-rest[b+'_'+s][:3,3]) for a,b in [('thigh','calf'),('calf','foot')]);out.append(length-np.linalg.norm(hip-end))
 return min(out)
available=np.array([reach(x,0) for x in samples[:-1]]);raise_raw=np.minimum(.045,.65*np.maximum(available,0));raise_s=periodic_smooth(raise_raw,2.)
raise_s=np.minimum(raise_s,.85*np.maximum(available,0));raise_s=periodic_smooth(raise_s,1.)
# Upper-body secondary motion: one sword-arm swing per stride, opposite to the legs, lagging slightly.
RIGHT_PEAK=3.;A_SWORD=9.;A_SHIELD=3.5;CHEST_YAW=2.5;CARRY_ABDUCT=5.;CARRY_EXT_ROT=12.
def rows_for(start_anchor):
 previous=dict(start_anchor);out=[]
 for i,x in enumerate(samples):
  t=x['t'];pose={n:dict(q=list(REST[n]['q']),loc=list(REST[n]['loc'])) for n in REST}
  for n in LEGS:pose[n]=dict(q=[1,0,0,0],loc=[0,0,0])
  pel=rigid(x['Rp']);pel[:3,3]=x['pp']+[0,0,raise_s[i%len(raise_s)]]
  pre=fk(pose,['root'])['root']@(np.linalg.inv(rest['root'])@rest['pelvis']);b=np.linalg.inv(pre)@pel;pose['pelvis']=dict(q=rq(b[:3,:3]).tolist(),loc=b[:3,3].tolist())
  ph=phase(t,RIGHT_PEAK)
  # Chest: approved orientation, counter-rotating with the right arm, damped pelvis tilt.
  tilt=fractional(x['delta'],.3);chest=axis_angle([0,0,1],CHEST_YAW*math.cos(ph))@tilt@R_chest_rest
  bm=fk(pose,['spine_03']);C=chest@bm['spine_03'][:3,:3].T
  for n,w in [('spine_01',.4),('spine_02',.35),('spine_03',.25)]:
   bm=fk(pose,[n]);set_world_rotation(pose,n,fractional(C,w)@bm[n][:3,:3])
  bm=fk(pose,['spine_03']);chest_delta=bm['spine_03'][:3,:3]@R_chest_rest.T
  # Head keeps its gaze, following a third of the chest motion.
  bm=fk(pose,['Head']);Ch=fractional(chest_delta,.3)@R_head_rest@bm['Head'][:3,:3].T
  for n,w in [('neck_01',.5),('Head',.5)]:
   bm=fk(pose,[n]);set_world_rotation(pose,n,fractional(Ch,w)@bm[n][:3,:3])
  bm=fk(pose);lateral=bm['upperarm_l'][:3,3]-bm['upperarm_r'][:3,3];lateral/=np.linalg.norm(lateral)
  # Rotation about +lateral by -a swings the arm forward (forward is -Y).
  for side,amp,peak in [('r',A_SWORD,RIGHT_PEAK),('l',A_SHIELD,RIGHT_PEAK+30.)]:
   q=phase(t,peak);swing=amp*math.cos(q);flex=(.35 if side=='r' else .4)*amp*math.cos(q-.35);lag=(.3 if side=='r' else .2)*amp*math.sin(q)
   bm=fk(pose,['clavicle_'+side]);set_world_rotation(pose,'clavicle_'+side,axis_angle([0,0,1],(.15 if side=='r' else -.15)*swing)@bm['clavicle_'+side][:3,:3])
   back=np.cross([0,0,1.],lateral);back/=np.linalg.norm(back)
   # Walking carry: weapon arm held 5 degrees wider and turned 12 degrees outward about its own upper-arm axis, so the
   # blade or axe head clears the passing right leg (measured: the rest carry crosses the right shin at frames 16-44).
   # Elbow, wrist, fingers and grip keep the approved rest relation.
   abduct,turn_out=(CARRY_ABDUCT,CARRY_EXT_ROT) if side=='r' else (0.,0.)
   bm=fk(pose,['lowerarm_'+side]);axis=bm['lowerarm_'+side][:3,3]-bm['upperarm_'+side][:3,3]
   set_world_rotation(pose,'upperarm_'+side,axis_angle(lateral,-swing)@axis_angle(back,abduct)@axis_angle(axis,turn_out)@bm['upperarm_'+side][:3,:3])
   bm=fk(pose,['hand_'+side]);up=bm['lowerarm_'+side][:3,3]-bm['upperarm_'+side][:3,3];fo=bm['hand_'+side][:3,3]-bm['lowerarm_'+side][:3,3];hinge=np.cross(up,fo);hinge/=np.linalg.norm(hinge)
   # Rotating the forearm about up x fore by a positive angle opens the shoulder-elbow-wrist angle further (more elbow bend).
   set_world_rotation(pose,'lowerarm_'+side,axis_angle(hinge,flex)@bm['lowerarm_'+side][:3,:3])
   bm=fk(pose,['hand_'+side]);set_world_rotation(pose,'hand_'+side,axis_angle(lateral,-lag)@bm['hand_'+side][:3,:3])
  bm=fk(pose,['pelvis']);controls={};errors={}
  for s in 'lr':
   model=models['leg_'+s];model.static={'pelvis':bm['pelvis']};goal=x['feet'][s];knee=x['knees'][s]+[0,0,raise_s[i%len(raise_s)]*.5];anchor=previous[s]
   def residual(v):
    m=model.fk(v);end=m['foot_'+s];return np.r_[70000*(end[:3,3]-goal[:3,3]),1100*logrot(goal[:3,:3].T@end[:3,:3]),100*(m['calf_'+s][:3,3]-knee),.5*(v-anchor)]
   v,c=fit(residual,anchor,model.lo,model.hi,160);actual=model.fk(v)['foot_'+s];controls['leg_'+s]=model.values(v);previous[s]=v
   errors[s]=dict(position_m=float(np.linalg.norm(actual[:3,3]-goal[:3,3])),orientation_deg=float(np.degrees(np.linalg.norm(logrot(goal[:3,:3].T@actual[:3,:3])))))
  out.append(dict(frame=t,body={n:pose[n] for n in REST},controls=controls,foot_fit=errors,floor_shift_m=float(floor_shift[i%len(floor_shift)]),boot_lift_m=dict(l=x['lift_l'],r=x['lift_r']),pelvis_raise_m=float(raise_s[i%len(raise_s)]),available_reach_m=float(available[i%len(available)]),swing_deg=dict(sword=A_SWORD*math.cos(phase(t,RIGHT_PEAK)),shield=A_SHIELD*math.cos(phase(t,RIGHT_PEAK+30)))))
  if t%10==0:print('ONEHAND_WALK_FIT',t,{s:round(e['position_m']*1000,3) for s,e in errors.items()},round(raise_s[i%len(raise_s)]*1000,1),flush=True)
 return out,previous
start={}
for s in 'lr':
 m=models['leg_'+s];start[s]=np.clip((m.lo+m.hi)*0,m.lo+1e-6,m.hi-1e-6)
first,end_state=rows_for(start)
rows,end2=rows_for({s:values(models['leg_'+s],first[-2]['controls']['leg_'+s]) for s in 'lr'})
seam={s:float(np.degrees(np.abs(values(models['leg_'+s],rows[-1]['controls']['leg_'+s])-values(models['leg_'+s],rows[0]['controls']['leg_'+s])).max())) for s in 'lr'}
rows[-1]=copy.deepcopy(rows[0]);rows[-1]['frame']=60.
worst=max(e['position_m'] for r in rows for e in r['foot_fit'].values());worst_rot=max(e['orientation_deg'] for r in rows for e in r['foot_fit'].values())
print('SEAM_CONTROL_DEG',seam,'WORST_FOOT_MM',worst*1000,'WORST_FOOT_DEG',worst_rot,'RAISE_MM',raise_s.min()*1000,raise_s.max()*1000,flush=True)
assert worst<.002,worst
knees={s:[r['controls']['leg_'+s]['flex'] for r in rows] for s in 'lr'}
def joints(pose):
 bm=fk(pose);o={}
 for s in 'lr':
  up=bm['lowerarm_'+s][:3,3]-bm['upperarm_'+s][:3,3];fo=bm['hand_'+s][:3,3]-bm['lowerarm_'+s][:3,3];o['elbow_'+s]=math.degrees(math.acos(np.clip(up@fo/np.linalg.norm(up)/np.linalg.norm(fo),-1,1)))
  o['wrist_'+s]=bm['lowerarm_'+s][:3,:3].T@bm['hand_'+s][:3,:3]
 return o
rj=joints({n:dict(q=REST[n]['q'],loc=REST[n]['loc']) for n in REST});arm_report={}
for s in 'lr':
 el=[];wr=[]
 for r in rows:
  j=joints(r['body']);el.append(j['elbow_'+s]);wr.append(np.degrees(logrot(rj['wrist_'+s].T@j['wrist_'+s])))
 wr=np.array(wr);arm_report[s]=dict(rest_elbow_bend_deg=rj['elbow_'+s],elbow_bend_range_deg=[min(el),max(el)],wrist_change_forearm_axes_deg=dict(x=[float(wr[:,0].min()),float(wr[:,0].max())],y_axial=[float(wr[:,1].min()),float(wr[:,1].max())],z=[float(wr[:,2].min()),float(wr[:,2].max())]))
print('ARM_REPORT',json.dumps(arm_report),flush=True)
out=dict(rows=rows,frames=[0,60],fps=30,source=donor['source'],source_sha256=donor['source_sha256'],action=donor['action'],method=__doc__.strip(),
 parameters=dict(body_floor_shift_m=body_shift,right_boot_offset_m=boot_offset['r'],symmetric_gait=True,symmetry_position_change_m=asym,toe_out_deg=6,pelvis_raise_cap_m=.045,reach_fraction=.65,chest_counter_yaw_deg=CHEST_YAW,chest_pelvis_tilt_fraction=.3,head_follow_fraction=.3,sword_arm_swing_deg=A_SWORD,carry_abduction_deg=CARRY_ABDUCT,carry_external_rotation_deg=CARRY_EXT_ROT,shield_arm_swing_deg=A_SHIELD,right_arm_peak_frame=RIGHT_PEAK,rest_pelvis_yaw_removed_deg=rest_yaw),
 seam_control_difference_deg=seam,worst_foot_position_m=worst,worst_foot_orientation_deg=worst_rot,knee_flex_range_deg={s:[min(k),max(k)] for s,k in knees.items()},arm_report=arm_report)
# Approved rest legs expressed through the same native controls (cloth pre-roll only; not part of the walk).
bmr=fk({n:dict(q=REST[n]['q'],loc=REST[n]['loc']) for n in REST},['pelvis']);rest_controls={};rest_errors={}
for s in 'lr':
 model=models['leg_'+s];model.static={'pelvis':bmr['pelvis']};goal=restbm['foot_'+s];knee=restbm['calf_'+s][:3,3]
 def residual(v):
  m=model.fk(v);end=m['foot_'+s];return np.r_[70000*(end[:3,3]-goal[:3,3]),1100*logrot(goal[:3,:3].T@end[:3,:3]),100*(m['calf_'+s][:3,3]-knee),.05*v]
 v,c=fit(residual,np.clip(np.zeros(model.size),model.lo+1e-6,model.hi-1e-6),model.lo,model.hi,300);actual=model.fk(v)['foot_'+s];rest_controls['leg_'+s]=model.values(v)
 rest_errors[s]=dict(position_m=float(np.linalg.norm(actual[:3,3]-goal[:3,3])),orientation_deg=float(np.degrees(np.linalg.norm(logrot(goal[:3,:3].T@actual[:3,:3])))))
out['rest_controls']=rest_controls;out['rest_control_fit']=rest_errors;print('REST_LEGS_IN_CONTROLS',rest_errors,flush=True)
(H/'fitted.json').write_text(json.dumps(out));print('ONEHAND_WALK_FITTED',out['knee_flex_range_deg'],flush=True)
