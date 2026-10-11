"""Bounded raw-curve versus saved native carry and lower-chain diagnostics."""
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
previous=None
for f in np.arange(121,141.01,.5):
    frame(float(f))
    current=pose(rig)
    steps={} if previous is None else {n:math.degrees(Quaternion(v['rotation']).rotation_difference(Quaternion(previous[n]['rotation'])).angle) for n,v in current.items()}
    name=P+'RightForeArm'
    expected=r.get('carry_pose',r['source_pose'])[name]
    rows.append(dict(frame=float(f),carry_expected=expected,carry_actual=current[name],
        carry_degrees=math.degrees(Quaternion(current[name]['rotation']).rotation_difference(Quaternion(expected['rotation'])).angle),
        largest_steps=sorted(steps.items(),key=lambda x:min(x[1],360-x[1]),reverse=True)[:5]))
    previous=current
dump(a.out,dict(candidate_sha256=sha(a.source),rows=rows))
print('NATIVE CARRY',rows[0]['carry_expected'],rows[0]['carry_actual'],flush=True)
print('PEAK',max((min(d,360-d),x['frame'],n) for x in rows for n,d in x['largest_steps']),flush=True)
