"""Lord R23 strike (Claude, 2026-10-05): R22 with a straight, centred raise and strike.

Author direction 2026-10-05 on R22: "When raised for the overhead, the position of the mace
and hands isn't right, it should be straighter, it's tilted off to the side too much. We want
a clean strike." Measured on R22: hands centred within 3 cm, but the haft leaned 15-20 deg to
his right at the top of the raise and ended the follow-through pointing 65 deg to his right.
R23 changes from R22: the designed path takes over from the start of the raise (p 6-22,
not 38-48), the haft heading turns from the guard's diagonal to straight ahead by p=22 and
stays in the body's centre plane through the strike and follow-through, and the raise goes
to a near-vertical, centred top. The approved R13 guard at frames 0 and 160 is unchanged.

R22 notes follow.

Author direction 2026-10-05: "Bring his arms and elbows in more for the strike,
make him follow through more, make it smooth."

Builds on waist_strike_r21.py (same R13 guard initialisation, R20 body records,
R20 arm guide, coupled native arm model and equipped checks). Changes:
- elbow-in pull: each elbow's outward offset from its shoulder is held at least
  INWARD metres inside the R21 value for the same source time, ramped in through
  the wind-up (one-sided; the solver uses arm swivel, the grips stay locked);
- follow-through: a new parameter span p in (55, 55+EXT] after R20's last pose.
  The right-hand goal drops and centres in the chest frame, the mace axis pitches
  down about the body's lateral axis, and the trunk bends further;
- timing: one monotone PCHIP curve frame -> p with no hold at impact, fastest
  through the downswing, then the recovery retraces the checked poses back to
  the guard on a smooth curve.
Run on the protected R13 scene (author.py asserts its hash). Modes:
  probe   solve key p values only, print metrics, save nothing
  full    solve every frame, guard-check, key and save the candidate
"""
from pathlib import Path
P=Path(__file__).parent
exec(compile((P/'author.py').read_text().split('rows=[]\nfor phase')[0],str(P/'author.py'),'exec'))
sys.path.insert(0,'D:/CodexArtDeps/scipy-1.15.3')
from scipy.optimize import least_squares
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import PchipInterpolator
RUN=sys.argv[-1]
# Optional numeric overrides from the environment, e.g. LORD_R22_OVR="W_ELBOW=20000,INWARD=0.1".
# (Not in the mode string: author.py makes a folder named after the mode.)
import os
OVR={k:float(v) for k,v in (x.split('=') for x in os.environ.get('LORD_R22_OVR','').split(',') if x)}
from approved_r22 import widen_wrists,equipped_observation_r22
import approved_r22
# DIAGNOSTIC ONLY (walk mode never saves): LORD_DIAG_WRIST_X / _Z try a wider wrist range
# than the author approved, to test whether it would make a straight, deep strike feasible.
if RUN=='walk' and os.environ.get('LORD_DIAG_WRIST_X'):approved_r22.APPROVED['x']=math.radians(float(os.environ['LORD_DIAG_WRIST_X']))
# DIAGNOSTIC ONLY: LORD_DIAG_SLEEVE_MARGIN lets the sleeve guide come closer to (or inside) the cuirass hull.
SLEEVE_MARGIN=float(os.environ['LORD_DIAG_SLEEVE_MARGIN']) if RUN=='walk' and os.environ.get('LORD_DIAG_SLEEVE_MARGIN') else .015
if RUN=='walk' and os.environ.get('LORD_DIAG_WRIST_Z'):approved_r22.APPROVED['z']=math.radians(float(os.environ['LORD_DIAG_WRIST_Z']))
CFG=dict(INWARD=.12,EXT=48.,W_ELBOW=40000.,YAW_BLEND=1.,W_SIDE=20000.,SIDE_RELEASE=60.,SIDE_RELEASE_SPAN=20.,BEND1_END=22.,BEND2_END=8.,STEP=10.,W_RETURN=300.,MIN_FLEX=22.,W_MINFLEX=20000.,ELBOW_START=40.,ELBOW_SPAN=14.,W_GOAL=1500.,W_PATH=30000.,W_AXIS=8000.,
 # Hand-midpoint path in the body frame: U up from pelvis, F forward of the shoulder
 # midpoint, L left of the chest centre (metres), and mace pitch above horizontal.
 # p=38 is this solver's measured top of the wind-up (walk, 2026-10-05); the path takes over from R21 between
 # p=38 and 48. Lower, closer, centred hands let the elbows bend and come in.
 PATH=[(6,.879,.254,.03,15.4),(38,.82,.40,0.,85.),(55,.42,.42,0.,15.),(79,.33,.43,0.,-2.),(103,.29,.43,0.,-12.)],
 PATH_START=6.,PATH_SPAN=28.,
 # Lateral offset of the strike plane (metres, + = his left) from the top of the raise on.
 PLANE_L=0.,
 # Extra trunk flexion as one smooth curve over p (R21: 14/4 deg reached at p=55).
 BEND1=[(25,0.),(55,14.),(103,22.)],BEND2=[(25,0.),(55,4.),(103,8.)])
