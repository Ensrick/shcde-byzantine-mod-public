"""Locate the actual saved native angular-speed maximum without geometry work."""
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'icon_thrust_r33'))
from straight import *

parser=argparse.ArgumentParser()
parser.add_argument('--source',type=Path,required=True)
parser.add_argument('--out',type=Path,required=True)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.open_mainfile(filepath=str(args.source),load_ui=False,use_scripts=False)
rig=bpy.data.objects['Templar']
previous=None
rows=[]
for f in np.arange(121,193.001,.25):
    frame(float(f))
    current=pose(rig)
    if previous is not None:
        changes=[]
        for name,value in current.items():
            angle=math.degrees(Quaternion(value['rotation']).rotation_difference(Quaternion(previous[name]['rotation'])).angle)
            changes.append((2*min(angle,360-angle),name))
        value,name=max(changes)
        rows.append(dict(frame=float(f),bone=name,degrees_half_equivalent=value))
    previous=current
rows.sort(key=lambda row:row['degrees_half_equivalent'],reverse=True)
dump(args.out,dict(candidate_sha256=sha(args.source),peaks=rows[:20]))
print(rows[:5],flush=True)
