"""Append a separate inspected-weapon fidget, preserving all existing art/actions."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Quaternion,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from motion import o,c,solve
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=Path(bpy.data.filepath);source_sha=sha(source)
assert source_sha=='34fad2b22dc257acbe1726eed88f9584fb25b3d104198cad0ee1a4e168b5e48d'
data=json.loads((HERE/'body.json').read_text(encoding='utf-8'))
bodies=[{k:(Quaternion(q),Vector(l)) for k,(q,l) in p.items()} for p in data['poses']]
poses,mounts,rows=[],[],[]
times=list(range(1,122))
for t,b in zip(times,bodies):
    pose,r=solve(t,b,continuous_grip=True)
    assert pose is not None,(t,r)
    assert not any(r['contacts'].values()),(t,r)
    assert max(x['grip_error_mm'] for x in r['grips'].values())<.01,(t,r)
    assert all(r[s]['wrist_deg']<=8. for s in 'lr'),(t,r)
    assert -16.<r['actual_elevation']<0.,(t,r)
    poses.append(pose);mounts.append(o.prop.matrix_basis.copy());rows.append(r)
    if t%10==1:print('INSPECTION FIT',t,'look',r['gaze_turn_deg'],flush=True)
poses[-1]={k:(q.copy(),l.copy()) for k,(q,l) in poses[0].items()}
mounts[-1]=mounts[0].copy()
name='FS_Weapon_Inspection_Idle_R1'
a=c.b1.write_action(o.ctx,name,times,poses);keys={}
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
o.scene.frame_start,o.scene.frame_end,o.scene.render.fps=1,121,20
candidate=HERE/'fire_siphoner_weapon_inspection_r1.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
pair={'body':a.name,'prop':pa.name,'range':[1,121],'seconds_preview':6.,'fps_preview':20.,
      'donor':{k:data[k] for k in ('library','clip','license','body_action','source_range')},
      'target':{'lift_m':.025,'pitch_delta_deg':4.,'barrel_roll_deg':4.,'gaze_turn_max_deg':35.},
      'phases':{'gaze':[13,41,75,105],'weapon':[25,49,69,97]}}
r={'source':str(source),'source_sha256':source_sha,'candidate':str(candidate),
   'candidate_sha256':sha(candidate),'builder_sha256':sha(__file__),
   'prepare_sha256':sha(HERE/'prepare.py'),'body_json_sha256':sha(HERE/'body.json'),
   'helper_sha256':sha(HERE.parent/'downward_r2/hold_common.py'),
   'motion_sha256':sha(HERE/'motion.py'),'actions':{'inspection':pair},'samples':{'inspection':rows},
   'status':'Author review pending; no export/installation.',
   'scope':'One separate inspection idle pair. Original model, fingers and 351 existing actions protected.'}
(HERE/'receipt.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
assert sha(source)==source_sha
print('INSPECTION IDLE SAVED',candidate,flush=True)
