"""Separate saved source-arm fidelity from blade alignment and author approval."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'combat_ready_slash_r17'))
from common_r17 import *

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    build=json.loads(a.source.with_name('build.json').read_text())
    ref=json.loads(Path(build['donor_reference']).read_text())
    assert sha(a.source)==build['candidate_sha256'] and sha(Path(build['donor_reference']))==build['donor_reference_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    rig=bpy.data.objects['Templar']
    rows=[]
    for f in np.arange(build['start'],build['end']+.001,.5):
        frame(float(f))
        index=round((f-build['start'])*4)
        source=ref['rows'][index]
        source_b={n:Matrix(v) for n,v in source['bones'].items()}
        actual=[fit.position(rig,rig.pose.bones[P+n]) for n in ('RightArm','RightForeArm','RightHand')]
        expected=[source_b[n].translation for n in ('upperarm_r','lowerarm_r','hand_r')]
        errors=[((actual[i+1]-actual[i]).normalized()-(expected[i+1]-expected[i]).normalized()).length for i in range(2)]
        assert max(errors)<2e-5,(f,errors)
        blade,guard=[fit.evaluated(bpy.data.objects[n])[0] for n in SWORD[:2]]
        axis=(sum(blade,Vector())/len(blade)-sum(guard,Vector())/len(guard)).normalized()
        donor_axis=(Matrix(source['props']['IB_Spathion']).to_3x3()@Vector((0,0,1))).normalized()
        native_fore=(actual[2]-actual[1]).normalized()
        donor_fore=(expected[2]-expected[1]).normalized()
        rows.append(dict(frame=float(f),source_frame=source['frame'],arm_vector_errors=errors,
            blade_axis_difference_degrees=math.degrees(axis.angle(donor_axis)),
            native_blade_forearm_degrees=math.degrees(axis.angle(native_fore)),
            donor_blade_forearm_degrees=math.degrees(donor_axis.angle(donor_fore))))
    result=dict(candidate_sha256=build['candidate_sha256'],source_sha256=ref['sha256'],samples=len(rows),
        arm_direction_state='PASS actual saved upper/forearm direction transfer',
        blade_state='NOT MATCHED: unchanged native grip trial; explicit grip decision pending',
        max_arm_vector_error=max(max(r['arm_vector_errors']) for r in rows),
        maximum_blade_axis_difference_degrees=max(r['blade_axis_difference_degrees'] for r in rows),rows=rows)
    dump(a.out,result)
    print('R29 SAVED ARM FIDELITY',len(rows),result['max_arm_vector_error'],'blade',result['maximum_blade_axis_difference_degrees'],flush=True)

if __name__=='__main__':
    main()
