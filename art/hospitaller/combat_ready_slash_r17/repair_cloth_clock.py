"""Key frozen playback against actual absolute timestamps, preserving raw cloth."""
import argparse
import shutil
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common_r17 import *

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
a.out.mkdir(parents=True,exist_ok=False)
r=json.loads(a.source.with_name('bake.json').read_text())
assert sha(a.source)==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
records=[]
for garment in r['garments']:
    keys=bpy.data.objects[garment['display']].data.shape_keys
    assert len(keys.animation_data.drivers)==1 and keys.animation_data.action is None
    keys.driver_remove('eval_time')
    times=[]
    for i in range(1,r['end']+1):
        time=keys.key_blocks[f'Native {i:04d}'].frame
        keys.eval_time=time
        keys.keyframe_insert(data_path='eval_time',frame=i)
        times.append(time)
    action=keys.animation_data.action
    action.name='Foot R17 | exact absolute '+garment['role']+' clock'
    action.use_fake_user=True
    bag=prior.ac.channelbag(action,keys.animation_data.action_slot)
    assert len(bag.fcurves)==1 and bag.fcurves[0].data_path=='eval_time'
    for key in bag.fcurves[0].keyframe_points:
        key.interpolation='LINEAR'
    records.append(dict(role=garment['role'],action=action.name,key_count=len(times),
        maximum_old_time_error=max(abs(time-i*10) for i,time in enumerate(times,1)),
        first=times[0],last=times[-1]))
frame(r['start'])
target=a.out/'inspection_frozen.blend'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
shutil.copy2(a.source.with_name('native_cloth.npz'),a.out/'native_cloth.npz')
assert sha(a.out/'native_cloth.npz')==r['raw_samples_sha256']
r.update(candidate=str(target),candidate_sha256=sha(target),
    frozen_time_clock=dict(kind='actual_absolute_timestamps',source_sha256=sha(a.source),
        tracks=records,raw_samples_unchanged=True,rebaked=False))
dump(a.out/'bake.json',r)
print('NATIVE ABSOLUTE CLOCK REPAIRED',sha(target),records,flush=True)
