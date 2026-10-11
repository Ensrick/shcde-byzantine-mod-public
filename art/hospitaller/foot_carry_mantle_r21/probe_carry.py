"""Bounded connected-arm fitting on actual failing sprint phases, no saves."""
import argparse
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import *
from build_r17 import Guard
p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
rig=bpy.data.objects['Templar']
body=bpy.data.objects['Foot R1 | body']
body.hide_viewport=False
body.hide_set(False)
frame(121)
guard=Guard(rig)
results=[]
for yaw,pitch,fold in ((-60,0,12),(-60,0,18),(-60,0,24),(-60,8,18),(-65,8,18),(-70,8,18)):
    rows=[]
    for f in (121,130,133,136,143.5,151,221):
        frame(f)
        upper=rig.pose.bones[P+'RightArm']
        fit.set_rotation(rig,upper,Quaternion(Vector((1,0,0)),math.radians(pitch))@Quaternion(Vector((0,0,1)),math.radians(yaw))@fit.world(rig,upper).to_quaternion())
        fore=rig.pose.bones[P+'RightForeArm']
        fore.rotation_quaternion=fore.rotation_quaternion@Quaternion(Vector((0,0,-1)),math.radians(fold))
        fit.update()
        anatomy=guard.check()
        surface=fit.evaluated(body)
        sword={n:len(fit.crossings(*fit.evaluated(bpy.data.objects[n]),*surface)) for n in SWORD if not n.endswith('Hild_low')}
        fore=prior.regions.selection(body,['RightForeArm'],.55)
        torso=prior.regions.selection(body,['Spine'],.55)
        rows.append(dict(frame=f,sword=sword,forearm_torso=len(fit.crossings(*fore[:2],*torso[:2])),anatomy=anatomy))
    results.append(dict(yaw=yaw,pitch=pitch,extra_elbow_fold=fold,samples=rows,clear=not any(r['forearm_torso'] or any(r['sword'].values()) for r in rows)))
    print('R21 BOUNDED CARRY',yaw,pitch,fold,results[-1]['clear'],flush=True)
dump(a.out,dict(source=str(a.source),source_sha256=sha(a.source),trials=results,limitation='Bounded fitting phases only; fresh saved full audit still required.'))
