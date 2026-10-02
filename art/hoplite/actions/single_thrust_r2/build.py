"""Three deliberate single thrusts; deeper chambers, source look and fingers protected."""
import bpy,sys,json,math,hashlib,numpy as np
from pathlib import Path
from mathutils import Quaternion,Vector
HERE=Path(__file__).resolve().parent;HOP=HERE.parents[1];ROOT=HOP.parents[1]
sys.path.insert(0,str(HERE.parent));sys.dont_write_bytecode=True
import b1_common as b1,b2_common as b2,b3_common
BASE=HOP/'buckle_metal_candidate/hoplite_buckle_metal.blend'
VARIANTS={'low':'Low underarm thrust, deeper pullback','high':'Higher single thrust, lifted chamber','overhand':'Single overhand stab, drawn behind shoulder'}
PROBE='--probe' in sys.argv
ONLY_OVERHAND='--overhand-only' in sys.argv
ONLY_LOW_DOWN='--low-down-only' in sys.argv
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,d):p.write_text(json.dumps(d,indent=1)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def loadpose(d,i):
 a=next(iter(d['actions'].values()))
 return {n:(Quaternion(a['rotation_quaternion'][n][i]).normalized(),Vector(a['location'][n][i]) if n in a['location'] else Vector()) for n in b1.BODY}
def mix(a,b,t):return {n:(a[n][0].slerp(b[n][0],t).normalized(),a[n][1].lerp(b[n][1],t)) for n in a}
def ease(t):t=max(0,min(1,t));return t*t*t*(10-15*t+6*t*t)
def rows(poses):
 # Sign compatibility without mathutils.make_compatible's accumulated norm drift.
 rot={}
 for n in b1.BODY:
  qs=[];prev=None
  for p in poses:
   q=p[n][0].normalized()
   if prev and q.dot(prev)<0:q.negate()
   qs.append([round(v,8) for v in q]);prev=q
  qs[-1]=qs[0][:];rot[n]=qs
 return {'rotation_quaternion':rot,'location':{n:[[round(v,8) for v in p[n][1]] for p in poses] for n in b1.MOVE}}
def action(ctx,name,poses):
 r=rows(poses);keys={}
 for prop,seqs in r.items():
  for n,seq in seqs.items():
   for j in range(len(seq[0])):keys[(f'pose.bones["{n}"].{prop}',j)]=[v for i,q in enumerate(seq) for v in (i,q[j])]
 a=b1.ac.write_keys(name,ctx.rig,keys);a.use_fake_user=True;return r
bpy.ops.wm.open_mainfile(filepath=str(BASE));ctx=b1.Ctx();fingers={n:q.copy() for n,q in ctx.finger_pose.items()};scales={b.name:b.scale.copy() for b in ctx.rig.pose.bones}
if ONLY_OVERHAND or ONLY_LOW_DOWN:
 bpy.ops.wm.open_mainfile(filepath=str(HERE/'out/hoplite_three_thrusts.blend'));ctx=b1.Ctx();ctx.detach()
 for n in [a.name for a in bpy.data.actions if (ONLY_OVERHAND and a.name.startswith('Hoplite_Thrust_overhand_')) or (ONLY_LOW_DOWN and a.name=='Hoplite_Thrust_low_down_R2')]:bpy.data.actions.remove(bpy.data.actions[n])
b2.attach_spear_to_palm(ctx);ctx.finger_pose=fingers;ctx.turntable.animation_data_clear();ctx.turntable.rotation_euler.z=0
def restore_scales():
 for n,s in scales.items():ctx.rig.pose.bones[n].scale=s
 bpy.context.view_layer.update()
def moved_arm(pose,delta,pole_override=None,ground_clearance=None):
 """Existing palm orientation, translated grip; prefer the original complete arm branch."""
 restore_scales();b1.apply_pose(ctx,pose);rig=ctx.rig
 refs={n:rig.pose.bones[n].matrix.to_quaternion() for n in ('upperarm_r','lowerarm_r')}
 socket=rig.matrix_world@rig.pose.bones['hand_r'].matrix@b2.L(b2.PALM)
 shoulder=rig.matrix_world@rig.pose.bones['upperarm_r'].head;wrist=rig.matrix_world@rig.pose.bones['hand_r'].head
 elbow=rig.matrix_world@rig.pose.bones['lowerarm_r'].head;pole=(elbow-(shoulder+wrist)/2).normalized()
 if pole_override is not None:pole=Vector(pole_override).normalized()
 # Allow pronation around the shaft while retaining its line and the existing palm mount.
 # Hard wrist/reach gates precede nearest whole-arm branch ranking.
 axes,devs,_=b2.axis_window(socket.to_3x3().col[2],pitch=(-28,28),yaw=(-4,4),step=4)
 rolls=np.arange(-180,180,10);rots=b2.shaft_frames(axes,rolls).reshape(-1,3,3)
 rest=b2.arm_rest(rig,'r');inv=rig.matrix_world.inverted();ir=b2._np(inv.to_3x3());it=np.array(inv.translation);pr,pt=b2._socket_np('r')
 handrot=ir@rots@pr.T;wristpos=(np.array(socket.translation+Vector(delta))-(rots@pr.T@pt))@ir.T+it
 c=b2.arm_candidates(rest,np.array(rig.pose.bones['upperarm_r'].head),wristpos,handrot,np.array((inv.to_3x3()@pole).normalized()),b2.torso_frame(ctx),range(-180,180,5),100,mats=True)
 cost=b2.arm_cost(c,pole_weight=.02,limit=7.5)+np.repeat(2*devs,len(rolls))[:,None]
 for n,k in [('upperarm_r','r_up'),('lowerarm_r','r_lo')]:
  rel=b2._np(refs[n].to_matrix()).T@c[k];angle=np.degrees(np.arccos(np.clip((np.trace(rel,axis1=-2,axis2=-1)-1)/2,-1,1)))
  cost+=.07*angle
 valid=(c['wrist_deg']<=7.5)&(c['short']<=.001)&(c['bend']>=18)&(c['bend']<150)&(np.abs(c['swivel'])<=85)
 if ground_clearance is not None:
  # Actual spear vertices in the palm socket frame, including the blade width.
  relative=socket.to_quaternion().to_matrix().transposed()
  spear=ctx.props[b2.SPEAR]
  verts=np.array([relative@(spear.matrix_world@v.co-socket.translation) for v in spear.data.vertices])
  minimum_z=(rots[:,2,:]@verts.T).min(axis=1)+(socket.translation+Vector(delta)).z
  valid&=(minimum_z>=b1.GROUND_Z+ground_clearance)[:,None]
 assert valid.any(),('No reachable straight-wrist chamber',float(c['wrist_deg'].min()))
 cost=np.where(valid,cost,np.inf);i,j=np.unravel_index(int(np.argmin(cost)),cost.shape)
 v={k:a[i,j] for k,a in c.items()};v.update(hand_rot=handrot[i],wrist=wristpos[i])
 b2.apply_arm(ctx,'r',v);restore_scales();p=b1.capture(rig)
 assert b2.wrist_bend(ctx)<=8.0,'Applied wrist differs from prediction'
 return p,{'wrist_swing_deg':b2.wrist_bend(ctx),'grip_miss_mm':((rig.matrix_world@rig.pose.bones['hand_r'].matrix@b2.L(b2.PALM)).translation-(socket.translation+Vector(delta))).length*1000,
  'elbow_bend_deg':float(v['bend']),'swivel_deg':float(v['swivel']),'axis_adjustment_deg':float(devs[i//len(rolls)]),'delta_world_m':list(delta)}
def arm_to_line(point,axis,previous):
 """World shaft target and complete-arm continuity, avoiding local-channel sweep artifacts."""
 rig=ctx.rig;rest=b2.arm_rest(rig,'r');inv=rig.matrix_world.inverted();ir=b2._np(inv.to_3x3());it=np.array(inv.translation);pr,pt=b2._socket_np('r')
 axes,devs,_=b2.axis_window(axis,pitch=(-8,8),yaw=(-4,4),step=4);rolls=np.arange(-180,180,10);rots=b2.shaft_frames(axes,rolls).reshape(-1,3,3)
 handrot=ir@rots@pr.T;wrists=(np.array(point)-(rots@pr.T@pt))@ir.T+it
 c=b2.arm_candidates(rest,np.array(rig.pose.bones['upperarm_r'].head),wrists,handrot,np.array((inv.to_3x3()@Vector((-1,0,-.15))).normalized()),b2.torso_frame(ctx),range(-180,180,5),100,mats=True)
 cost=b2.arm_cost(c,pole_weight=.02,limit=7.5)+np.repeat(2*devs,len(rolls))[:,None]
 valid=(c['wrist_deg']<=7.5)&(c['short']<=.001)&(c['bend']>=18)&(c['bend']<150)
 for n,k in [('upperarm_r','r_up'),('lowerarm_r','r_lo')]:
  rel=b2._np(previous[n].to_matrix()).T@c[k];angle=np.degrees(np.arccos(np.clip((np.trace(rel,axis1=-2,axis2=-1)-1)/2,-1,1)))
  cost+=.5*angle;valid&=angle<=24
 rel=b2._np(previous['hand_r'].to_matrix()).T@handrot;hand_step=np.degrees(np.arccos(np.clip((np.trace(rel,axis1=-2,axis2=-1)-1)/2,-1,1)))
 cost+=.3*hand_step[:,None];valid&=hand_step[:,None]<=32
 assert valid.any(),('No continuous straight-wrist arm',list(point),list(axis))
 cost=np.where(valid,cost,np.inf);i,j=np.unravel_index(int(np.argmin(cost)),cost.shape);v={k:a[i,j] for k,a in c.items()};v.update(hand_rot=handrot[i],wrist=wrists[i])
 b2.apply_arm(ctx,'r',v);restore_scales();assert b2.wrist_bend(ctx)<=8
 return {n:rig.pose.bones[n].matrix.to_quaternion() for n in ('upperarm_r','lowerarm_r','hand_r')}
def curve(a,t,kind):
 if kind=='overhand':
  if t<=16:return mix(a[1],a[6],ease(t/16))
  if t<=26:return mix(a[6],a[7],ease((t-16)/10))
  if t<=42:return mix(a[7],a[8],ease((t-26)/16))
  if t<=46:return mix(a[8],a[8],0)
  if t<=68:return mix(a[8],a[6],ease((t-46)/22))
  if t<=82:return mix(a[6],a[1],ease((t-68)/14))
  return mix(a[1],a[1],0)
 if t<=16:return mix(a[1],a[2],ease(t/16))
 if t<=30:
  u=2*ease((t-16)/14);return mix(a[2],a[3],u) if u<=1 else mix(a[3],a[4],u-1)
 if t<=34:return mix(a[4],a[4],0)
 if t<=58:
  u=2*ease((t-34)/24);return mix(a[4],a[3],u) if u<=1 else mix(a[3],a[1],u-1)
 return mix(a[1],a[1],0)
out=HERE/'out';out.mkdir(exist_ok=True);inputs={BASE.relative_to(ROOT).as_posix():sha(BASE)};report=read(HERE/'build.json') if ONLY_OVERHAND or ONLY_LOW_DOWN else {}
for pitch,state in [('level','melee'),('up','melee_up'),('down','melee_down')]:
 p3=HERE.parent/'b3'/f'{state}.json';p4=HERE.parent/'b4_melee'/f'{state}.json';r1=HERE.parent/'single_thrust_r1'/f'{state}.json'
 d3,d4=read(p3),read(p4);original={i:loadpose(d3,i-1) for i in range(1,9)};original[4]=loadpose(d4,3)
 for p in (p3,p4,r1):inputs[p.relative_to(ROOT).as_posix()]=sha(p)
 body_cache=None
 for kind in VARIANTS:
  if ONLY_OVERHAND and kind!='overhand':continue
  if ONLY_LOW_DOWN and (kind!='low' or pitch!='down'):continue
  anchors={k:mix(v,v,0) for k,v in original.items()};anchor_report={}
  if kind=='low':anchors[2],anchor_report[2]=moved_arm(anchors[2],(-.04 if pitch=='down' else 0,.14,.09 if pitch=='down' else .06),ground_clearance=.012 if pitch=='down' else None)
  elif kind=='high':
   for k,delta in {2:(-.025,.13,.17),3:(-.02,.035,.10),4:(-.02,.075,.13)}.items():anchors[k],anchor_report[k]=moved_arm(anchors[k],delta)
  else:
   anchors[6],anchor_report[6]=moved_arm(anchors[6],(-.045,-.015,0),pole_override=(-1,0,-.15))
   anchors[7],anchor_report[7]=moved_arm(anchors[7],(0,.085,0))
   anchors[8],anchor_report[8]=moved_arm(anchors[8],(0,-.065,0))
  if PROBE:
   report[f'{kind}_{pitch}']={'anchor_adjustments':anchor_report};print('PROBE',kind,pitch,anchor_report,flush=True);continue
  restore_scales();b1.apply_pose(ctx,anchors[1]);feet={s:(ctx.rig.matrix_world@ctx.rig.pose.bones['foot_'+s].head,ctx.rig.pose.bones['foot_'+s].matrix.to_quaternion()) for s in 'lr'}
  sockets={}
  if kind=='overhand':
   for k in (1,6,7,8):
    b1.apply_pose(ctx,anchors[k]);sockets[k]=ctx.rig.matrix_world@ctx.rig.pose.bones['hand_r'].matrix@b2.L(b2.PALM)
  poses=[]
  ticks=86 if kind=='overhand' else 66
  for t in range(ticks+1):
   if kind=='overhand' and t>42:
    if t<=46:poses.append(mix(poses[42],poses[42],0))
    elif t>=82:poses.append(mix(poses[0],poses[0],0))
    else:
     v=42*(82-t)/36;i=int(v);poses.append(mix(poses[i],poses[min(42,i+1)],v-i))
    continue
   raw=curve(anchors,t,kind)
   if kind=='high':
    poses.append({n:raw[n] if b1.REGION[n]=='arm_r' else body_cache[t][n] for n in b1.BODY});continue
   restore_scales();b1.apply_pose(ctx,raw)
   for s,(point,rot) in feet.items():
    b1.solve_leg(ctx,s,point,rot);drop=b1.CONTACT_Z-b1.sole_min(ctx,s)
    if abs(drop)>1e-7:b1.solve_leg(ctx,s,point+Vector((0,0,drop)),rot)
   restore_scales()
   if kind=='overhand':
    if t==0:previous={n:ctx.rig.pose.bones[n].matrix.to_quaternion() for n in ('upperarm_r','lowerarm_r','hand_r')}
    else:
     i,j,u=(1,6,ease(t/16)) if t<=16 else (6,7,ease((t-16)/10)) if t<=26 else (7,8,ease((t-26)/16))
     point=sockets[i].translation.lerp(sockets[j].translation,u);q=sockets[i].to_quaternion().slerp(sockets[j].to_quaternion(),u)
     previous=arm_to_line(point,q@Vector((0,0,1)),previous)
   poses.append(b1.capture(ctx.rig))
  poses[-1]=mix(poses[0],poses[0],0);name=f'Hoplite_Thrust_{kind}_{pitch}_R2';r=action(ctx,name,poses)
  if kind=='low':body_cache=poses
  doc={'schema':'hoplite_b1_state/1','state':f'thrust_{kind}_{pitch}','rig':b1.RIG,'fps':40,'base':BASE.name,'finger_policy':'original base fingers unchanged/unkeyed',
   'meta':{'variant':kind,'description':VARIANTS[kind],'pitch':pitch,'duration_seconds':ticks/40,'events_ticks':{'chamber':26 if kind=='overhand' else 16,'extension':42 if kind=='overhand' else 30,'release':46 if kind=='overhand' else 34,'loop':ticks},'status':'candidate/not installed'},
   'actions':{name:{'frames':list(range(ticks+1)),**r}}}
  write(HERE/f'{kind}_{pitch}.json',doc);report[f'{kind}_{pitch}']={'anchor_adjustments':anchor_report,'source_guard_ankles':{s:list(p[0]) for s,p in feet.items()}}
  print('BUILT',kind,pitch,anchor_report,flush=True)
if PROBE:
 write(HERE/'anchor_probe.json',report);print('All nine anchor sets feasible');raise SystemExit(0)
for n,q in fingers.items():ctx.rig.pose.bones[n].rotation_quaternion=q
restore_scales();ctx.scene.render.fps=40;ctx.scene.render.fps_base=1
bpy.ops.wm.save_as_mainfile(filepath=str(out/'hoplite_three_thrusts.blend'))
write(HERE/'build.json',report)
write(HERE/'edit_contract.json',{'request':'Pull back more before striking; THREE attack animations total','allowed':'three single-thrust motion variants, right arm chamber/extension, dependent torso/legs and weapon movement; level/up/down aiming',
 'protected':'source look/geometry/materials/fingers/rest skeleton/scales and existing actions; all installed art, runtime, audio, climbing and deaths',
 'inputs':inputs,'human_reference':'Quaternius CC0 UAL1 Punch_Cross and UAL2 OverhandThrow beneath original anchors. Generic coordination references, not exact spear capture. B3/B4/R1 are immutable adaptation/preservation inputs, not quality certificates.',
 'status':'nine candidate actions; human review required before export/install','native_timing_route':'unimplemented; three variants and hit sound synchronization must be routed after art approval, preserving native damage cadence'})