CFG.update(OVR)
OUT=Path('D:/CodexArtBackups/lord-attack-r23');OUT.mkdir(exist_ok=True)
SRC=Path('D:/CodexArtBackups/lord-attack-r20/Lord_R20_Soft_Crouched_Attack_REVIEW.blend')
bpy.ops.wm.open_mainfile(filepath=str(SRC));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];guard.rig=rig;scene=bpy.context.scene
weapon=bpy.data.objects['Lord_Drawn_Spathion'];skin=bpy.data.objects['Male_Peasant_Arms'];torso=bpy.data.objects['Lord_R14_Lamellar_Torso'];sourceCape=bpy.data.objects['Lord_R43_Settled_Cape']
# Author-approved 2026-10-05: widen only the wrist axes, after the R16 seal check (approved_r22.py).
widenedWrists=widen_wrists(guard,rig)
records=[];nativeRows=[]
for f in range(56):
 scene.frame_set(f);bpy.context.view_layer.update();records.append({p.name:p.matrix_basis.copy() for p in rig.pose.bones});nativeRows.append({n:rig.pose.bones[n].rotation_euler.copy() for n in guard.names})
scene.frame_set(0);bpy.context.view_layer.update()
for o in [rig,weapon,sourceCape]:
 if o.animation_data and o.animation_data.action:o.animation_data.action.use_fake_user=True;o.animation_data.action=None
models={s:coupled.Arm(rig,cal[s]['setup']) for s in 'lr'}
lo=np.r_[models['l'].lo,models['r'].lo,np.radians([-25,-8,-8])];hi=np.r_[models['l'].hi,models['r'].hi,np.radians([25,8,8])]
sourceSamples=json.loads(Path('D:/CodexArtBackups/lord-attack-r20/authoring_report.json').read_text())['samples'][:56]
raw=np.array([r['values'] for r in sourceSamples]);sm=gaussian_filter1d(raw,1.5,axis=0,mode='nearest');sm[0]=raw[0];sm[-1]=raw[-1]
trajectory=PchipInterpolator(np.arange(56),sm)
gripShift=originalSockets['l'][2]-(weaponLocal[:,2].min()+.045);originalSockets['l'][2]-=gripShift;originalSockets['r'][2]-=gripShift;sockets['l']=originalSockets['l'].copy()
EXT=CFG['EXT'];PEND=55+EXT
CFG['BEND1'][-1]=(CFG['BEND1'][-1][0],CFG['BEND1_END']);CFG['BEND2'][-1]=(CFG['BEND2'][-1][0],CFG['BEND2_END'])
bend1=PchipInterpolator(*zip(*CFG['BEND1']));bend2=PchipInterpolator(*zip(*CFG['BEND2']))
pathCurve=PchipInterpolator([k[0] for k in CFG['PATH']],np.array([k[1:] for k in CFG['PATH']]),axis=0)
def store(table,path,values,f):
 for i,v in enumerate(values):table.setdefault((path,i),[]).extend((float(f),float(v)))
