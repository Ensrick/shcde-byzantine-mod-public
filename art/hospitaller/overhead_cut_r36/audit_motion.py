"""Actual saved equipment/arm surfaces and fixed-grip overhead trajectory."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from motion import *
from trajectory import classify

source=Path(__file__).resolve().parent.parent/'foot_attacks_r27/audit_motion.py'
text=source.read_text()
edits={
    'guard = Guard(rig)':'guard = NativeGuard(rig)',
    "if 'Hand' in name or name == P + 'LeftForeArm':":"if ('Hand' in name and name != P+'RightHand') or name == P+'LeftForeArm':",
    "np.arange(build['start'], build['end'] + .001, .5)":"np.arange(build['start'], build['end'] + .001, .25)",
    'maximum_step = max(maximum_step, max(min(value, 360 - value) for value in changes))':'maximum_step = max(maximum_step, 2*max(min(value, 360 - value) for value in changes))',
    ' - planted[side]).length)':' - Vector(build["expected_feet"][round((float(phase)-build["start"])*4)]["positions"][side])).length)',
    "        row['actual_feet'] = {}":"        row['arm_chain']={n:list(fit.position(rig,rig.pose.bones[P+'Right'+n])) for n in ('Arm','ForeArm','Hand')}\n"
        "        row['hand_world']=list(fit.world(rig,rig.pose.bones[P+'RightHand']).to_quaternion())\n"
        "        blade_points=fit.evaluated(bpy.data.objects[SWORD[0]])[0]\n"
        "        guard_points=fit.evaluated(bpy.data.objects[SWORD[1]])[0]\n"
        "        axis=(sum(blade_points,Vector())/len(blade_points)-sum(guard_points,Vector())/len(guard_points)).normalized()\n"
        "        row['blade_axis']=list(axis)\n"
        "        far=max(p.dot(axis) for p in blade_points)\n"
        "        tips=[p for p in blade_points if p.dot(axis)>far-1e-4]\n"
        "        row['blade_tip']=list(sum(tips,Vector())/len(tips))\n"
        "        upper={side:region(body,[side+'Arm'],.55) for side in ('Right','Left')}\n"
        "        assert all(value[2]['vertices']>20 for value in upper.values())\n"
        "        row['upperarm_torso']={side:len(fit.crossings(*value[:2],*torso[:2])) for side,value in upper.items()}\n"
        "        row['right_arm_helmet']=sum(len(fit.crossings(*value[:2],*surfaces['helmet'])) for value in (upper['Right'],arms['Right']))\n"
        "        row['actual_feet'] = {}",
    "if row['shield_body'] or row['shield_helmet'] or any(row['forearm_torso'].values()) or any(":"if row['shield_body'] or row['shield_helmet'] or row['right_arm_helmet'] or any(row['upperarm_torso'].values()) or any(row['forearm_torso'].values()) or any(",
    'samples=len(rows), sample_step=.5':'samples=len(rows), sample_step=.25',
    '    dump(args.out, result)':"    result['overhead']=classify(rows)\n    dump(args.out,result)",
    '    assert complete_clear,':"    assert result['overhead']['passed'], result['overhead']\n    assert complete_clear,",
}
for before,after in edits.items():
    assert text.count(before)==1,(before,text.count(before))
    text=text.replace(before,after)

namespace=dict(__file__=str(source),__name__='r36_native_audit',NativeGuard=WristGuard,classify=classify)
exec(compile(text,str(source),'exec'),namespace)
namespace['main']()
