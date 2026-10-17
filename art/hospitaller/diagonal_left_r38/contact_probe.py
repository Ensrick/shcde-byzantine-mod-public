"""Reproduce windup arm/helmet contact and test bounded native alternatives."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from diagonal import *

bad=PROJECT/'body_b/inspection_precloth.blend'
bpy.ops.wm.open_mainfile(filepath=str(bad),load_ui=False,use_scripts=False)
frame(HIGH)
rig=bpy.data.objects['Templar']
chain=[rig.pose.bones[P+name] for name in ('RightShoulder','RightArm','RightForeArm','RightHand')]
old=[bone.rotation_quaternion.copy() for bone in chain]

def contacts():
    body=bpy.data.objects['Foot R1 | body']
    helmet=fit.evaluated(bpy.data.objects['Helmet'])
    result={}
    for name in ('RightArm','RightForeArm'):
        region=prior.regions.selection(body,[name],.55)
        assert region[2]['vertices']>20
        result[name]=len(fit.crossings(*region[:2],*helmet))
    return result

baseline=contacts()
print('ACTUAL FAILED CONTACT',baseline,flush=True)
rig,guard,solver,controls,initial=setup()
results=[]
for direction in ((.15,-.90,.41),(.15,-.97,.19),(.05,-.98,.19)):
    body_pose(rig,solver,controls,HIGH)
    shoulder,_,q=arm_controls(rig,solver,controls,HIGH)
    bank=native_choices(solver,shoulder,Vector(direction).normalized(),q)
    for cap in (30.,20.):
        rows=[row for row in bank if row['wrist_bend']<=cap]
        rows.sort(key=lambda row:sum(min(math.degrees(before.rotation_difference(Quaternion(after)).angle),
            360-math.degrees(before.rotation_difference(Quaternion(after)).angle))**2 for before,after in zip(old,row['rotations'])))
        checks=[]
        seen=set()
        for row in rows:
            key=tuple(round(x,3) for x in row['target'])
            if key in seen: continue
            seen.add(key)
            body_pose(rig,solver,controls,HIGH)
            solver.apply(row)
            count=contacts()
            checks.append(dict(contacts=count,row=row))
            if len(checks)>=8: break
        results.append(dict(direction=direction,wrist_cap=cap,candidates=len(rows),checked=checks))
        print('BOUNDED WINDUP',direction,cap,[(r['row']['wrist_bend'],r['contacts']) for r in checks],flush=True)
dump(PROJECT/'contact_probe.json',dict(failed_sha256=sha(bad),baseline=baseline,results=results,
    scope='Actual original arm/helmet surfaces at windup only; not whole-action clearance.'))
