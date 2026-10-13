"""Read-only welded/capped source topology and posed alias equality preflight."""
import argparse
import sys
from pathlib import Path

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import fit,frame,sha,dump
from surface_body import topology,alias_error

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--close-remaining',action='store_true')
p.add_argument('--outward',action='store_true')
p.add_argument('--fan-caps',action='store_true')
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
body=bpy.data.objects['Foot R1 | body']
body.hide_viewport=False
body.hide_set(False)
frame(1)
points=fit.evaluated(body)[0]
assert len(points)==len(body.data.vertices)
try:
    info=topology(body,points,a.close_remaining,a.outward,a.fan_caps)
except AssertionError as exc:
    dump(a.out.with_name(a.out.stem+'_failed.json'),dict(source_sha256=sha(a.source),
        stage='Native source topology closure preflight',facts=exc.args,
        close_remaining=a.close_remaining,outward=a.outward,fan_caps=a.fan_caps))
    raise
maximum=0.
for phase in np.arange(1,241.001,.5):
    frame(float(phase))
    maximum=max(maximum,alias_error([list(v) for v in fit.evaluated(body)[0]],info))
assert maximum<2e-6,maximum
info.update(source_sha256=sha(a.source),source='Foot R1 | body',
    half_frame_alias_checks=481,maximum_alias_world_error=maximum,
    geometric_scope='Original actual skin faces with exactly coincident coordinate/weight/shape aliases and boundary caps; no convexification or rendered geometry edit.')
dump(a.out,info)
print('R24 ACTUAL SURFACE PREFLIGHT',info['before'],info['after'],maximum,flush=True)
