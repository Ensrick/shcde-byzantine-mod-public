"""Read actual saved native controls to locate the continuity failure."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'combat_ready_slash_r17'))
from common_r17 import *

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
rig=bpy.data.objects['Templar']
old=None
rows=[]
for f in np.arange(121,193.001,.25):
    frame(float(f))
    qs={b.name:b.rotation_quaternion.copy() for b in rig.pose.bones}
    if old:
        changes={n:min((v:=math.degrees(q.rotation_difference(old[n]).angle)),360-v) for n,q in qs.items()}
        n=max(changes,key=changes.get)
        if changes[n]>4:
            rows.append(dict(frame=float(f),bone=n,degrees=changes[n],
                anatomy=native.observation(rig,native.rest_calibration(rig)),
                chain={role:list(fit.position(rig,rig.pose.bones[P+'Right'+role])) for role in ('Arm','ForeArm','Hand')}))
    old=qs
dump(a.out,dict(candidate_sha256=sha(a.source),events=sorted(rows,key=lambda r:r['degrees'],reverse=True)))
print(sorted([(r['degrees'],r['frame'],r['bone']) for r in rows],reverse=True)[:10],flush=True)
