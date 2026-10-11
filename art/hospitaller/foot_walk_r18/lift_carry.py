"""Bounded native upper-arm carry lift, preserving the complete gait and grasp."""
import argparse
import copy
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'combat_ready_slash_r17'))
from common_r17 import *
from build_r17 import Guard

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--degrees',type=float,default=-10)
p.add_argument('--probe',action='store_true')
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
assert -16<=a.degrees<=-2
r=json.loads(a.source.with_name('build.json').read_text())
assert sha(a.source)==r['candidate_sha256']
a.out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
rig=bpy.data.objects['Templar']
frame(121)
guard=Guard(rig)
upper=rig.pose.bones[P+'RightArm']
def lift(degrees):
    before=fit.world(rig,upper).to_quaternion()
    fit.set_rotation(rig,upper,Quaternion(Vector((1,0,0)),math.radians(degrees))@before)
    return guard.check()
if a.probe:
    rows=[]
    for degrees in (-6,-10,-14):
        for f in range(121,162,2):
            frame(f)
            metrics=lift(degrees)
            points,_=fit.evaluated(bpy.data.objects[SWORD[0]])
            rows.append(dict(degrees=degrees,frame=f,blade_min_z=min(v.z for v in points),anatomy=metrics))
    dump(a.out/'probe.json',dict(source_sha256=sha(a.source),rows=rows))
    print('CARRY LIFT PROBE',[(d,min(x['blade_min_z'] for x in rows if x['degrees']==d)) for d in (-6,-10,-14)],flush=True)
else:
    old=rig.animation_data.action
    old.use_fake_user=True
    keys,previous,rows={},None,[]
    for f in range(1,r['end']+1):
        frame(f)
        metrics=lift(a.degrees)
        q=upper.rotation_quaternion.copy()
        if previous:
            q.make_compatible(previous)
        previous=q.copy()
        put(keys,f'pose.bones["{upper.name}"].rotation_quaternion',q,f)
        rows.append(dict(frame=f,anatomy=metrics))
    action=old.copy()
    action.name='Foot R18 | floor-clear equipped walk | three cycles'
    prior.ac.play(rig,action)
    prior.ac.replace_keys(action,keys)
    frame(121)
    target=a.out/'inspection_precloth.blend'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    new=copy.deepcopy(r)
    new.update(candidate=str(target),candidate_sha256=sha(target),action=action.name,
        carry_lift=dict(source_sha256=sha(a.source),world_axis=[1,0,0],degrees=a.degrees,
            bone=upper.name,old_action_preserved=True,samples=rows,
            scope='Only new right upper-arm rotation curves; gait, wrist, fingers, forearm and mounts unchanged.'))
    dump(a.out/'build.json',new)
    print('BOUNDED CARRY LIFT SAVED',a.degrees,sha(target),flush=True)