def body(p):
 t=min(p,55.);i=min(int(t),54);a=t-i
 for n in records[0]:
  A=records[i][n];B=records[i+1][n];rig.pose.bones[n].matrix_basis=Matrix.LocRotScale(A.translation.lerp(B.translation,a),A.to_quaternion().slerp(B.to_quaternion(),a),A.to_scale().lerp(B.to_scale(),a))
 for n,(loc,scale) in guard.transforms.items():rig.pose.bones[n].location=loc;rig.pose.bones[n].scale=scale;rig.pose.bones[n].rotation_euler=tuple((1-a)*v+a*w for v,w in zip(nativeRows[i][n],nativeRows[i+1][n]))
 bpy.context.view_layer.update();drive=s5((t-25)/30);ft=s5((p-55)/EXT) if p>55 else 0.
 for n,curve in [('spine_01',bend1),('spine_02',bend2)]:
  pb=rig.pose.bones[n];M=pb.matrix.copy();q=Quaternion(Vector((1,0,0)),math.radians(float(curve(np.clip(p,25,PEND)))));pb.matrix=Matrix.LocRotScale(M.translation,q@M.to_quaternion(),M.to_scale());bpy.context.view_layer.update()
 return drive,ft
def frame_axes():
 out=np.array((rig.pose.bones['upperarm_l'].head-rig.pose.bones['upperarm_r'].head).normalized())
 up=np.array((rig.pose.bones['Head'].head-rig.pose.bones['pelvis'].head).normalized());fwd=np.cross(out,up);return out,up,fwd/np.linalg.norm(fwd)
def lateral(hands,out):
 return {s:float((hands[s][3]['Elbow'][:3,3]-hands[s][3]['Shoulder'][:3,3])@(out if s=='l' else -out)) for s in 'lr'}
