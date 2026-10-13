"""Freeze unchanged native samples with exact relative playback weights."""
import argparse
import copy
import json
import shutil
import sys
from pathlib import Path

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import sha,dump,prior

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
r=json.loads(a.source.with_name('bake.json').read_text())
assert sha(a.source)==r['candidate_sha256']
raw_path=a.source.with_name('native_cloth.npz')
assert sha(raw_path)==r['raw_samples_sha256']
raw=np.load(raw_path)['mantle']
a.out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
obj=bpy.data.objects['R23 | frozen native mantle']
data=obj.data.shape_keys
assert not data.use_relative and not data.animation_data.drivers
assert len(data.key_blocks)==len(raw)+1
for index,key in enumerate(data.key_blocks[1:]):
    coords=np.empty(raw[index].size,dtype=np.float32)
    key.data.foreach_get('co',coords)
    assert np.array_equal(coords.reshape(raw[index].shape),raw[index])
old_action=data.animation_data.action
data.animation_data_clear()
data.use_relative=True
for i,key in enumerate(data.key_blocks[1:],1):
    key.relative_key=data.key_blocks[0]
    for phase,value in ((i-1,0.),(i,1.),(i+1,0.)):
        key.value=value
        key.keyframe_insert(data_path='value',frame=phase)
action=data.animation_data.action
action.name='Foot R24 | exact native mantle sample weights'
action.use_fake_user=True
for curve in prior.ac.channelbag(action,data.animation_data.action_slot).fcurves:
    curve.extrapolation='CONSTANT'
    for key in curve.keyframe_points:
        key.interpolation='LINEAR'
old_action.use_fake_user=True
shutil.copy2(raw_path,a.out/'native_cloth.npz')
for name in ('warmup_check.json','settings_native.json'):
    path=a.source.with_name(name)
    if path.exists():
        shutil.copy2(path,a.out/name)
r=copy.deepcopy(r)
r['native_sample_clock']=dict(representation='relative linear one-hot samples',
    original_absolute_candidate=str(a.source),original_absolute_sha256=sha(a.source),
    native_stage=str(a.source.with_name('inspection_native.blend')),
    native_stage_sha256=sha(a.source.with_name('inspection_native.blend')),
    stored_native_coordinates_unchanged=True,serialization_only=True,
    script_sha256=sha(Path(__file__)),original_clock_action=old_action.name,
    action=action.name,postprojection=False,postfilter=False)
target=a.out/'inspection_frozen.blend'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
r['candidate_sha256']=sha(target)
dump(a.out/'bake.json',r)
print('R24 EXACT NATIVE SAMPLE SERIALIZATION',r['candidate_sha256'],flush=True)
