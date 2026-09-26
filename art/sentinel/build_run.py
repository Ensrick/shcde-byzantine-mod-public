"""Append Archer run using the approved B3 jog's grounded uniform-rig motion."""
import json
import math
import sys
from pathlib import Path

from mathutils import Quaternion, Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import core_common as c

ctx=c.b1.Ctx();assert ctx.uniform
c.attach_carry_bow(ctx)
source_path=c.ART/'hoplite'/'actions'/'b3'/'jog.json'
source=json.loads(source_path.read_text('utf8'))
body=source['actions']['Hoplite_B3_Jog']
guard=c.guard_pose()
poses=[]
for i in range(32):
    row={n:(Quaternion(body['rotation_quaternion'][n][i]),
            Vector(body['location'][n][i]) if n in c.b1.MOVE else Vector((0,0,0)))
         for n in c.b1.BODY}
    for n in ('upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r'):
        row[n]=(guard[n][0].copy(),row[n][1].copy())
    poses.append(row)
# The bow hand stays in one local grip. A tiny whole-loop shoulder motion keeps
# the upper body alive while the jog's planted feet and torso path are retained.
poses=c.smooth_arms(poses,amount=.20,passes=1)
name='Sentinel_Run'
c.write_body(ctx,name,poses)
foot=source['meta']['checks']['feet']
report={'state':'run','action':name,
        'source':'Hoplite B3 Jog, world-space-retargeted UAL1 Jog_Fwd_Loop on the identical uniform rig',
        'carrier':{'slots':'128-255 + 128x-255x','primary_phases':16,'inbetweens':16,
                   'facings':8,'updates_per_phase_inferred':3,'movement_substeps_per_phase':2},
        'primary_frames':list(range(1,32,2)),'inbetween_frames':list(range(2,33,2)),
        'source_stride_m':source['meta']['checks']['stride_per_cycle_m'],
        'metrics':c.body_report(ctx,poses,foot)}
out=c.HERE/'run_report.json';c.backup(out);out.write_text(json.dumps(report,indent=2),encoding='utf8')
c.ac.play(c.RIG,c.bpy.data.actions[name]);c.bpy.context.scene.frame_set(1);c.gear_core()
c.save()
print('RUN',json.dumps(report))