def set_socket(p):sockets['r'][2]=originalSockets['r'][2]-.04*s5(sourceSamples[min(55,round(p))]['phase']/.4)
def solve(p,previous,ref=None,wref=0.):
 """Coupled two-arm fit at parameter p. Returns x, weapon matrix, diagnostics."""
 drive,ft=body(p);set_socket(p)
 for m in models.values():m.refresh()
 for n in skinFields:staticSkin[n]=np.array(rig.pose.bones[n].matrix)
 out,up,fwd=frame_axes();t=min(p,55.);guide=trajectory(t).copy()
 for i,s in [(3,'l'),(10,'r')]:guide[i]=(1-drive)*guide[i]+drive*math.radians(36-cal[s]['setup']['neutral_flex_deg'])
 h0,Q0,pos0=current(guide);goal=h0['r'][0].copy();axis=Q0[:,2].copy();latRef=lateral(h0,out)
 b=s5((p-CFG['PATH_START'])/CFG['PATH_SPAN']);wgoal=CFG['W_GOAL']+(CFG['W_PATH']-CFG['W_GOAL'])*b;waxis=CFG['W_GOAL']+(CFG['W_AXIS']-CFG['W_GOAL'])*b;wflex=5000*(1-b)+500*b
 if b>0:
  U,F,L,pitch=(float(v) for v in pathCurve(np.clip(p,CFG['PATH'][0][0],PEND)))
  w=lambda n:np.array(bindings.forward_height(rig.matrix_world@rig.pose.bones[n].head))
  pel=w('pelvis');mid=(w('upperarm_l')+w('upperarm_r'))/2;c3=w('spine_03')
  L=L+CFG['PLANE_L']*s5((p-30)/12)
  P=pel+U*up+((mid-pel)@fwd+F)*fwd+((c3-pel)@out+L)*out
  # Keep the haft's natural diagonal (its heading from the R20 guide, frozen
  # after p=55) and change only its pitch; forcing it straight ahead fights both grips.
  href=axis if p<=55 else axis55;h=href.copy();h[2]=0;h/=np.linalg.norm(h)
  # Optionally turn the haft's heading part way toward the body's forward
  # direction during the downswing, so both hands come nearer the centreline.
  hf=fwd.copy();hf[2]=0;hf/=np.linalg.norm(hf);yb=CFG['YAW_BLEND']*s5((p-CFG['PATH_START'])/CFG['PATH_SPAN']);h=(1-yb)*h+yb*hf;h/=np.linalg.norm(h);A=math.cos(math.radians(pitch))*h+math.sin(math.radians(pitch))*np.array([0,0,1.])
  spacing=float(sockets['r'][2]-sockets['l'][2]);designed=P+.5*spacing*A
  goal=(1-b)*goal+b*designed;axis=(1-b)*axis+b*A;axis/=np.linalg.norm(axis)
  if p>55:latRef=lat55
 # Elbow-in starts with the downswing, after the approved raised guard.
 elbowDrive=s5((p-CFG['ELBOW_START'])/CFG['ELBOW_SPAN'])
 latTarget={s:latRef[s]-CFG['INWARD']*elbowDrive for s in 'lr'}
 _,normals,offsets=hull(gk.world_mesh(torso)[0])
 def fun(x):
  hands,Q,pos=current(x);r=[*(640000*(hands['l'][0]-(pos+Q@sockets['l']))),*(20*(x-guide)),*(wgoal*(hands['r'][0]-goal)),*(waxis*(Q[:,2]-axis))]
  expected=Q@sourceR.T@sourceHands['l'][1];q=Matrix(expected.T@hands['l'][1]).to_quaternion();roll=2*math.atan2(float(np.array(q)[1:]@(expected.T@Q[:,2])),q.w);roll=(roll+math.pi)%(2*math.pi)-math.pi;r.append(120000*max(0,abs(roll)-math.radians(26)))
  cloth=skin_guide(hands);dist=np.max(cloth@normals.T-offsets,axis=1);r.extend(300000*np.maximum(0,SLEEVE_MARGIN-dist))
  lat=lateral(hands,out)
  for j,s in enumerate('lr'):
   H=hands[s][2];pp=np.array(cal[s]['palm_hand_local_m']);a=np.array(cal[s]['palm_axes']['width_hand_local']);point=H[:3,:3]@pp+H[:3,3];d=H[:3,:3]@a*.005;width=mapped(point+d)-mapped(point-d);width/=np.linalg.norm(width);angle=math.acos(np.clip(abs(float(width@Q[:,2])),-1,1));r.append(160000*max(0,angle-math.radians(channelLimits[s]-.5)))
   r.append(wflex*(x[j*7+3]-guide[j*7+3]))
   r.append(CFG['W_ELBOW']*max(0,lat[s]-latTarget[s]))
   # Soft elbows (author, R20): never lock straight during the strike.
   flexDeg=math.degrees(x[j*7+3])+cal[s]['setup']['neutral_flex_deg'];r.append(CFG['W_MINFLEX']*max(0,math.radians(CFG['MIN_FLEX']-flexDeg))*max(b,elbowDrive))  # R23: also through the raise
   # Tucked arms must stay clear of the armour: forearm and hand clearance as R18.
   M=hands[s][3];E=M['Elbow'][:3,3];Wr=M['HandDriver'][:3,3]
   for fraction in (.25,.5,.75):
    q3=mapped(RW[:3,:3]@(E+(Wr-E)*fraction)+RW[:3,3]);r.append(40000*max(0,.045-float(np.max(normals@q3-offsets))))
   r.append(80000*max(0,.075-float(np.max(normals@hands[s][0]-offsets))))
  if previous is not None:r.extend(2*(x-previous))
  if ref is not None:r.extend(wref*(x-ref))
  # Clean strike (author 2026-10-05, "Straight hit, curve after"): no sideways lean of the
  # haft from the straightened raise through the hit; released after the hit so the
  # follow-through can ease toward his right hip (a dead-straight low finish drives his
  # arms into the cuirass).
  sideOn=s5((p-CFG['PATH_START'])/CFG['PATH_SPAN'])*(1-s5((p-CFG['SIDE_RELEASE'])/CFG['SIDE_RELEASE_SPAN']))
  r.append(CFG['W_SIDE']*sideOn*float(Q[:,2]@out))
  return np.array(r)
 def jac(x):return np.column_stack([(fun(x+np.eye(17)[i]*.0002)-fun(x-np.eye(17)[i]*.0002))/.0004 for i in range(17)])
 # Smoothness: each control may move at most STEP degrees from the previous
 # solved frame (the guard allows 20 deg/frame; this keeps the path continuous).
 low,high=lo.copy(),hi.copy()
 if previous is not None:low=np.maximum(lo,previous-math.radians(CFG['STEP']));high=np.minimum(hi,previous+math.radians(CFG['STEP']))
 seed=np.clip(guide if previous is None else previous,low+1e-7,high-1e-7)
 x=least_squares(fun,seed,bounds=(low,high),jac=jac,max_nfev=120,ftol=1e-8,xtol=1e-9,gtol=1e-8).x
 for j,s in enumerate('lr'):models[s].apply(x[7*j:7*j+7])
 bpy.context.view_layer.update();hands,Q,pos=current(x);W=Matrix(Q.tolist()).to_4x4();W.translation=Vector(pos);weapon.matrix_world=W;bpy.context.view_layer.update()
 lat=lateral(hands,out);hm=(hands['l'][0]+hands['r'][0])/2;pel=np.array(bindings.forward_height(rig.matrix_world@rig.pose.bones['pelvis'].head))
 midw=(np.array(bindings.forward_height(rig.matrix_world@rig.pose.bones['upperarm_l'].head))+np.array(bindings.forward_height(rig.matrix_world@rig.pose.bones['upperarm_r'].head)))/2
 flex={s:round(float(np.degrees(x[7*j+3]))+cal[s]['setup']['neutral_flex_deg'],1) for j,s in enumerate('lr')}
 diag=dict(p=round(p,2),elbow_lat_cm={s:round(100*lat[s],1) for s in 'lr'},elbow_target_cm={s:round(100*latTarget[s],1) for s in 'lr'},
  hands_up_cm=round(100*float((hm-pel)@up),1),hands_centre_cm=round(100*float(hm@out-np.array(bindings.forward_height(rig.matrix_world@rig.pose.bones['spine_03'].head))@out),1),
  elbow_width_cm=round(100*float((hands['l'][3]['Elbow'][:3,3]-hands['r'][3]['Elbow'][:3,3])@out),1),shoulder_width_cm=round(100*float((hands['l'][3]['Shoulder'][:3,3]-hands['r'][3]['Shoulder'][:3,3])@out),1),
  hand_U_cm=round(100*float((hm-pel)@up),1),hand_F_cm=round(100*float((hm-midw)@fwd),1),elbow_flex_deg=flex,
  mace_side_deg=round(math.degrees(math.asin(float(np.clip(Q[:,2]@out,-1,1)))),1),
  mace_pitch=round(math.degrees(math.asin(float(np.clip(Q[2,2],-1,1)))),1),goal_miss_mm=round(1000*float(np.linalg.norm(hands['r'][0]-goal)),1),axis_miss_deg=round(math.degrees(math.acos(float(np.clip(Q[:,2]@axis/np.linalg.norm(axis),-1,1)))),1))
 # Which constraints are active (margin near zero = holding the pose back).
 act={}
 for s_ in 'lr':
  M=hands[s_][3];E=M['Elbow'][:3,3];Wr=M['HandDriver'][:3,3]
  act['hand_clear_mm_'+s_]=round(1000*(float(np.max(normals@hands[s_][0]-offsets))-.075),1)
  act['forearm_clear_mm_'+s_]=round(1000*(min(float(np.max(normals@mapped(RW[:3,:3]@(E+(Wr-E)*fr)+RW[:3,3])-offsets)) for fr in (.25,.5,.75))-.045),1)
 act['sleeve_clear_mm']=round(1000*(float(np.min(np.max(skin_guide(hands)@normals.T-offsets,axis=1)))-.015),1)
 diag['margins']=act
 return x,W,diag
