"""Actual equipped audit plus low-elbow, near-lock and coupled-body regression."""
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'combat_ready_slash_r17'))
from common_r17 import *
HERE=Path(__file__).resolve().parent


def measure(rows,build):
    drive=[r for r in rows if 141<=r['frame']<=153]
    first=Vector(drive[0]['arm_chain']['Hand'])
    hands=[Vector(r['arm_chain']['Hand']) for r in drive]
    straight=max(math.hypot(p.x-first.x,p.z-first.z) for p in hands)
    forward=first.y-hands[-1].y
    progress=min(a.y-b.y for a,b in zip(hands,hands[1:]))
    blade=min(-r['blade_axis'][1] for r in drive)
    outward=max((Vector(r['arm_chain']['ForeArm'])-Vector(r['arm_chain']['Arm'])).dot(Vector(r['body_right'])) for r in drive)
    elbow_up=max(r['arm_chain']['ForeArm'][2]-r['arm_chain']['Arm'][2] for r in drive)
    flex=[r['anatomy']['signed_flex'] for r in drive]
    wrong_flex=max(y-x for x,y in zip(flex,flex[1:]))
    a,b,c=[Vector(drive[-1]['arm_chain'][name]) for name in ('Arm','ForeArm','Hand')]
    ratio=(c-a).length/((b-a).length+(c-b).length)
    grip0=Vector(drive[0]['actual_grip_center'])
    grip=[Vector(r['actual_grip_center']) for r in drive]
    grip_arc=max(math.hypot(p.x-grip0.x,p.z-grip0.z) for p in grip)
    normal=Quaternion(build['normal_hand_world'])
    palm=max(math.degrees(2*math.acos(min(1.,abs(normal.dot(Quaternion(r['hand_world'])))))) for r in drive)
    low=outward<.301 and elbow_up<-.199
    locked=5<=flex[-1]<=10 and ratio>.995
    linear=straight<2e-5 and forward>.75 and progress>=-2e-5 and blade>.97
    unfolding=wrong_flex<.001
    passed=low and locked and linear and unfolding and palm<30
    return dict(status='PASS guided low-elbow near-lock stroke' if passed else 'FAIL guided stroke',passed=passed,
        samples=len(drive),forward_distance=forward,minimum_forward_progress=progress,
        maximum_wrist_line_error=straight,maximum_actual_handle_lateral_error=grip_arc,
        actual_handle_forward_distance=grip0.y-grip[-1].y,minimum_actual_blade_alignment=blade,
        maximum_normal_palm_change_degrees=palm,maximum_elbow_outward_body_relative=outward,
        maximum_elbow_above_shoulder=elbow_up,maximum_hand_above_shoulder=max(r['arm_chain']['Hand'][2]-r['arm_chain']['Arm'][2] for r in drive),
        chamber_flex=flex[0],contact_flex=flex[-1],maximum_wrong_way_flex=wrong_flex,reach_ratio=ratio,
        low_elbow=low,near_lock=locked,straight_forward=linear,progressive_extension=unfolding,
        scope='Actual saved equipped/native phases; style/target regressions are not universal clinical ROM or author acceptance.')


template=HERE.parent/'icon_thrust_r33/audit_motion.py'
code=template.read_text().split('baseline=Path(')[0]
assert code.count('def measure(rows,build):')==1
code=code.replace('def measure(rows,build):','def inherited_measure(rows,build):')
context=dict(__file__=str(template),__name__='r34_equipped_wrapper',measure=measure)
exec(compile(code,str(template),'exec'),context)
native_code=context['code']
edits={
    "np.arange(build['start'], build['end'] + .001, .5)":"np.arange(build['start'], build['end'] + .001, .25)",
    'maximum_step = max(maximum_step, max(min(value, 360 - value) for value in changes))':
        'maximum_step = max(maximum_step, 2*max(min(value, 360 - value) for value in changes))',
    'samples=len(rows), sample_step=.5':'samples=len(rows), sample_step=.25',
    '    dump(args.out,result)':
        "    result['speed_metric_scope']='Twice the maximum actual quarter-frame angular increment, against the unchanged15deg half-frame guard.'\n    dump(args.out,result)",
}
for before,after in edits.items():
    assert native_code.count(before)==1,(before,native_code.count(before))
    native_code=native_code.replace(before,after)
namespace=context['namespace']
exec(compile(native_code,str(HERE.parent/'foot_attacks_r27/audit_motion.py'),'exec'),namespace)
namespace['main']()
