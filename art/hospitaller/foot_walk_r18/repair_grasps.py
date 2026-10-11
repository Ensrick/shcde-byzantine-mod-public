"""Copy the failed action and restore exact source forearm/finger key values."""
import argparse
import copy
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'combat_ready_slash_r17'))
from common_r17 import *
AUTHORED={P+n for n in MAP if n not in ('RightHand','LeftHand','RightForeArm','LeftForeArm')}

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
r=json.loads(a.source.with_name('build.json').read_text())
assert sha(a.source)==r['candidate_sha256']
a.out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
rig=bpy.data.objects['Templar']
old=rig.animation_data.action
old.use_fake_user=True
action=old.copy()
action.name='Foot R18 | exact protected grips | walk review cycles'
prior.ac.play(rig,action)
fixed={n for n in r['source_pose'] if n not in AUTHORED}
bag=prior.ac.channelbag(action,rig.animation_data.action_slot)
changed=[]
for curve in bag.fcurves:
    for n in fixed:
        if curve.data_path==f'pose.bones["{n}"].rotation_quaternion':
            expected=r['source_pose'][n]['rotation'][curve.array_index]
            delta=max(abs(k.co.y-expected) for k in curve.keyframe_points)
            for key in curve.keyframe_points:
                key.co.y=key.handle_left.y=key.handle_right.y=expected
                key.interpolation='CONSTANT'
            if delta:
                changed.append(dict(bone=n,component=curve.array_index,maximum_delta=delta))
            break
for f in np.arange(r['start'],r['end']+.01,.5):
    frame(float(f))
    for n in fixed:
        assert list(rig.pose.bones[n].rotation_quaternion)==r['source_pose'][n]['rotation'], (f,n)
target=a.out/'inspection_precloth.blend'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
new=copy.deepcopy(r)
new.update(candidate=str(target),candidate_sha256=sha(target),action=action.name,
    fixed_grip_repair=dict(source_sha256=sha(a.source),old_action=old.name,changed=changed,
        sampled_fixed_poses=241,old_action_preserved=True,scope='Protected quaternion values only; no authored body path change.'))
dump(a.out/'build.json',new)
print('EXACT SOURCE GRASPS RESTORED',changed,sha(target),flush=True)
