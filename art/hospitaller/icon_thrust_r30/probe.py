"""Read-only feasibility for a rigid whole-arm blade correction, not a remount."""
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'combat_ready_slash_r17'))
from common_r17 import *
from build_r17 import Guard

ROOT=Path('D:/SHCDE_Art_Review/hospitaller-icon-thrust-r29-20261015')


def main():
    build=json.loads((ROOT/'body_a/build.json').read_text())
    ref=json.loads(Path(build['donor_reference']).read_text())
    assert sha(Path(build['candidate']))==build['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=build['candidate'],load_ui=False,use_scripts=False)
    rig=bpy.data.objects['Templar']
    frame(121)
    guard=Guard(rig)
    for obj in bpy.context.scene.objects:
        if obj.type=='MESH' and 'cloak' not in obj.name.lower() and 'mantle' not in obj.name.lower():
            obj.hide_set(False)
    fit.update()
    up,lo=[rig.pose.bones[P+'Right'+n] for n in ('Arm','ForeArm')]
    results=[]
    for roll in range(-90,91,10):
        rows=[]
        for phase in range(121,194,2):
            frame(phase)
            base=pose(rig)
            source=ref['rows'][(phase-121)*4]
            desired=(Matrix(source['props']['IB_Spathion']).to_3x3()@Vector((0,0,1))).normalized()
            blade,grip=[fit.evaluated(bpy.data.objects[n])[0] for n in SWORD[:2]]
            axis=(sum(blade,Vector())/len(blade)-sum(grip,Vector())/len(grip)).normalized()
            rotate=Quaternion(desired,math.radians(roll))@axis.rotation_difference(desired)
            uq,lq=[rotate@fit.world(rig,b).to_quaternion() for b in (up,lo)]
            fit.set_rotation(rig,up,uq)
            fit.set_rotation(rig,lo,lq)
            try:
                anatomy=guard.check()
                state='PASS'
            except Exception as error:
                anatomy=str(error)
                state='FAIL'
            a,b,c=[fit.position(rig,rig.pose.bones[P+'Right'+n]) for n in ('Arm','ForeArm','Hand')]
            rows.append(dict(phase=phase,state=state,anatomy=anatomy,elbow=list(b),hand=list(c),
                             shoulder=list(a),hand_forward=-c.y,elbow_relative_z=b.z-a.z))
            restore(rig,base)
        results.append(dict(roll=roll,passes=sum(r['state']=='PASS' for r in rows),rows=rows))
    out=ROOT/'rigid_arm_probe.json'
    dump(out,dict(candidate_sha256=build['candidate_sha256'],trials=results,
        scope='Read-only native guard feasibility; no saved motion or contact/quality pass.'))
    print([(r['roll'],r['passes']) for r in results],flush=True)


if __name__=='__main__':
    main()
