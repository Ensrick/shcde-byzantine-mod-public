"""Measure the original untouched sprint's complete half-frame rotations."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'combat_ready_slash_r17'))
from common_r17 import *

p=argparse.ArgumentParser()
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
assert sha(DONOR)==DONOR_SHA
bpy.ops.import_scene.gltf(filepath=str(DONOR))
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
prior.ac.play(rig,bpy.data.actions['Sprint_Loop'])
previous=None
rows=[]
for f in np.arange(0,20.01,.5):
    frame(float(f))
    current=pose(rig)
    steps={} if previous is None else {n:min(d,360-d) for n,v in current.items()
        for d in [math.degrees(Quaternion(v['rotation']).rotation_difference(Quaternion(previous[n]['rotation'])).angle)]}
    rows.append(dict(frame=float(f),peak=max(steps.values(),default=0),steps=steps))
    previous=current
dump(a.out,dict(source_sha256=DONOR_SHA,action='Sprint_Loop',rows=rows,
    peak=max((x['peak'],x['frame'],max(x['steps'],key=x['steps'].get)) for x in rows if x['steps'])))
print('ORIGINAL SPRINT PEAK',max((x['peak'],x['frame']) for x in rows),flush=True)
