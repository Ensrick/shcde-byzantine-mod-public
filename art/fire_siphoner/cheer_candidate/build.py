"""Append a two-hand salute pair; immutable model, original fingers and actions."""
import bpy, sys, json, hashlib, math
from pathlib import Path
from mathutils import Quaternion, Vector
HERE=Path(__file__).resolve().parent; OUT=HERE/'r1'
sys.path.insert(0,str(HERE.parent/'melee_candidate'))
from vertical_common import o,c,follow_body
import vertical_common as fitting
fine_source=fitting.solve_source.replace('sw=np.arange(-60,60.1,2.)','sw=np.arange(-60,60.1,.5)')
assert fine_source!=fitting.solve_source
ns=dict(c.__dict__);exec(fine_source,ns);c.Aim.solve=ns['solve']
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=Path(bpy.data.filepath);source_sha=sha(source)
assert source_sha=='725e08da67f562e730ff355bda119400cb63a5645080dee132db68be07b5d6e4'
data=json.loads((OUT/'body.json').read_text(encoding='utf-8'))
bodies=[{k:(Quaternion(q),Vector(l)) for k,(q,l) in p.items()} for p in data['poses']]
# frame, inclination added to current torso-following barrel, lift, forward,
# barrel roll, left palm roll/cant, right palm roll/cant. Sockets are immutable.
knots=[(1,0,0,0,0,8,0,0,-8),
       (11,-3,-.006,0,0,8,0,0,-8),
       (29,40,.025,.075,-27,18,16,46,-16),
       (41,45,.03,.08,-30,18,16,50,-16),
       (51,37,.02,.06,-24,18,16,42,-16),
       (61,42,.027,.074,-28,18,16,47,-16),
       (81,0,0,0,0,8,0,0,-8)]
def target(t):
 for left,right in zip(knots[:-1],knots[1:]):
  if left[0]<=t<=right[0]:
   u=(t-left[0])/(right[0]-left[0]);u=u*u*(3-2*u)
   return [a+(b-a)*u for a,b in zip(left[1:],right[1:])]
 raise ValueError(t)
poses=[];mounts=[];rows=[];times=list(range(1,82))
for t in times:
 b=bodies[t-1];follow_body(b);pitch,lift,fwd,roll,lr,lc,rr,rc=target(t)
 o.hand_rolls={'l':[lr],'r':[rr]};o.hand_cants={'l':[lc],'r':[rc]}
 pose,r=o.solve(o.pitch0+pitch,lift,fwd,body=b,free_rear=True,barrel_roll=roll)
 assert pose is not None,(t,r)
 assert max(x['grip_error_mm'] for x in r['grips'].values())<.01 and not any(r['contacts'].values()),(t,r)
 poses.append(pose);mounts.append(o.prop.matrix_basis.copy());rows.append({'frame':t,'target':target(t),**r})
 if t%10==1:print('FIT CHEER',t,'ELEVATION',r['actual_elevation'],flush=True)
poses[-1]={k:(q.copy(),l.copy()) for k,(q,l) in poses[0].items()};mounts[-1]=mounts[0].copy()
name='FS_Victory_Cheer_R1';a=c.b1.write_action(o.ctx,name,times,poses);keys={}
for n,q in o.ctx.finger_pose.items():
 for i in range(4):keys[(f'pose.bones["{n}"].rotation_quaternion',i)]=[v for t in times for v in (t,q[i])]
c.ac.replace_keys(a,keys);keys={};prev=None
for t,m in zip(times,mounts):
 loc,q,s=m.decompose()
 if prev is not None and prev.dot(q)<0:q.negate()
 prev=q.copy()
 for field,vs in [('location',loc),('rotation_quaternion',q),('scale',s)]:
  for i,v in enumerate(vs):keys.setdefault((field,i),[]).extend([t,float(v)])
pa=c.ac.write_keys(name+'_Prop',o.prop,keys);a.use_fake_user=pa.use_fake_user=True
for action in (a,pa):
 for fc in c.ac.channelbag(action).fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
c.ac.play(o.rig,a);c.ac.play(o.prop,pa);o.scene.frame_set(1)
o.scene.frame_start=1;o.scene.frame_end=81;o.scene.render.fps=200;o.scene.render.fps_base=7.
candidate=OUT/'fire_siphoner_cheer_r1.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
r={'source':str(source),'source_sha256':source_sha,'candidate':str(candidate),'candidate_sha256':sha(candidate),'builder_sha256':sha(__file__),'prepare_sha256':sha(HERE/'prepare.py'),'body_json_sha256':sha(OUT/'body.json'),'helper_sha256':sha(HERE.parent/'melee_candidate/vertical_common.py'),'actions':{'cheer':{'body':a.name,'prop':pa.name,'range':[1,81],'seconds_preview':data['seconds'],'fps_preview':80/data['seconds'],'donor':{k:data[k] for k in ('library','clip','source_range','license','weights')},'target_knots':knots}},'samples':rows,'status':'Author review pending; no sprites or installation.','scope':'New cheer action pair only. Existing model, original fingers and all prior actions protected.'}
(OUT/'receipt.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
assert sha(source)==source_sha
print('CHEER SAVED',candidate,flush=True)