# Reference end state of R20/R21 at p=55 (frozen, no follow-through bend yet).
body(55.);set_socket(55.)
for m in models.values():m.refresh()
g55=trajectory(55.).copy()
for i,s in [(3,'l'),(10,'r')]:g55[i]=(1-1)*g55[i]+math.radians(36-cal[s]['setup']['neutral_flex_deg'])
_h,_Q,_=current(g55);h55=_h['r'][0].copy();axis55=_Q[:,2].copy();chest55=rig.pose.bones['spine_03'].matrix.copy();centre55=np.array(bindings.forward_height(rig.matrix_world@chest55.translation));lat55=lateral(_h,frame_axes()[0])
def check(W):
 guard.structural();obs=observe(W);equipped_observation_r22(obs);return obs
if RUN=='probe':
 previous=None;rows=[]
 for p in [0,20,38,46,55,63,71,79,87,95,PEND]:
  x,W,diag=solve(float(p),previous);previous=x
  try:check(W);diag['guard']='PASS'
  except Exception as e:diag['guard']=str(e)[:160]
  rows.append(diag);print('## probe',json.dumps(diag),flush=True)
 (OUT/'probe.json').write_text(json.dumps(dict(cfg=CFG,rows=rows),indent=1))
if RUN=='limits':
 # How far can each elbow come in with the grips held on the R21 path, and which
 # native limits stop it? Diagnostic only; nothing saved.
 PNAMES=['shoulder_x','shoulder_y','shoulder_z','elbow','forearm_twist','wrist_x','wrist_z']
 res=[]
 for wg,we in [(1500,0),(30000,1500),(30000,6000),(30000,20000)]:
  CFG['W_GOAL']=wg;CFG['W_ELBOW']=we
  for pp in [38.,46.,55.]:
   x,W,diag=solve(pp,None)
   bound=[f"{'lr'[j//7]}.{PNAMES[j%7]}:{'lo' if x[j]<=lo[j]+1e-3 else 'hi'}" for j in range(14) if x[j]<=lo[j]+1e-3 or x[j]>=hi[j]-1e-3]
   diag.update(w_goal=wg,w_elbow=we,at_bounds=bound);res.append(diag);print('## limits',json.dumps(diag),flush=True)
 (OUT/'limits.json').write_text(json.dumps(res,indent=1))
