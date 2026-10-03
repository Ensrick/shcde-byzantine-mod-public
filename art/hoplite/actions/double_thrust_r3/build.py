"""Review candidate: two measured pokes and a quick overhead, native-clock pacing."""
import bpy,sys,json,math,hashlib,numpy as np
from pathlib import Path
from mathutils import Quaternion,Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent));sys.dont_write_bytecode=True
import b1_common as b1,b2_common as b2,b3_common
R2=HERE.parent/'single_thrust_r2'
# Reuse numerical utilities, not the previous generator or its choreography.
ns={'__file__':str(R2/'build.py')}
exec(compile((R2/'build.py').read_text().split('bpy.ops.wm.open_mainfile(filepath=str(BASE))')[0],str(R2/'build.py'),'exec'),ns)
mix,rows=ns['mix'],ns['rows']
BASE=R2/'out/hoplite_three_thrusts.blend'
ONLY_OVERHAND='--overhand-only' in sys.argv
bpy.ops.wm.open_mainfile(filepath=str(HERE/'out/hoplite_double_thrusts.blend') if ONLY_OVERHAND else str(BASE));ctx=b1.Ctx();ctx.detach()
if ONLY_OVERHAND:
 for a in list(bpy.data.actions):
  if a.name.startswith('Hoplite_Double_overhand_'):bpy.data.actions.remove(a)
ctx.turntable.animation_data_clear();ctx.turntable.rotation_euler.z=0
fingers={n:q.copy() for n,q in ctx.finger_pose.items()};scales={b.name:b.scale.copy() for b in ctx.rig.pose.bones}
def restore_scales():
 for n,s in scales.items():ctx.rig.pose.bones[n].scale=s
 bpy.context.view_layer.update()
def ease(t):return t*t*(3-2*t)
def pose_at(seq,t):
 i=min(len(seq)-2,int(t));return mix(seq[i],seq[i+1],t-i)
def readposes(kind,pitch):
 d=json.loads((R2/f'{kind}_{pitch}.json').read_text());a=next(iter(d['actions'].values()))
 return [ns['loadpose'](d,i) for i in range(len(a['frames']))]
def socket(p):
 restore_scales();b1.apply_pose(ctx,p)
 return ctx.rig.matrix_world@ctx.rig.pose.bones['hand_r'].matrix@b2.L(b2.PALM)
def path(seq,first,last):
 indices=list(range(first,last+(1 if last>first else -1),1 if last>first else -1));dist=[0];previous=None
 for index in indices:
  socket(seq[index]);pb=ctx.rig.pose.bones
  now={n:pb[n].matrix.to_quaternion() for n in ('upperarm_r','lowerarm_r','hand_r','upperarm_l','lowerarm_l','hand_l')}
  if previous:
   step=max(math.degrees(2*math.acos(min(1,abs(previous[n].normalized().dot(now[n].normalized()))))) for n in now)
   dist.append(dist[-1]+max(.01,step))
  previous=now
 return indices,np.array(dist)
def on_path(seq,p,u):
 indices,dist=p;v=ease(u)*dist[-1];i=min(len(indices)-2,int(np.searchsorted(dist,v,side='right')-1));i=max(0,i)
 return mix(seq[indices[i]],seq[indices[i+1]],(v-dist[i])/(dist[i+1]-dist[i]))
def save_action(name,poses):
 r=rows(poses);frames=[i/4 for i in range(len(poses))];keys={}
 for prop,seqs in r.items():
  for n,seq in seqs.items():
   for j in range(len(seq[0])):keys[(f'pose.bones["{n}"].{prop}',j)]=[v for t,q in zip(frames,seq) for v in (t,q[j])]
 a=b1.ac.write_keys(name,ctx.rig,keys);a.use_fake_user=True
 return {'frames':frames,**r}
