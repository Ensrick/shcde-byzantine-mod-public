"""Actual sword/body travel, not a step-only or endpoint-only thrust classifier."""
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'combat_ready_slash_r17'))
from common_r17 import *
HERE=Path(__file__).resolve().parent


def measure(rows,build):
    start=next(row for row in rows if row['frame']==121)
    chamber_frame,contact_frame=build.get('chamber_frame',141),build.get('contact_frame',153)
    chamber=next(row for row in rows if row['frame']==chamber_frame)
    contact=next(row for row in rows if row['frame']==contact_frame)
    drive=[row for row in rows if chamber_frame<=row['frame']<=contact_frame]
    def relative(row,field):
        return Vector(row[field])-Vector(row['hip_position'])
    draw=chamber['actual_grip_center'][1]-start['actual_grip_center'][1]
    local_draw=relative(chamber,'actual_grip_center').y-relative(start,'actual_grip_center').y
    tip_draw=chamber['blade_tip'][1]-start['blade_tip'][1]
    tip_local_draw=relative(chamber,'blade_tip').y-relative(start,'blade_tip').y
    distance=chamber['actual_grip_center'][1]-contact['actual_grip_center'][1]
    local_distance=relative(chamber,'actual_grip_center').y-relative(contact,'actual_grip_center').y
    tip_distance=chamber['blade_tip'][1]-contact['blade_tip'][1]
    step=chamber['hip_position'][1]-contact['hip_position'][1]
    outward=max((Vector(row['arm_chain']['ForeArm'])-Vector(row['arm_chain']['Arm'])).dot(Vector(row['body_right'])) for row in drive)
    elbow_up=max(row['arm_chain']['ForeArm'][2]-row['arm_chain']['Arm'][2] for row in drive)
    late=[row for row in drive if row['frame']>=(chamber_frame+contact_frame)/2]
    late_elbow_up=max(row['arm_chain']['ForeArm'][2]-row['arm_chain']['Arm'][2] for row in late)
    flex=[row['anatomy']['signed_flex'] for row in drive]
    a,b,c=[Vector(contact['arm_chain'][name]) for name in ('Arm','ForeArm','Hand')]
    reach=(c-a).length/((b-a).length+(c-b).length)
    backwards=min(a['blade_tip'][1]-b['blade_tip'][1] for a,b in zip(drive,drive[1:]))
    blade=min(-row['blade_axis'][1] for row in drive)
    prepared=draw>.30 and local_draw>.25 and tip_draw>.40 and tip_local_draw>.35 and flex[0]>=95
    deep=distance>1.55 and local_distance>.65 and tip_distance>1.65
    extension=5<=flex[-1]<=10 and reach>.995 and max(y-x for x,y in zip(flex,flex[1:]))<.001
    low=outward<.301 and elbow_up<-.015 and late_elbow_up<-.199
    forward=backwards>=-2e-5 and blade>.9995
    passed=prepared and deep and extension and low and forward
    return dict(status='PASS deep prepared low-elbow thrust' if passed else 'FAIL deep chamber/travel',passed=passed,
        actual_grip_drawback_world=draw,actual_grip_drawback_relative_hips=local_draw,
        actual_tip_drawback_world=tip_draw,actual_tip_drawback_relative_hips=tip_local_draw,
        actual_grip_forward_world=distance,actual_grip_forward_relative_hips=local_distance,
        actual_tip_forward_world=tip_distance,hip_forward=step,
        minimum_tip_forward_increment=backwards,minimum_blade_forward_alignment=blade,
        maximum_elbow_outward_body_relative=outward,maximum_elbow_above_shoulder=elbow_up,
        maximum_late_elbow_above_shoulder=late_elbow_up,chamber_frame=chamber_frame,contact_frame=contact_frame,
        chamber_flex=flex[0],contact_flex=flex[-1],reach_ratio=reach,
        prepared=prepared,deep=deep,progressive_extension=extension,low_elbow=low,forward=forward,
        scope='Saved actual blade tip/handle geometry and native body movement. Hip-relative travel removes the forward step; thresholds are action regressions, not universal anatomy or author acceptance.')


template=HERE.parent/'body_thrust_r34/audit_motion.py'
code=template.read_text().split("namespace['main']()")[0]
assert code.count('def measure(rows,build):\n')==1
code=code.replace('def measure(rows,build):\n','def previous_measure(rows,build):\n')
context=dict(__file__=str(template),__name__='r35_equipped_wrapper',measure=measure)
exec(compile(code,str(template),'exec'),context)
native_code=context['native_code']
before="        row['actual_feet'] = {}"
after=("        row['hip_position']=list(fit.position(rig,rig.pose.bones[P+'Hips']))\n"
    "        row['chest_position']=list(fit.position(rig,rig.pose.bones[P+'Spine2']))\n"
    "        blade_axis=Vector(row['blade_axis'])\n"
    "        far=max(point.dot(blade_axis) for point in blade_points)\n"
    "        tip_points=[point for point in blade_points if point.dot(blade_axis)>far-1e-4]\n"
    "        assert tip_points\n"
    "        row['blade_tip']=list(sum(tip_points,Vector())/len(tip_points))\n"
    "        row['actual_feet'] = {}")
assert native_code.count(before)==1
native_code=native_code.replace(before,after)
namespace=context['namespace']
namespace['measure']=measure
exec(compile(native_code,str(HERE.parent/'foot_attacks_r27/audit_motion.py'),'exec'),namespace)
namespace['main']()