if RUN=='walk':
 # Continuation along the path in small steps, each seeded by the previous solve.
 PN=['sx','sy','sz','elbow','twist','wx','wz'];previous=None;rows=[]
 print('## rig world', [list(map(lambda v:round(v,3),r)) for r in rig.matrix_world],flush=True)
 for pp in list(range(0,38,6))+list(range(38,int(PEND)+1,4)):
  x,W,diag=solve(float(pp),previous);previous=x
  try:check(W);diag['guard']='PASS'
  except Exception as e:diag['guard']=str(e)[:90]
  diag['at_bounds']=[f"{'lr'[j//7]}.{PN[j%7]}:{'lo' if x[j]<=lo[j]+1e-3 else 'hi'}" for j in range(14) if x[j]<=lo[j]+1e-3 or x[j]>=hi[j]-1e-3]
  diag['wrist_deg']={s:[round(float(np.degrees(x[7*j+5])),1),round(float(np.degrees(x[7*j+6])),1)] for j,s in enumerate('lr')};rows.append(diag);print('## walk',json.dumps({k:diag[k] for k in ['p','hand_U_cm','hand_F_cm','mace_pitch','mace_side_deg','goal_miss_mm','axis_miss_deg','margins','at_bounds','guard']}),flush=True)
 (OUT/'walk.json').write_text(json.dumps(dict(cfg=CFG,rows=rows),indent=1))
if RUN.startswith('grid'):
 # Feasibility scan of the follow-through end pose (or impact with grid:55):
 # which hand height/reach and mace pitch the native limits and guard allow.
 pk=float(RUN.split(':')[1]) if ':' in RUN else PEND;res=[];base=list(CFG['PATH'])
 seedx,_,_=solve(55.,None)
 for U in (.08,.18,.28):
  for F in (.10,.20,.30):
   for pitch in (-35.,-20.,-5.):
    CFG['PATH']=[k for k in base if k[0]<pk]+[(pk,U,F,0.,pitch)]+[k for k in base if k[0]>pk]
    pathCurve=PchipInterpolator([k[0] for k in CFG['PATH']],np.array([k[1:] for k in CFG['PATH']]),axis=0)
    x,W,diag=solve(pk,seedx)
    try:check(W);diag['guard']='PASS'
    except Exception as e:diag['guard']=str(e)[:90]
    diag.update(target=dict(U=U,F=F,pitch=pitch));res.append(diag)
    print('## grid',json.dumps({k:diag[k] for k in ['target','hand_U_cm','hand_F_cm','mace_pitch','goal_miss_mm','axis_miss_deg','elbow_width_cm','shoulder_width_cm','elbow_flex_deg','guard']}),flush=True)
 (OUT/f'grid_{int(pk)}.json').write_text(json.dumps(res,indent=1))
