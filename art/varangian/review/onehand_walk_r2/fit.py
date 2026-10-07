"""Walk R2: the R1 gait with natural legs and feet (author 2026-10-06: "The feet/toes of the boots and knee placement
is a little strange").

Feet: the donor ankle path and timing (UAL2 Walk_Carry_Loop, symmetric), stance boots flat at their bind
orientation with the toe joint at its bind angle (the donor and the approved rest curl it 6.4 degrees), each boot
turned out 7 degrees measured on the boot mesh; the toe joint bends only while the heel rises with the ball on the
ground (push-off), so the toes stay on the floor. Knees: kept in the plane of hip, ankle and boot direction (knee over
the toes, no outward bow). Pelvis height: set so the supporting knee follows a natural stance bend (about 9 degrees
at heel strike, 16 at loading, 7 at mid-stance), limited by the reach of both legs. Pelvis, chest, head and arms
(approved rest upper body, small swing, weapon arm carried clear of the leg) as in R1.
"""
import json,math,copy,sys
from pathlib import Path
import numpy as np
H=Path(__file__).absolute().parent;REV=Path(sys.argv[1]) if len(sys.argv)>1 else H.parent
cal=json.loads((H/'calibration.json').read_text());S=cal['scenes']['sword'];donor=json.loads((H/'donor_samples.json').read_text());src=donor['rows'];boots=json.loads((H/'boot_calibration.json').read_text())['states']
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
def periodic_smooth(y,sigma):
 n=len(y);k=np.arange(-int(4*sigma)-1,int(4*sigma)+2);w=np.exp(-.5*(k/sigma)**2);w/=w.sum();return np.array([sum(w[j]*y[(i+k[j])%n] for j in range(len(k))) for i in range(n)])
REST=S['pose'];restbm=fk({n:dict(q=REST[n]['q'],loc=REST[n]['loc']) for n in REST},list(REST))
T=60.;n=len(src)-1
# Symmetric gait (as R1): each side averages its own donor path with the mirrored other side half a cycle away.
SX=np.diag([-1.,1,1,1])
def avg(a,b):
 m=rigid(a[:3,:3]@fractional(a[:3,:3].T@b[:3,:3],.5));m[:3,3]=(a[:3,3]+b[:3,3])/2;return m
