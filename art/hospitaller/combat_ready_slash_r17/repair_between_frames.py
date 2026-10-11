"""Preserve integer poses; solve planted legs at the actual half-frame keys."""
import argparse
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common_r17 import *
from build_r17 import leg_pose

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
a.out.mkdir(parents=True,exist_ok=False)
build=json.loads(a.source.with_name('build.json').read_text())
assert sha(a.source)==build['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
rig=bpy.data.objects['Templar']
frame(121)
initial={s:dict(ankle=fit.position(rig,rig.pose.bones[P+s+'Foot']).copy(),
    q=fit.world(rig,rig.pose.bones[P+s+'Foot']).to_quaternion()) for s in ('Right','Left')}
old=rig.animation_data.action
old.use_fake_user=True
new=old.copy()
new.name='Foot R17E | half-frame planted support and complete cut'
bag=prior.ac.channelbag(new,new.slots[0])
bones=[P+s+n for s in ('Right','Left') for n in ('UpLeg','Leg','Foot')]
curves={n:sorted([c for c in bag.fcurves if c.data_path==f'pose.bones["{n}"].rotation_quaternion'],
    key=lambda c:c.array_index) for n in bones}
integer_matrices={}
for f in range(121,302):
    frame(f)
    integer_matrices[f]={b.name:np.array(fit.world(rig,b)) for b in rig.pose.bones}
checks=[]
for f in np.arange(121.5,301,.5):
    if f%1==0 or 221<f<281:
        continue
    frame(float(f))
    for side in ('Right','Left'):
        checks.append(dict(frame=float(f),side=side,**leg_pose(rig,side,initial[side]['ankle'],
            fit.position(rig,rig.pose.bones[P+side+'Leg']),initial[side]['q'])))
    for n in bones:
        q=rig.pose.bones[n].rotation_quaternion.copy()
        before=Quaternion([c.evaluate(float(f)-.5) for c in curves[n]])
        q.make_compatible(before)
        for c,value in zip(curves[n],q):
            k=c.keyframe_points.insert(float(f),value,options={'FAST'})
            k.interpolation='LINEAR'
for row in curves.values():
    for c in row:
        c.update()
prior.ac.play(rig,new)
maximum_integer_error=0
for f,row in integer_matrices.items():
    frame(f)
    maximum_integer_error=max(maximum_integer_error,max(float(np.max(np.abs(
        np.array(fit.world(rig,b))-row[b.name]))) for b in rig.pose.bones))
assert maximum_integer_error==0,maximum_integer_error
frame(121)
target=a.out/'inspection_precloth.blend'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
build.update(candidate=str(target),candidate_sha256=sha(target),action=new.name,
    between_frame_repair=dict(source_sha256=sha(a.source),changed_bones=bones,
        solved_samples=checks,all_181_integer_matrix_error=maximum_integer_error,
        scope='Only new half-frame planted entry/guard/recovery leg keys. Attack and all integer poses unchanged.'))
dump(a.out/'build.json',build)
print('HALF-FRAME PLANTED SUPPORT SAVED',sha(target),len(checks),flush=True)
