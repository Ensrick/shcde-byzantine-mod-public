"""Inspect actual saved half-frame joint motion and quaternion sign changes."""
import argparse
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common_r17 import *

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
rig=bpy.data.objects['Templar']
previous=None
rows=[]
for f in np.arange(121,301.01,.5):
    frame(float(f))
    current={n:(rig.pose.bones[P+n].rotation_quaternion.copy(),fit.world(rig,rig.pose.bones[P+n]).to_quaternion()) for n in MAP}
    if previous:
        for n,(local,world) in current.items():
            before,before_world=previous[n]
            local_angle=math.degrees(local.rotation_difference(before).angle)
            world_angle=math.degrees(world.rotation_difference(before_world).angle)
            rows.append(dict(frame=float(f),bone=n,local_degrees=min(local_angle,360-local_angle),
                world_degrees=min(world_angle,360-world_angle),dot=local.dot(before),magnitude=local.magnitude))
    previous=current
dump(a.out,dict(source_sha256=sha(a.source),worst_local=sorted(rows,key=lambda r:r['local_degrees'],reverse=True)[:15],
    worst_world=sorted(rows,key=lambda r:r['world_degrees'],reverse=True)[:15],negative_dot_samples=[r for r in rows if r['dot']<0]))
print(json.dumps(sorted(rows,key=lambda r:r['local_degrees'],reverse=True)[:8]),flush=True)
