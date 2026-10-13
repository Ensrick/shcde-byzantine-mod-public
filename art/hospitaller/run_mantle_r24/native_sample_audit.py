"""Read-only geometry check of the new frozen mantle's sample playback."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import frame,sha,dump

source=Path(sys.argv[sys.argv.index('--source')+1])
out=Path(sys.argv[sys.argv.index('--out')+1])
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
obj=bpy.data.objects['R23 | frozen native mantle']
obj.hide_viewport=False
obj.hide_set(False)
for mod in obj.modifiers:
    assert mod.type not in ('CLOTH','COLLISION')
    mod.show_viewport=False
raw=np.load(source.with_name('native_cloth.npz'))['mantle']
rows=[]
for phase in np.arange(1,241.001,.5):
    frame(float(phase))
    if obj.data.shape_keys.use_relative:
        lower=int(phase)
        active={index:key.value for index,key in enumerate(obj.data.shape_keys.key_blocks) if index and key.value!=0}
        assert active==({lower:1.} if phase==lower else {lower:.5,lower+1:.5})
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=ev.to_mesh()
    actual=np.empty(len(mesh.vertices)*3,dtype=np.float32)
    mesh.vertices.foreach_get('co',actual)
    ev.to_mesh_clear()
    lower=int(phase)-1
    expected=raw[lower] if phase==int(phase) else (raw[lower]+raw[lower+1])*.5
    rows.append(dict(frame=float(phase),maximum_raw_playback_error=float(np.abs(actual.reshape(-1,3)-expected).max())))
report=dict(source_sha256=sha(source),rows=rows,
    clock_representation='relative linear one-hot samples' if obj.data.shape_keys.use_relative else 'original absolute key clock',
    maximum_raw_playback_error=max(x['maximum_raw_playback_error'] for x in rows),
    pass_raw_geometry=max(x['maximum_raw_playback_error'] for x in rows)<2e-6,
    displacement_guard=2e-6,scope='New mantle only, local native raw sample interpolation; display thickness disabled in disposable audit session.')
dump(out,report)
print({k:v for k,v in report.items() if k!='rows'},flush=True)
assert report['pass_raw_geometry'],report['maximum_raw_playback_error']
