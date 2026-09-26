"""Append Sentinel walk or run: 16 Archer phases plus 16 halfway x poses."""
import json
import math
import sys
from pathlib import Path

from mathutils import Quaternion, Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import core_common as c

kind=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'walk'
assert kind in ('walk','run')
ctx=c.b1.Ctx(); assert ctx.uniform
c.attach_carry_bow(ctx)
low_arm,low_arm_report=c.low_bow_arm(ctx)
c.attach_low_carry_bow(ctx,low_arm)
source=c.bpy.data.actions['Byzantine_Walk_Carry']
times=[i for i in range(32)]
donor=c.b1.sample(ctx,source,times)
ref=donor[c.b1.closest_to_mean(donor)]
guard=c.guard_pose()
posture={n:(guard[n][0] if c.b1.REGION[n].startswith('arm_') else ref[n][0]).copy() for n in c.b1.BODY}
loc={n:ref[n][1].copy() for n in c.b1.MOVE}
keep={'core':1.0,'legs':1.0,'spine':0.90,'neck':0.60,'arm_l':0.07,'arm_r':0.10}
poses=[c.b1.layer(p,ref,posture,keep,loc) for p in donor]
if kind=='run':
    # Longer, quicker strides: same grounded walk source, with a modest lean and lift.
    for i,pose in enumerate(poses):
        for side in 'lr':
            for bone in c.b1.LEGS[side]:
                delta=ref[bone][0].inverted() @ donor[i][bone][0]
                axis,angle=delta.to_axis_angle()
                pose[bone]=(ref[bone][0] @ Quaternion(axis,angle*1.30),pose[bone][1])
        q,xyz=pose['spine_01']
        pose['spine_01']=(Quaternion((1,0,0),math.radians(8)) @ q,xyz)
        q,xyz=pose['pelvis']
        bounce=0.016*(1-math.cos(4*math.pi*i/32))*.5
        pose['pelvis']=(q,xyz+Vector((0,0,bounce)))
plant_height=0.029 if kind=='run' else 0.025
step=c.ground_speed(ctx,poses,plant_height)
if kind=='run': step*=1.18
poses,feet=c.b1.lock_feet(ctx,poses,step_world=(0,step,0),cyclic=True,
                          plant_height=plant_height,plant_speed=.033 if kind=='run' else .018,
                          ease=2 if kind=='run' else 3)
poses=c.swing_low_arm(poses,low_arm,7.0 if kind=='run' else 4.5)
poses=c.smooth_arms(poses)
name='Sentinel_'+kind.capitalize()
c.write_body(ctx,name,poses)
report={'state':kind,'action':name,'source':'Byzantine_Walk_Carry (world-space retargeted on uniform rig)',
        'carrier':{'slots':'0-127 + 0x-127x' if kind=='walk' else '128-255 + 128x-255x',
                   'primary_phases':16,'inbetweens':16,'facings':8,
                   'updates_per_phase_inferred':2 if kind=='walk' else 3},
        'primary_frames':list(range(1,32,2)),'inbetween_frames':list(range(2,33,2)),
        'stride_m':round(step*32,3),'low_carry_arm':low_arm_report,
        'bow':c.bow_report(ctx,poses),'metrics':c.body_report(ctx,poses,feet)}
out=c.HERE/f'{kind}_report.json';c.backup(out);out.write_text(json.dumps(report,indent=2),encoding='utf8')
c.ac.play(c.RIG,c.bpy.data.actions[name]);c.bpy.context.scene.frame_set(1);c.gear_core(low=True)
c.save()
print('MOVEMENT',json.dumps(report))
