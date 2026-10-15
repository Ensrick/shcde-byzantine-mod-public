"""Measure actual equipped blade direction independently from arm-source fidelity."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'combat_ready_slash_r17'))
from common_r17 import *


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--expect',choices=('red','green'),required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    build=json.loads(a.source.with_name('build.json').read_text())
    ref=json.loads(Path(build['donor_reference']).read_text())
    assert sha(a.source)==build['candidate_sha256']
    assert sha(Path(build['donor_reference']))==build['donor_reference_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    rig=bpy.data.objects['Templar']
    for name in SWORD:
        bpy.data.objects[name].hide_set(False)
        bpy.data.objects[name].hide_viewport=False
    body=bpy.data.objects['Foot R1 | body']
    body.hide_set(False)
    body.hide_viewport=False
    rows=[]
    for f in np.arange(build['start'],build['end']+.001,.5):
        frame(float(f))
        source=ref['rows'][round((f-build['start'])*4)]
        for bone in rig.pose.bones:
            if 'Hand' in bone.name:
                assert pose(rig)[bone.name]==build['source_pose'][bone.name],('Changed raw hand',f,bone.name)
        blade,guard=[fit.evaluated(bpy.data.objects[n])[0] for n in SWORD[:2]]
        axis=(sum(blade,Vector())/len(blade)-sum(guard,Vector())/len(guard)).normalized()
        desired=(Matrix(source['props']['IB_Spathion']).to_3x3()@Vector((0,0,1))).normalized()
        actual=[fit.position(rig,rig.pose.bones[P+n]) for n in ('RightArm','RightForeArm','RightHand')]
        expected=[Matrix(source['bones'][n]).translation for n in ('upperarm_r','lowerarm_r','hand_r')]
        arm_errors=[((actual[i+1]-actual[i]).normalized()-(expected[i+1]-expected[i]).normalized()).length for i in range(2)]
        torso=prior.regions.selection(body,['Spine'],.55)
        uppers={side:prior.regions.selection(body,[side+'Arm'],.55) for side in ('Right','Left')}
        upper_contacts={side:len(fit.crossings(*surface[:2],*torso[:2])) for side,surface in uppers.items()}
        rows.append(dict(frame=float(f),blade_axis_vector_error=(axis-desired).length,
                         blade_axis_degrees=math.degrees(axis.angle(desired)),
                         arm_vector_differences=arm_errors,hand=list(actual[2]),
                         upperarm_torso=upper_contacts,
                         upperarm_selection={side:v[2] for side,v in uppers.items()}))
    maximum=max(r['blade_axis_vector_error'] for r in rows)
    passed=maximum<2e-5
    result=dict(candidate_sha256=build['candidate_sha256'],samples=len(rows),
        status='PASS actual blade axis' if passed else 'FAIL actual blade axis',
        maximum_blade_vector_error=maximum,
        maximum_blade_axis_degrees=max(r['blade_axis_degrees'] for r in rows),
        maximum_arm_vector_difference=max(max(r['arm_vector_differences']) for r in rows),
        upperarm_torso_maximum={side:max(r['upperarm_torso'][side] for r in rows) for side in ('Right','Left')},
        raw_hands_unchanged=True,rows=rows,
        limitations=['Blade direction only, not hand path fidelity, grip compression, contacts or natural motion.',
                     'R30 necessarily adapts source arm directions to the protected original grip.'])
    dump(a.out,result)
    assert passed==(a.expect=='green'),(a.expect,result['status'],maximum)
    print(result['status'],len(rows),maximum,flush=True)


if __name__=='__main__':
    main()