report={}
for pitch in ('level','up','down'):
 for kind in ('low','high','overhand'):
  if ONLY_OVERHAND and kind!='overhand':continue
  source=readposes(kind,pitch);poses=[];ticks=21 if kind=='overhand' else 45
  # No guard dwell between pokes. Second chamber is a fuller, readable withdrawal.
  paths=[] if kind=='overhand' else [path(source,a,b) for a,b in [(0,30),(34,16),(16,30),(34,58)]]
  if kind=='overhand':
   residuals=[]
   for endpoint in (source[0],source[16],source[42]):
    socket(endpoint);pb=ctx.rig.pose.bones;straight=pb['lowerarm_r'].matrix.to_quaternion()@b2.arm_rest(ctx.rig,'r')['lo_to_hand']
    residuals.append(straight.inverted()@pb['hand_r'].matrix.to_quaternion())
   b1.apply_pose(ctx,source[0]);feet={s:(ctx.rig.matrix_world@ctx.rig.pose.bones['foot_'+s].head,ctx.rig.pose.bones['foot_'+s].matrix.to_quaternion()) for s in 'lr'}
  for i in range(ticks*4+1):
   t=i/4
   if kind!='overhand':
    if t<=9:p=on_path(source,paths[0],t/9)
    elif t<=10:p=mix(source[30],source[34],0)
    elif t<=23:p=on_path(source,paths[1],(t-10)/13)
    elif t<=30:p=on_path(source,paths[2],(t-23)/7)
    elif t<=31:p=mix(source[30],source[34],0)
    else:p=on_path(source,paths[3],(t-31)/14)
   else:
    # A compact raise then strike; omit the deliberate cock/regrip detour.
    a,b,u=(0,1,ease(t/5)) if t<=5 else (1,2,ease((t-5)/4)) if t<=9 else (2,0,ease((t-9)/12))
    endpoints=[source[0],source[16],source[42]];p=mix(endpoints[a],endpoints[b],u)
    restore_scales();b1.apply_pose(ctx,p)
    # Preserve the entire source arm branch and let the spear follow its palm.
    # Interpolate calibrated endpoint wrist residuals in the forearm frame;
    # independent weapon orientation cannot force an elbow-branch change.
    pb=ctx.rig.pose.bones;ha=pb['hand_r'];straight=pb['lowerarm_r'].matrix.to_quaternion()@b2.arm_rest(ctx.rig,'r')['lo_to_hand']
    q=straight@residuals[a].slerp(residuals[b],u)
    from mathutils import Matrix
    ha.matrix=Matrix.Translation(ha.head.copy())@q.to_matrix().to_4x4();restore_scales();p=b1.capture(ctx.rig)
    for s,(point,rot) in feet.items():
     b1.solve_leg(ctx,s,point,rot);drop=b1.CONTACT_Z-b1.sole_min(ctx,s)
     if abs(drop)>1e-7:b1.solve_leg(ctx,s,point+Vector((0,0,drop)),rot)
    restore_scales();p=b1.capture(ctx.rig)
   restore_scales();b1.apply_pose(ctx,p)
   poses.append(p)
  poses[-1]=mix(poses[0],poses[0],0)
  name=f'Hoplite_Double_{kind}_{pitch}_R3';a=save_action(name,poses)
  doc={'schema':'hoplite_b1_state/1','state':f'double_{kind}_{pitch}','rig':b1.RIG,'fps':40,'base':BASE.name,'finger_policy':'original source fingers unchanged/unkeyed',
   'meta':{'variant':kind,'pitch':pitch,'duration_seconds':ticks/40,'events_ticks':{'contacts':[9] if kind=='overhand' else [9,30],'loop':ticks},'status':'candidate/not installed'},'actions':{name:a}}
  (HERE/f'{kind}_{pitch}.json').write_text(json.dumps(doc,indent=1)+'\n');print('BUILT',kind,pitch,flush=True)
for n,q in fingers.items():ctx.rig.pose.bones[n].rotation_quaternion=q
restore_scales();ctx.scene.render.fps=40;ctx.scene.render.fps_base=1
(HERE/'out').mkdir(exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'out/hoplite_double_thrusts.blend'))
contract={'request':'Less stiff/sluggish attacks; longer double pokes plus quick overhead; remove raised elbow recovery pop',
 'baseline':str(BASE),'baseline_sha256':hashlib.sha256(BASE.read_bytes()).hexdigest(),
 'allowed':'Three candidate melee motion styles, nine aiming actions, dependent body motion. Preview only.',
 'protected':'Meshes/materials/source fingers/rest/scales/original actions; installed sprites/runtime/audio; every unrelated action.',
 'timing':'Proposed two native passes (21+45 updates) become double poke 45 + overhead 21. Two motifs retain native 132 updates / 3.3 seconds at 40Hz. Low/high alternate. No engine damage/delay changes.',
 'pending_runtime':'Requires continuous paired-pass playback and an extra exact-Hoplite overhead sound at motif tick54; not implemented or installed.',
 'references':'Preserved R2 and B3/B4 adaptation inputs beneath Quaternius CC0 UAL1 Punch_Cross / UAL2 OverhandThrow. Generic coordination, not exact spear motion capture.',
 'status':'Pending saved-file checks and author review before export/install'}
(HERE/'edit_contract.json').write_text(json.dumps(contract,indent=2)+'\n')
