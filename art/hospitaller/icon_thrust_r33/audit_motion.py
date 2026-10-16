"""Actual equipped surfaces plus straight/deep/normal-palm rejection tests."""
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import *
HERE=Path(__file__).resolve().parent


def measure(rows,build):
    drive=[r for r in rows if 141<=r['frame']<=153]
    axis=Vector(build['drive_axis']).normalized()
    first=Vector(drive[0]['arm_chain']['Hand'])
    hand=[Vector(r['arm_chain']['Hand'])-first for r in drive]
    distances=[v.dot(axis) for v in hand]
    lateral=max((v-axis*v.dot(axis)).length for v in hand)
    blade=min(Vector(r['blade_axis']).dot(axis) for r in drive)
    normal=Quaternion(build['normal_hand_world'])
    palm=max(math.degrees(2*math.acos(min(1.,abs(normal.dot(Quaternion(r['hand_world'])))))) for r in drive)
    grip0=Vector(drive[0]['actual_grip_center'])
    grip=[Vector(r['actual_grip_center'])-grip0 for r in drive]
    grip_lateral=max((v-axis*v.dot(axis)).length for v in grip)
    outward=max(r['arm_chain']['Arm'][0]-r['arm_chain']['ForeArm'][0] for r in drive)
    local_outward=max((Vector(r['arm_chain']['ForeArm'])-Vector(r['arm_chain']['Arm'])).dot(Vector(r['body_right'])) for r in drive)
    elbow_up=max(r['arm_chain']['ForeArm'][2]-r['arm_chain']['Arm'][2] for r in drive)
    hand_up=max(r['arm_chain']['Hand'][2]-r['arm_chain']['Arm'][2] for r in drive)
    a,b,c=[Vector(drive[-1]['arm_chain'][n]) for n in ('Arm','ForeArm','Hand')]
    reach=(c-a).length/((b-a).length+(c-b).length)
    okay=(distances[-1]>1.9 and lateral<2e-5 and blade>.99999 and palm<100 and
        grip_lateral<.04 and local_outward<.50 and elbow_up<.09 and hand_up<-.3 and
        drive[-1]['anatomy']['signed_flex']<60 and reach>.86 and
        all(y>=x-2e-5 for x,y in zip(distances,distances[1:])))
    return dict(status='PASS scoped straight deep normal-grip stroke' if okay else 'FAIL stroke',passed=okay,
        samples=len(drive),forward_distance=distances[-1],maximum_wrist_line_error=lateral,
        minimum_actual_blade_alignment=blade,maximum_normal_palm_change_degrees=palm,
        maximum_actual_handle_lateral_error=grip_lateral,actual_handle_forward_distance=grip[-1].dot(axis),
        maximum_elbow_outward_global_x=outward,maximum_elbow_outward_body_relative=local_outward,maximum_elbow_above_shoulder=elbow_up,
        maximum_hand_above_shoulder=hand_up,contact_flex=drive[-1]['anatomy']['signed_flex'],reach_ratio=reach,
        scope='Saved native geometry/poses; grip point measured on actual handle, not only wrist bone. Author motion verdict remains pending.')


template=HERE.parent/'icon_thrust_r32/audit_motion.py'
prefix=template.read_text().split('for before,after in edits.items():')[0]
context=dict(__file__=str(template),__name__='r33_equipped_template')
exec(compile(prefix,str(template),'exec'),context)
code=context['code']
edits=context['edits']
edits["        row['actual_feet'] = {}"]=(edits["        row['actual_feet'] = {}"].replace(
    "        row['actual_feet'] = {}",
    "        row['hand_world']=list(fit.world(rig,rig.pose.bones[P+'RightHand']).to_quaternion())\n"
    "        row['body_right']=list((fit.position(rig,rig.pose.bones[P+'RightArm'])-fit.position(rig,rig.pose.bones[P+'LeftArm'])).normalized())\n"
    "        grip_points=fit.evaluated(bpy.data.objects[SWORD[2]])[0]\n"
    "        row['actual_grip_center']=list(sum(grip_points,Vector())/len(grip_points))\n"
    "        row['actual_feet'] = {}"))
edits['    dump(args.out, result)']=(
    "    result['straight']=measure(rows,build)\n"
    "    complete_clear=complete_clear and result['straight']['passed']\n"
    "    result['status']='PASS equipped motion' if complete_clear else 'FAIL equipped motion'\n"
    "    dump(args.out,result)")
for before,after in edits.items():
    assert code.count(before)==1,(before,code.count(before))
    code=code.replace(before,after)
namespace=dict(__file__=str(context['source']),__name__='r33_actual_equipped',
    Guard=context['WristGuard'],protected_signature=context['protected_signature'],measure=measure)
exec(compile(code,str(context['source']),'exec'),namespace)

baseline=Path('D:/SHCDE_Art_Review/hospitaller-icon-thrust-r29-20261015/body_n/inspection_precloth.blend')
assert sha(baseline)=='a6c5f01fe41f0addb20309e1781a142a2394a33a924de53d2b115fa07c6ef4be'
candidate=Path(sys.argv[sys.argv.index('--source')+1])
build=json.loads(candidate.with_name('build.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(baseline),load_ui=False,use_scripts=False)
rig=bpy.data.objects['Templar']
frame(153)
normal=Quaternion(build['normal_hand_world'])
actual=fit.world(rig,rig.pose.bones[P+'RightHand']).to_quaternion()
blade_points=fit.evaluated(bpy.data.objects[SWORD[0]])[0]
guard_points=fit.evaluated(bpy.data.objects[SWORD[1]])[0]
axis=(sum(blade_points,Vector())/len(blade_points)-sum(guard_points,Vector())/len(guard_points)).normalized()
angle=math.degrees(normal.rotation_difference(actual).angle)
old=dict(source_sha256=sha(baseline),frame=153,normal_palm_difference_degrees=min(angle,360-angle),
    hand_above_shoulder=(fit.position(rig,rig.pose.bones[P+'RightHand'])-fit.position(rig,rig.pose.bones[P+'RightArm'])).z,
    actual_blade_alignment=axis.dot(Vector(build['drive_axis'])),
    status='AUTHOR REJECTED raised/overhand-looking R32; negative reference, not approval')
out=Path(sys.argv[sys.argv.index('--out')+1])
dump(out.with_name('baseline_overhand.json'),old)
namespace['main']()
