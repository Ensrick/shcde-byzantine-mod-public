"""Measure native leg speed on the explicit step clock before another full bake."""
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
import deep_controls as ctrl
from deep_controls import *

parser=argparse.ArgumentParser()
parser.add_argument('--out',type=Path,required=True)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
rig=bpy.data.objects['Templar']
frame(121)
solver=NormalThrust(rig,WristGuard(rig))
initial_heading=ctrl.heading(rig)
controls=ctrl.targets(rig,solver,initial_heading)
previous=None
rows=[]
for f in np.arange(143.5,157.001,.25):
    phase=121+(f-121)*32/36
    body=ctrl.body_pose(rig,float(phase),initial_heading,controls['body_heights'],controls['initial_hip'])
    current={P+side+name:rig.pose.bones[P+side+name].rotation_quaternion.copy() for side in ('Right','Left') for name in ('UpLeg','Leg','Foot')}
    knee={}
    for side in ('Right','Left'):
        a,b,c=[fit.position(rig,rig.pose.bones[P+side+name]) for name in ('UpLeg','Leg','Foot')]
        knee[side]=math.degrees((b-a).angle(c-b))
    if previous:
        speed,name=max((2*math.degrees(q.rotation_difference(previous[name]).angle),name) for name,q in current.items())
        rows.append(dict(frame=float(f),half_equivalent=speed,bone=name,knee=knee))
    previous=current
dump(args.out,dict(source_sha256=SOURCE_SHA,scope='Actual re-solved native body/feet; no arm or surface verdict.',maximum=max(row['half_equivalent'] for row in rows),rows=rows))
print(max(rows,key=lambda row:row['half_equivalent']),flush=True)
