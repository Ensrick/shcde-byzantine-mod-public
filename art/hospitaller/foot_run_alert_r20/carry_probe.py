"""Original-grasp whole-arm carry trials against actual raised-leg surfaces."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'combat_ready_slash_r17'))
from common_r17 import *
from build_r17 import Guard

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
r=json.loads(a.source.with_name('build.json').read_text())
assert sha(a.source)==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
rig=bpy.data.objects['Templar']
body=bpy.data.objects['Foot R1 | body']
body.hide_viewport=False
body.hide_set(False)
frame(121)
guard=Guard(rig)
rows=[]
for pitch,outward,fold in ((-15,6,72),(-20,6,75),(-25,8,75)):
    for f in (121,125,127,129,133,135,139):
        frame(f)
        upper=rig.pose.bones[P+'RightArm']
        fit.set_rotation(rig,upper,Quaternion(Vector((0,1,0)),math.radians(outward))@
            Quaternion(Vector((1,0,0)),math.radians(pitch))@fit.world(rig,upper).to_quaternion())
        fore=rig.pose.bones[P+'RightForeArm']
        fore.rotation_quaternion=Quaternion(r['source_pose'][fore.name]['rotation'])@Quaternion(Vector((0,0,-1)),math.radians(fold))
        fit.update()
        metric=guard.check()
        surfaces={n:fit.evaluated(bpy.data.objects[o]) for n,o in
            (('body','Foot R1 | body'),('helmet','Helmet'),('shield','R9 board | templar_heater'))}
        torso=prior.regions.selection(body,['Spine'],.55)
        arm=prior.regions.selection(body,['RightForeArm'],.55)
        contacts={n:{k:len(fit.crossings(*fit.evaluated(bpy.data.objects[n]),*mesh)) for k,mesh in surfaces.items()} for n in SWORD if not n.endswith('Hild_low')}
        rows.append(dict(frame=f,pitch=pitch,outward=outward,fold=fold,anatomy=metric,contacts=contacts,
            forearm_torso=len(fit.crossings(*arm[:2],*torso[:2])),
            blade_min_z=min(v.z for v in fit.evaluated(bpy.data.objects[SWORD[0]])[0])))
    selected=[x for x in rows if x['pitch']==pitch]
    print('CARRY TRIAL',pitch,outward,fold,'contacts',max(v for x in selected for bank in x['contacts'].values() for v in bank.values()),
        'forearm',max(x['forearm_torso'] for x in selected),'blade',min(x['blade_min_z'] for x in selected),flush=True)
dump(a.out,dict(source_sha256=sha(a.source),rows=rows,
    limitations='Seven equipped phases per carry; source D continuity remains rejected. Not a complete new body or cloth approval.'))
