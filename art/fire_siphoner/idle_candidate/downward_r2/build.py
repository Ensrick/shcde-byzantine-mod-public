"""Add one downward relaxed-idle pair; all existing model and actions are protected."""
import bpy, sys, json, hashlib
from pathlib import Path
from mathutils import Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from hold_common import o,c,follow_body

sha = lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source = Path(bpy.data.filepath)
source_sha = sha(source)
assert source_sha == '1aa7c19d3dd03a09e3e29261ffd833deb9b541cf4865937a44bb0459eefc1724'
data = json.loads((HERE/'body.json').read_text(encoding='utf-8'))
bodies = [{k:(Quaternion(q),Vector(l)) for k,(q,l) in p.items()} for p in data['poses']]
poses,mounts,rows = [],[],[]
times = list(range(1,82))
# Freeze the visually reviewed grip palette to avoid switching hand orientations.
o.hand_rolls = {'l':[-32.], 'r':[0.]}
o.hand_cants = {'l':[-16.], 'r':[0.]}
for t,b in zip(times,bodies):
    follow_body(b)
    pose,r = o.solve(o.pitch0,0.,0.,body=b,free_rear=True)
    assert pose is not None,(t,r)
    assert max(x['grip_error_mm'] for x in r['grips'].values()) < .01,(t,r)
    assert not any(r['contacts'].values()),(t,r)
    assert r['actual_elevation'] < -8.,(t,r)
    assert all(r[s]['wrist_deg']<=8. for s in 'lr'),(t,r)
    poses.append(pose)
    mounts.append(o.prop.matrix_basis.copy())
    rows.append({'frame':t,**r})
    if t%10==1:print('DOWNWARD FIT',t,'elevation',r['actual_elevation'],flush=True)
poses[-1] = {k:(q.copy(),l.copy()) for k,(q,l) in poses[0].items()}
mounts[-1] = mounts[0].copy()
name = 'FS_Relaxed_Idle_Downward_R2'
a = c.b1.write_action(o.ctx,name,times,poses)
keys = {}
for n,q in o.ctx.finger_pose.items():
    for i in range(4):
        keys[(f'pose.bones["{n}"].rotation_quaternion',i)] = [v for t in times for v in (t,q[i])]
c.ac.replace_keys(a,keys)
keys,prev = {},None
for t,m in zip(times,mounts):
    loc,q,s = m.decompose()
    if prev is not None and prev.dot(q)<0:q.negate()
    prev=q.copy()
    for field,vs in [('location',loc),('rotation_quaternion',q),('scale',s)]:
        for i,v in enumerate(vs):keys.setdefault((field,i),[]).extend([t,float(v)])
pa = c.ac.write_keys(name+'_Prop',o.prop,keys)
a.use_fake_user = pa.use_fake_user = True
for action in (a,pa):
    for fc in c.ac.channelbag(action).fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
pair = {'body':a.name,'prop':pa.name,'range':[1,81],'seconds_preview':5.,'fps_preview':16.,
        'donor':{k:data[k] for k in ('library','clip','source_range','license','weights')},
        'posture':data['posture'],'target':{'muzzle_elevation_max_deg':-8.,
                   'source_world_elevation_deg':-12.,'left_roll':-32.,'left_cant':-16.}}
c.ac.play(o.rig,a)
c.ac.play(o.prop,pa)
o.scene.frame_set(1)
o.scene.frame_start,o.scene.frame_end,o.scene.render.fps = 1,81,16
candidate = HERE/'fire_siphoner_relaxed_downward_r2.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
r = {'source':str(source),'source_sha256':source_sha,'candidate':str(candidate),
     'candidate_sha256':sha(candidate),'builder_sha256':sha(__file__),
     'prepare_sha256':sha(HERE/'prepare.py'),'body_json_sha256':sha(HERE/'body.json'),
     'helper_sha256':sha(HERE/'hold_common.py'),'actions':{'relaxed':pair},
     'samples':{'relaxed':rows},'status':'Author preview review pending; no export or installation.',
     'scope':'Downward relaxed idle only; cleaned model, original fingers and all 349 prior actions protected.'}
(HERE/'receipt.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
assert sha(source)==source_sha
print('DOWNWARD IDLE SAVED',candidate,flush=True)
