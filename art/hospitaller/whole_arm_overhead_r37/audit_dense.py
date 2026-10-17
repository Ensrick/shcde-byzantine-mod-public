"""Native one-eighth-frame guard/speed check beyond the equipped quarter audit."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from arm_drive import *
p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
build=json.loads(a.source.with_name('build.json').read_text())
assert sha(a.source)==build['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
frame(START)
rig=bpy.data.objects['Templar']
guard=WristGuard(rig)
assert prior.limits(rig)==build['native_limits']
rows,failures=[],[]
previous=None
maximum=0.
for f in np.arange(START,END+.001,.125):
    frame(float(f))
    try:
        m=guard.check()
    except Exception as error:
        failures.append(dict(frame=float(f),reason=str(error)))
        m=None
    current={bone.name:bone.rotation_quaternion.copy() for bone in rig.pose.bones}
    if previous:
        changes=[math.degrees(previous[name].rotation_difference(q).angle) for name,q in current.items()]
        maximum=max(maximum,4*max(min(value,360-value) for value in changes))
    previous=current
    rows.append(dict(frame=float(f),anatomy=m))
result=dict(candidate_sha256=sha(a.source),status='PASS dense native joints' if not failures and maximum<15 else 'FAIL dense native joints',
    samples=len(rows),sample_step=.125,maximum_conservative_half_frame_degrees=maximum,failures=failures,rows=rows,
    scope='Native constraints, sockets and original pose protection; equipped surface intersections separately sampled at quarter frames.')
dump(a.out,result)
assert result['status'].startswith('PASS'),(len(failures),maximum)
print('PASS dense native joints',len(rows),maximum,flush=True)