if RUN=='full':
 # Frame -> p: hold, wind-up, accelerating downswing through impact, decelerating
 # follow-through to PEND, then a smooth recovery to the guard and a short hold.
 # R23 recovery re-timed: the mace's lift happens in p 55-38, so the recovery slows there
 # (R23 v2 lifted 39 deg in 5 frames, faster than the hit).
 knots=[(0,0),(6,0),(44,38),(60,62),(72,PEND-6),(80,PEND),(98,72),(114,55),(130,38),(148,0),(160,0)]
 timing=PchipInterpolator([k[0] for k in knots],[k[1] for k in knots])
 RPEAK=80;down=[]
 keys={};weaponKeys={};rows=[];prev=None;previous=None
 for f in range(161):
  p=float(max(0.,timing(f)))
  # Every frame, including the recovery, is a fresh coupled solve continuing
  # from the previous frame (blending stored joint angles lost the left grip).
  # The recovery also aims for the way-down pose at the same p, so it lands
  # exactly on the approved starting guard and the attack loops without a pop.
  if f<=RPEAK:
   x,W,diag=solve(p,previous);previous=x
   if not down or p>down[-1][0]+1e-6:down.append((p,x.copy()))
  else:
   ps=np.array([c[0] for c in down]);k=int(np.clip(np.searchsorted(ps,p)-1,0,len(ps)-2));a=float(np.clip((p-ps[k])/(ps[k+1]-ps[k]),0,1));ref=down[k][1]*(1-a)+down[k+1][1]*a
   x,W,diag=solve(p,previous,ref,CFG['W_RETURN']);previous=x
  try:obs=check(W);prev=guard.structural(prev,1 if prev else None)
  except Exception as e:(OUT/'motion_rejected.json').write_text(json.dumps(dict(frame=f,p=p,reason=str(e),rows=rows),indent=1));raise
  rows.append(dict(frame=f,source_time=min(p,55.),p=p,values=x.tolist(),right_socket=sockets['r'].tolist(),diag=diag,arms=obs))
  for pb in rig.pose.bones:
   root=f'pose.bones["{pb.name}"]';store(keys,root+'.location',pb.location,f);store(keys,root+'.scale',pb.scale,f);prop='rotation_quaternion' if pb.rotation_mode=='QUATERNION' else 'rotation_euler';store(keys,root+'.'+prop,getattr(pb,prop),f)
  store(weaponKeys,'location',W.translation,f);store(weaponKeys,'rotation_quaternion',W.to_quaternion(),f);store(weaponKeys,'scale',W.to_scale(),f)
  if f%8==0:print('## R22 frame',f,json.dumps(diag),flush=True)
 action=ac.write_keys('Lord_R23_Straight_Centred_Strike',rig,keys);weapon.rotation_mode='QUATERNION';ac.write_keys('Lord_R23_Coupled_Mace',weapon,weaponKeys)
 sourceCape.hide_render=True;scene.frame_start=0;scene.frame_end=160;scene.render.fps=30;scene.frame_set(0);bpy.context.preferences.filepaths.save_version=0
 candidate=OUT/'Lord_R23_Strike_PRE_CLOTH.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
 (OUT/'authoring_report.json').write_text(json.dumps(dict(source=str(SRC),source_sha256=sha(SRC),candidate=str(candidate),candidate_sha256=sha(candidate),saved_action=action.name,cfg=CFG,knots=knots,samples=rows,status='R23 pre-cloth motion candidate; reopened audit, cloth and author review pending'),indent=2));print('## R23 action saved',flush=True)