def mirror(m):return SX@m@SX
raw={k:[np.array(r['pose'][k]['matrix']) for r in src[:-1]] for k in ['pelvis','foot_l','foot_r']};sym={k:[] for k in raw}
for i in range(n):
 j=(i-n//2)%n;sym['pelvis'].append(avg(raw['pelvis'][i],mirror(raw['pelvis'][j])))
 for a,b in [('l','r'),('r','l')]:sym['foot_'+a].append(avg(raw['foot_'+a][i],mirror(raw['foot_'+b][j])))
for k in sym:sym[k].append(sym[k][0])
P=np.array(sym['pelvis'][:-1]);Pmean=P[0][:3,:3].copy()
for _ in range(8):
 m=np.mean([logrot(Pmean.T@x[:3,:3]) for x in P],0)
 if np.linalg.norm(m)>1e-12:Pmean=Pmean@axis_angle(m,math.degrees(np.linalg.norm(m)))
ploc_mean=P[:,:3,3].mean(0)
R_rest_pelvis=restbm['pelvis'][:3,:3];lat=R_rest_pelvis[:,0];rest_yaw=math.degrees(math.atan2(lat[1],lat[0]));R_pelvis0=axis_angle([0,0,1],-rest_yaw)@R_rest_pelvis
R_chest_rest=restbm['spine_03'][:3,:3];R_head_rest=restbm['Head'][:3,:3]
# Flat boots: bind foot orientation (sole flat with its natural toe spring, toe joint at bind), turned out TOE_OUT
# degrees each, measured on the boot mesh (heel centroid to toe centroid).
TOE_OUT=7.;flat={};mesh_dir={}
for s,sign in [('r',-1.),('l',1.)]:
 Rb=rest['foot_'+s][:3,:3];d=np.array(boots['bind'][s]['heel_to_toe_local']);mesh_dir[s]=d;w=Rb@d
 flat[s]=axis_angle([0,0,1],sign*TOE_OUT-yaw_of(w))@Rb
neutral={s:sym['foot_'+s][f][:3,:3].T@flat[s] for s,f in [('l',8),('r',68)]}
SOLE=boots['approved_rest_ball_at_bind']
sole={s:{p:np.array(SOLE[s]['sole_local'][p]) for p in ['heel','toe','all']} for s in 'lr'}
ball_head={s:(np.linalg.inv(rest['foot_'+s])@rest['ball_'+s])[:3,3] for s in 'lr'}
ball_rest_local={s:(np.linalg.inv(rest['foot_'+s])@rest['ball_'+s])[:3,:3] for s in 'lr'}
lead=np.array(REST['pelvis']['matrix'])[:3,3]-ploc_mean
samples=[]
for i,r in enumerate(src):
 pm=sym['pelvis'][i];delta=pm[:3,:3]@Pmean.T;feet={s:sym['foot_'+s][i].copy() for s in 'lr'}
 for s in 'lr':feet[s][:3,3]+=lead;feet[s]=feet[s]@rigid(neutral[s])
 samples.append(dict(t=r['frame'],Rp=delta@R_pelvis0,pp=pm[:3,3]+lead,feet=feet,delta=delta))
N=len(samples)-1
# Toe break: while the heel lifts and the ball stays near the floor, bend the toe joint by the heel-up pitch so the
# toes stay flat on the ground; zero in flat stance and swing.
def heel_up_pitch(F,s):
 f=F[:3,:3];a=flat[s][:,0];y0=flat[s][:,1];y=f[:,1];y=y-a*(y@a)
 return math.degrees(math.atan2(np.cross(y0,y)@a,y0@y))
def toe_points(F,s,brk):
 R=axis_angle(ball_rest_local[s][:,0],TOE_SIGN*brk);pts=sole[s]['toe']-ball_head[s];pts=pts@R.T+ball_head[s];return pts
# Toe-up direction about the ball's own lateral axis, measured on the rest geometry.
probe=axis_angle(ball_rest_local['l'][:,0],10)@ball_rest_local['l'][:,1];TOE_SIGN=1. if (rest['foot_l'][:3,:3]@probe)[2]>(rest['foot_l'][:3,:3]@ball_rest_local['l'][:,1])[2] else -1.
def world(F,pts):return (rig_world@F@np.c_[pts,np.ones(len(pts))].T)[:3].T
# Seat each boot during its flat stance (left frames 2-10, right 32-40) with one constant offset per boot.
L_WIN=list(range(4,21));R_WIN=[i+60 for i in L_WIN];offset={}
for s,win in [('l',L_WIN),('r',R_WIN)]:
 offset[s]=-.0035-float(np.mean([world(samples[i]['feet'][s],sole[s]['all'])[:,2].min() for i in win]))
 for x in samples:x['feet'][s][:3,3]+=[0,0,offset[s]]
ball_floor={s:float(np.mean([world(samples[i]['feet'][s],ball_head[s][None])[0,2] for i in win])) for s,win in [('l',L_WIN),('r',R_WIN)]}
# Heel strikes (sample where the heel comes back within 6 mm of the floor after swing).
hs={}
for s in 'lr':
 hz=np.array([world(x['feet'][s],sole[s]['heel'])[:,2].min() for x in samples[:-1]])
 hs[s]=next(i for i in range(N) if hz[i]<.006 and hz[(i-1)%N]>=.006)
# Natural stance knee: about 9 degrees at heel strike, 16 at loading (frame 7 after strike), 7 by mid-stance.
def knee_target(phi):return 7+9*math.exp(-.5*((phi-7)/4)**2)
thigh_len={s:float(np.linalg.norm(rest['calf_'+s][:3,3]-rest['thigh_'+s][:3,3])) for s in 'lr'};calf_len={s:float(np.linalg.norm(rest['foot_'+s][:3,3]-rest['calf_'+s][:3,3])) for s in 'lr'}
hip_local={s:np.linalg.inv(rest['pelvis'])@rest['thigh_'+s] for s in 'lr'}
def hip_of(x,z):
 pel=rigid(x['Rp']);pel[:3,3]=[x['pp'][0],x['pp'][1],z];return {s:(pel@hip_local[s])[:3,3] for s in 'lr'}
def z_for(x,s,flex_deg):
 h=hip_of(x,0.);a=x['feet'][s][:3,3];dxy=np.linalg.norm(h[s][:2]-a[:2]);D=math.sqrt(thigh_len[s]**2+calf_len[s]**2+2*thigh_len[s]*calf_len[s]*math.cos(math.radians(flex_deg)))
 return a[2]+math.sqrt(max(D*D-dxy*dxy,0))-h[s][2]
# Reach limit: the leg length at a 5 degree knee bend (the native hinge allows 2).
KNEE_MIN=5.
LMAX={s:math.sqrt(thigh_len[s]**2+calf_len[s]**2+2*thigh_len[s]*calf_len[s]*math.cos(math.radians(KNEE_MIN))) for s in 'lr'}
def z_reach(x,s):
 h=hip_of(x,0.);a=x['feet'][s][:3,3];dxy=np.linalg.norm(h[s][:2]-a[:2]);L=LMAX[s];return a[2]+math.sqrt(max(L*L-dxy*dxy,0))-h[s][2]
def phi_of(i,s):
 phi=(i-hs[s])%N/2.;return phi-N/2. if phi>45 else phi
zt=[]
for i,x in enumerate(samples[:-1]):
 num=0;den=0
 for s in 'lr':
  phi=phi_of(i,s);w=float(np.clip((phi+4)/8,0,1)*np.clip((34-phi)/8,0,1))
  if w>0:num+=w*z_for(x,s,knee_target(max(phi,0)));den+=w
 zt.append(num/den)
zt=np.array(zt);z0=periodic_smooth(zt,3.)
# Push-off: where the trailing leg cannot reach its donor foot at that pelvis height, the heel rises further about the
# ball of the foot (toes stay down) until the ankle is within reach at a 5 degree knee bend.
def pivot(F,s,deg):
 c=(F@np.r_[ball_head[s],1])[:3];R=axis_angle(F[:3,:3][:,0],deg);G=F.copy();G[:3,:3]=R@F[:3,:3];G[:3,3]=R@(F[:3,3]-c)+c;return G
probe=pivot(samples[0]['feet']['l'],'l',2.);UP=1. if probe[2,3]>samples[0]['feet']['l'][2,3] else -1.
extra={s:np.zeros(N) for s in 'lr'}
for s in 'lr':
 for i,x in enumerate(samples[:-1]):
  F=x['feet'][s];bz=world(F,ball_head[s][None])[0,2]
  if bz>ball_floor[s]+.012:continue
  L=LMAX[s];h=hip_of(x,z0[i])[s]
  if np.linalg.norm(h-F[:3,3])<=L:continue
  lo,hi=0.,40.
  for _ in range(40):
   m=(lo+hi)/2
   if np.linalg.norm(h-pivot(F,s,UP*m)[:3,3])>L:lo=m
   else:hi=m
  extra[s][i]=hi
 extra[s]=periodic_smooth(extra[s],1.5)
 for i,x in enumerate(samples):x['feet'][s]=pivot(x['feet'][s],s,UP*extra[s][i%N])
brk={}
for s in 'lr':
 pitch=np.array([heel_up_pitch(x['feet'][s],s) for x in samples[:-1]]);bz=np.array([world(x['feet'][s],ball_head[s][None])[0,2] for x in samples[:-1]])
 contact=np.clip(1-(bz-ball_floor[s]-.012)/.02,0,1);brk[s]=np.clip(periodic_smooth(np.clip(pitch,0,None)*contact,2.5),0,50)
# Anti-sink lift per boot (heel, ball-region and bent toe points), smoothed; it only ever raises a boot.
lift={}
for s in 'lr':
 low=[]
 for i,x in enumerate(samples[:-1]):
  F=x['feet'][s];pts=np.r_[world(F,sole[s]['heel']),world(F,toe_points(F,s,brk[s][i]))];low.append(pts[:,2].min())
 lift[s]=np.maximum(periodic_smooth(np.maximum(0,-.0035-np.array(low)),1.5),0)
 for i,x in enumerate(samples):x['feet'][s][:3,3]+=[0,0,lift[s][i%N]]
zr=np.array([min(z_reach(x,s) for s in 'lr') for x in samples[:-1]]);z=np.minimum(z0,zr)
for _ in range(6):z=np.minimum(periodic_smooth(z,1.5),zr)
pelvis_z=z
print('HEEL_STRIKE_SAMPLES',hs,'OFFSETS',offset,'PUSH_OFF_EXTRA_MAX',{s:float(extra[s].max()) for s in 'lr'},'TOE_BREAK_MAX',{s:float(brk[s].max()) for s in 'lr'},'LIFT_MAX',{s:float(lift[s].max()) for s in 'lr'},'PELVIS_Z',float(z.min()),float(z.max()),'REACH_LIMITED',int((np.abs(z-zr)<2e-4).sum()),'MAX_BELOW_TARGET_MM',float((z0-z).max()*1000),flush=True)
RIGHT_PEAK=3.;A_SWORD=9.;A_SHIELD=3.5;CHEST_YAW=2.5;CARRY_ABDUCT=5.;CARRY_EXT_ROT=12.
def phase(t,peak):return 2*math.pi*(t-peak)/T
KNEE_DIR={}
for s in 'lr':
 w=flat[s]@mesh_dir[s];w[2]=0;KNEE_DIR[s]=w/np.linalg.norm(w)
def boot_dir(F,s):return KNEE_DIR[s]
def rows_for(start_anchor):
 previous=dict(start_anchor);out=[]
 for i,x in enumerate(samples):
  t=x['t'];k=i%N;pose={nm:dict(q=list(REST[nm]['q']),loc=list(REST[nm]['loc'])) for nm in REST}
  for nm in LEGS:pose[nm]=dict(q=[1,0,0,0],loc=[0,0,0])
  for s in 'lr':pose['ball_'+s]=dict(q=rq(axis_angle([1,0,0],TOE_SIGN*brk[s][k])).tolist(),loc=[0,0,0])
  pel=rigid(x['Rp']);pel[:3,3]=[x['pp'][0],x['pp'][1],pelvis_z[k]]
  pre=fk(pose,['root'])['root']@(np.linalg.inv(rest['root'])@rest['pelvis']);b=np.linalg.inv(pre)@pel;pose['pelvis']=dict(q=rq(b[:3,:3]).tolist(),loc=b[:3,3].tolist())
  ph=phase(t,RIGHT_PEAK)
  tilt=fractional(x['delta'],.3);chest=axis_angle([0,0,1],CHEST_YAW*math.cos(ph))@tilt@R_chest_rest
  bm=fk(pose,['spine_03']);C=chest@bm['spine_03'][:3,:3].T
  for nm,w in [('spine_01',.4),('spine_02',.35),('spine_03',.25)]:
   bm=fk(pose,[nm]);set_world_rotation(pose,nm,fractional(C,w)@bm[nm][:3,:3])
  bm=fk(pose,['spine_03']);chest_delta=bm['spine_03'][:3,:3]@R_chest_rest.T
  bm=fk(pose,['Head']);Ch=fractional(chest_delta,.3)@R_head_rest@bm['Head'][:3,:3].T
  for nm,w in [('neck_01',.5),('Head',.5)]:
   bm=fk(pose,[nm]);set_world_rotation(pose,nm,fractional(Ch,w)@bm[nm][:3,:3])
  bm=fk(pose);lateral=bm['upperarm_l'][:3,3]-bm['upperarm_r'][:3,3];lateral/=np.linalg.norm(lateral)
  for side,amp,peak in [('r',A_SWORD,RIGHT_PEAK),('l',A_SHIELD,RIGHT_PEAK+30.)]:
   q=phase(t,peak);swing=amp*math.cos(q);flex=(.35 if side=='r' else .4)*amp*math.cos(q-.35);lag=(.3 if side=='r' else .2)*amp*math.sin(q)
   bm=fk(pose,['clavicle_'+side]);set_world_rotation(pose,'clavicle_'+side,axis_angle([0,0,1],(.15 if side=='r' else -.15)*swing)@bm['clavicle_'+side][:3,:3])
   back=np.cross([0,0,1.],lateral);back/=np.linalg.norm(back)
   # Walking carry (R1): weapon arm 5 degrees wider and turned 12 degrees out about the upper-arm axis.
   abduct,turn_out=(CARRY_ABDUCT,CARRY_EXT_ROT) if side=='r' else (0.,0.)
   bm=fk(pose,['lowerarm_'+side]);axis=bm['lowerarm_'+side][:3,3]-bm['upperarm_'+side][:3,3]
   set_world_rotation(pose,'upperarm_'+side,axis_angle(lateral,-swing)@axis_angle(back,abduct)@axis_angle(axis,turn_out)@bm['upperarm_'+side][:3,:3])
   bm=fk(pose,['hand_'+side]);up=bm['lowerarm_'+side][:3,3]-bm['upperarm_'+side][:3,3];fo=bm['hand_'+side][:3,3]-bm['lowerarm_'+side][:3,3];hinge=np.cross(up,fo);hinge/=np.linalg.norm(hinge)
   set_world_rotation(pose,'lowerarm_'+side,axis_angle(hinge,flex)@bm['lowerarm_'+side][:3,:3])
   bm=fk(pose,['hand_'+side]);set_world_rotation(pose,'hand_'+side,axis_angle(lateral,-lag)@bm['hand_'+side][:3,:3])
  bm=fk(pose,['pelvis']);controls={};errors={}
  for s in 'lr':
   model=models['leg_'+s];model.static={'pelvis':bm['pelvis']};goal=x['feet'][s];anchor=previous[s];fwd=boot_dir(goal,s)
   def residual(v):
    m=model.fk(v);end=m['foot_'+s];hip=m['thigh_'+s][:3,3];knee=m['calf_'+s][:3,3];line=end[:3,3]-hip;nrm=np.cross(line,fwd);nrm/=np.linalg.norm(nrm)
    return np.r_[70000*(end[:3,3]-goal[:3,3]),1100*logrot(goal[:3,:3].T@end[:3,:3]),3000*((knee-hip)@nrm),.5*(v-anchor)]
   v,c=fit(residual,anchor,model.lo,model.hi,160);m=model.fk(v);actual=m['foot_'+s];controls['leg_'+s]=model.values(v);previous[s]=v
   hip=m['thigh_'+s][:3,3];line=actual[:3,3]-hip;nrm=np.cross(line,fwd);nrm/=np.linalg.norm(nrm)
   errors[s]=dict(position_m=float(np.linalg.norm(actual[:3,3]-goal[:3,3])),orientation_deg=float(np.degrees(np.linalg.norm(logrot(goal[:3,:3].T@actual[:3,:3])))),knee_off_plane_m=float((m['calf_'+s][:3,3]-hip)@nrm))
  out.append(dict(frame=t,body={nm:pose[nm] for nm in REST},controls=controls,foot_fit=errors,pelvis_z_m=float(pelvis_z[k]),pelvis_z_target_m=float(zt[k]),reach_limit_z_m=float(zr[k]),toe_break_deg=dict(l=float(brk['l'][k]),r=float(brk['r'][k])),boot_lift_m=dict(l=float(lift['l'][k]),r=float(lift['r'][k])),swing_deg=dict(sword=A_SWORD*math.cos(phase(t,RIGHT_PEAK)),shield=A_SHIELD*math.cos(phase(t,RIGHT_PEAK+30)))))
  if t%10==0:print('WALK_R2_FIT',t,{s:(round(e['position_m']*1000,3),round(e['knee_off_plane_m']*1000,1)) for s,e in errors.items()},{s:round(controls['leg_'+s]['flex'],1) for s in 'lr'},flush=True)
 return out,previous
start={s:np.clip(np.zeros(models['leg_'+s].size),models['leg_'+s].lo+1e-6,models['leg_'+s].hi-1e-6) for s in 'lr'}
first,_=rows_for(start)
rows,_=rows_for({s:values(models['leg_'+s],first[-2]['controls']['leg_'+s]) for s in 'lr'})
seam={s:float(np.degrees(np.abs(values(models['leg_'+s],rows[-1]['controls']['leg_'+s])-values(models['leg_'+s],rows[0]['controls']['leg_'+s])).max())) for s in 'lr'}
rows[-1]=copy.deepcopy(rows[0]);rows[-1]['frame']=60.
worst=max(e['position_m'] for r in rows for e in r['foot_fit'].values());worst_rot=max(e['orientation_deg'] for r in rows for e in r['foot_fit'].values());worst_plane=max(abs(e['knee_off_plane_m']) for r in rows for e in r['foot_fit'].values())
knees={s:[r['controls']['leg_'+s]['flex'] for r in rows] for s in 'lr'}
stance_knee={s:[r['controls']['leg_'+s]['flex'] for i,r in enumerate(rows[:-1]) if 0<=((i-hs[s])%N)/2.<=30] for s in 'lr'}
print('SEAM_CONTROL_DEG',seam,'WORST_FOOT_MM',worst*1000,'WORST_FOOT_DEG',worst_rot,'WORST_KNEE_OFF_PLANE_MM',worst_plane*1000,'STANCE_KNEE',{s:[round(min(v),1),round(max(v),1)] for s,v in stance_knee.items()},flush=True)
assert worst<.002,worst
out=dict(rows=rows,frames=[0,60],fps=30,source=donor['source'],source_sha256=donor['source_sha256'],action=donor['action'],method=__doc__.strip(),
 parameters=dict(toe_out_deg=TOE_OUT,boot_offsets_m=offset,toe_sign=TOE_SIGN,heel_strike_samples=hs,knee_target='7+9*exp(-0.5*((phi-7)/4)^2) deg, phi = frames after heel strike, stance 0-30',chest_counter_yaw_deg=CHEST_YAW,sword_arm_swing_deg=A_SWORD,shield_arm_swing_deg=A_SHIELD,carry_abduction_deg=CARRY_ABDUCT,carry_external_rotation_deg=CARRY_EXT_ROT,right_arm_peak_frame=RIGHT_PEAK,rest_pelvis_yaw_removed_deg=rest_yaw),
 seam_control_difference_deg=seam,worst_foot_position_m=worst,worst_foot_orientation_deg=worst_rot,worst_knee_off_plane_m=worst_plane,knee_flex_range_deg={s:[min(k),max(k)] for s,k in knees.items()},stance_knee_flex_range_deg={s:[min(v),max(v)] for s,v in stance_knee.items()},pelvis_z_range_m=[float(pelvis_z.min()),float(pelvis_z.max())],toe_break_max_deg={s:float(brk[s].max()) for s in 'lr'})
r1=json.loads((REV/'onehand_walk_r1/fitted.json').read_text());out['rest_controls']=r1['rest_controls']
(H/'fitted.json').write_text(json.dumps(out));print('WALK_R2_FITTED',out['knee_flex_range_deg'],out['pelvis_z_range_m'],flush=True)
