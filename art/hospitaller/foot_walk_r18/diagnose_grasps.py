"""Read-only reproduction of fixed quaternion normalization after key writing."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'combat_ready_slash_r17'))
from common_r17 import *

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
r=json.loads(a.source.with_name('build.json').read_text())
assert sha(a.source)==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
rig=bpy.data.objects['Templar']
rows=[]
for f in (121,121.5,141,160.5,161,241):
    frame(f)
    for n,expected in r['source_pose'].items():
        if 'Hand' not in n and n not in (P+'LeftForeArm',P+'RightForeArm'):
            continue
        actual=list(rig.pose.bones[n].rotation_quaternion)
        if actual!=expected['rotation']:
            rows.append(dict(frame=f,bone=n,expected=expected['rotation'],actual=actual,
                maximum_component_error=max(abs(x-y) for x,y in zip(actual,expected['rotation'])),
                angular_error=math.degrees(Quaternion(actual).rotation_difference(Quaternion(expected['rotation'])).angle)))
dump(a.out,dict(candidate_sha256=sha(a.source),differences=rows,
    hypothesis='make_compatible normalizes copies, including protected forearms/fingers; only authored bones may use it.',
    status='RED reproduced' if rows else 'GREEN original fixed components exact'))
print('FIXED GRASP DIFFERENCES',len(rows),rows[:4],flush=True)
