"""Fit the Icon blade axis by moving the arm chain, never its fixed grip."""
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'icon_thrust_r29'))
import build_transfer as base

roll_index=sys.argv.index('--roll')
ROLL=float(sys.argv[roll_index+1])
del sys.argv[roll_index:roll_index+2]
source=HERE.parent/'icon_thrust_r29/build_transfer.py'
code=source.read_text()
edits={
    'Foot R29 | Icon Bearer thrust | original grip trial':'Foot R30 | Icon thrust | fixed original grip',
    'Foot R29 | preserved socket | ':'Foot R30 | preserved socket | ',
    'arm_direction_vector_error=arm_error':'arm_adaptation=arm_error',
    "author_status='BODY-ONLY TRIAL; grip decision and author motion verdict pending'":
        "author_status='BODY-ONLY ADAPTED TRIAL; fixed original grip required; author verdict pending'",
    'Right upper/forearm world directions follow actual Icon source, using native lengths and hinge calibration; no hand-target projection.':
        'Whole arm chain rotates around shoulder to align actual blade with Icon source; source arm directions necessarily adapted, not matched.',
    'Existing wrist/grip fixed: blade alignment differs from Icon; this is not a successful complete weapon-motion transfer.':
        'Original wrist, fist and gear mounts fixed per author; no remount or new native-limit profile. Exact source hand trajectory is not claimed.',
}
for before,after in edits.items():
    assert code.count(before)==1,(before,code.count(before))
    code=code.replace(before,after)
namespace=dict(__file__=str(source),__name__='r30_fixed_grip_builder')
# Include the source sword matrix explicitly; no geometry is imported.
before="{n:Matrix(v) for n,v in r['bones'].items()} for r in ref['rows']"
after="dict({n:Matrix(v) for n,v in r['bones'].items()}, _sword=Matrix(r['props']['IB_Spathion'])) for r in ref['rows']"
assert code.count(before)==1
code=code.replace(before,after)
exec(compile(code,str(source),'exec'),namespace)
original_arm=namespace['arm_pose']
fore_axis=None


def arm_pose(rig,guard,row):
    global fore_axis
    original_arm(rig,guard,row)
    up,lo=[rig.pose.bones[base.P+'Right'+n] for n in ('Arm','ForeArm')]
    if fore_axis is None:
        blade,grip=[base.fit.evaluated(base.bpy.data.objects[n])[0] for n in base.SWORD[:2]]
        axis=(sum(blade,base.Vector())/len(blade)-sum(grip,base.Vector())/len(grip)).normalized()
        fore_axis=base.fit.world(rig,lo).to_quaternion().inverted()@axis
    axis=base.fit.world(rig,lo).to_quaternion()@fore_axis
    desired=(row['_sword'].to_3x3()@base.Vector((0,0,1))).normalized()
    rotation=base.Quaternion(desired,base.math.radians(ROLL))@axis.rotation_difference(desired)
    uq,lq=[rotation@base.fit.world(rig,b).to_quaternion() for b in (up,lo)]
    base.fit.set_rotation(rig,up,uq)
    base.fit.set_rotation(rig,lo,lq)
    actual=base.fit.world(rig,lo).to_quaternion()@fore_axis
    error=base.math.degrees(actual.angle(desired))
    assert (actual-desired).length<2e-5
    return dict(blade_vector_error=(actual-desired).length,
                blade_axis_degrees=error,whole_arm_correction_degrees=base.math.degrees(rotation.angle),
                roll_degrees=ROLL)


namespace['arm_pose']=arm_pose
namespace['main']()
