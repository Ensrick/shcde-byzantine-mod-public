"""Append a whole-body, two-handed siphon club to the 32-phase melee block."""
import json
import math
import sys
from pathlib import Path

from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import core_common as c

ctx=c.b1.Ctx()
assert ctx.uniform
rest=c.rest_pose(ctx,16)
aim=c.b1.sample(ctx,c.bpy.data.actions['Fire_Siphoner_Aim'],[19])[0]
donor,first,last=ctx.retarget('UAL2','Melee_Hook')
times=[first+(last-first)*i/32 for i in range(32)]
samples=c.b1.sample(ctx,donor,times)
ref=samples[c.b1.closest_to_mean(samples)]
posture={n:rest[n][0].copy() for n in c.b1.BODY}
loc={n:rest[n][1].copy() for n in c.b1.MOVE}
keep={'core':0.08,'legs':0.03,'spine':0.10,'neck':0.05,
      'arm_r':0.0,'arm_l':0.0}


def curve(phase,knots):
    for (a,x),(b,y) in zip(knots,knots[1:]):
        if a<=phase<=b:
            t=(phase-a)/(b-a)
            t=t*t*(3-2*t)
            return x+(y-x)*t
    return knots[-1][1]


drive_knots=((1,0),(2,0.12),(3,0.40),(4,0.73),(5,1.0),
             (6,1.0),(8,0.88),(12,0.69),(17,0.37),
             (22,0.11),(27,0.02),(32,0))
wind_knots=((1,0),(2,0.45),(3,1),(4,0.45),(5,0),(32,0))
swing_knots=((1,0),(2,-8),(3,-13),(4,4),(5,18),(6,21),
             (8,16),(12,5),(18,-2),(24,0),(32,0))
poses=[]
for phase,sample in enumerate(samples,1):
    row=c.b1.layer(sample,ref,posture,keep,loc)
    drive=curve(phase,drive_knots)
    wind=curve(phase,wind_knots)
    swing=curve(phase,swing_knots)
    # A small arm extension lets the torso drive the side of the long tube
    # through a broad horizontal blow. Both gloves remain on their sockets.
    for n in ('upperarm_r','lowerarm_r','hand_r'):
        row[n]=(rest[n][0].slerp(aim[n][0],0.30*drive),row[n][1])
    row['hand_r']=(c.b2.WRIST_STRAIGHT.copy(),row['hand_r'][1])
    q,xyz=row['pelvis']
    row['pelvis']=(q,xyz+Vector((0,-0.050*drive+0.008*wind,
                                  -0.014*drive+0.004*wind)))
    c.b1.apply_pose(ctx,row)
    c.b1.rotate_local(c.RIG,'pelvis',Vector((0,0,1)),math.radians(0.20*swing))
    c.b1.rotate_local(c.RIG,'spine_01',Vector((0,0,1)),math.radians(0.25*swing))
    c.b1.rotate_local(c.RIG,'spine_02',Vector((0,0,1)),math.radians(0.30*swing))
    c.b1.rotate_local(c.RIG,'spine_03',Vector((0,0,1)),math.radians(0.25*swing))
    c.b1.rotate_local(c.RIG,'Head',Vector((0,0,1)),math.radians(-0.30*swing))
    c.b1.rotate_local(c.RIG,'spine_01',Vector((1,0,0)),math.radians(-2.0*wind+4.2*drive))
    c.b1.rotate_local(c.RIG,'spine_02',Vector((1,0,0)),math.radians(-2.0*wind+4.5*drive))
    c.b1.rotate_local(c.RIG,'spine_03',Vector((1,0,0)),math.radians(-1.0*wind+3.0*drive))
    c.b1.rotate_local(c.RIG,'Head',Vector((1,0,0)),math.radians(0.5*wind-1.3*drive))
    poses.append(c.b1.capture(c.RIG))
poses,feet=c.b1.lock_feet(ctx,poses,step_world=(0,0,0),cyclic=True,
                           plant_height=0.05,plant_speed=0.04,ease=3)
poses,left_first=c.solve_left(ctx,poses,cyclic=False)
for index in (0,31):
    poses[index]={n:(q.copy(),xyz.copy()) for n,(q,xyz) in rest.items()}
name='Fire_Siphoner_Melee'
c.write_body(ctx,name,poses,close=False)
metrics=c.body_report(ctx,poses,feet)
metrics['first_contact_phase']=5
metrics['contact_nozzle_elevation_deg']=None
c.b1.apply_pose(ctx,poses[4])
axis=c.SIPHON.matrix_world.to_3x3().col[2].normalized()
metrics['contact_nozzle_elevation_deg']=round(math.degrees(math.asin(axis.z)),2)
report={'action':name,'source':'UAL2 Melee_Hook (world-space retarget) under keyed two-hand club',
        'carrier':{'slots':'128-383','phases':32,'facings':8,
                   'melee_updates_per_phase':3,'building_updates_per_phase':4,
                   'first_hit_sound_phase':5},
        'drive_weights':[round(curve(i,drive_knots),3) for i in range(1,33)],
        'swing_deg':[round(curve(i,swing_knots),2) for i in range(1,33)],
        'metrics':metrics,
        'first_pass_left_wrist_deg_max':max(r['wrist_bend_deg'] for r in left_first),
        'first_pass_left_roll_deg':[r['roll_deg'] for r in left_first]}
out=c.HERE/'melee_report.json';c.backup(out)
out.write_text(json.dumps(report,indent=2),encoding='utf8')
c.ac.play(c.RIG,c.bpy.data.actions[name]);c.bpy.context.scene.frame_set(1)
c.save_blend()
print('MELEE',json.dumps({k:v for k,v in report.items() if k not in ('drive_weights','first_pass_left_roll_deg')}))
