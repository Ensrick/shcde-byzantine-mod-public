"""Append the Fire Thrower's alert idle phases 1-16 to the existing blend."""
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
aim=c.b1.sample(ctx,c.bpy.data.actions['Fire_Siphoner_Aim'],[10])[0]


def smooth(a,b,x):
    t=max(0.0,min(1.0,(x-a)/(b-a)))
    return t*t*(3-2*t)


def glance(phase):
    knots=((1,0),(2,0),(4,6.0),(6,6.0),(8,0),(10,-7.0),(12,-7.0),
           (14,0),(16,0))
    for (a,x),(b,y) in zip(knots,knots[1:]):
        if a<=phase<=b:
            t=smooth(a,b,phase)
            return x+(y-x)*t
    return 0.0


poses=[]
for phase in range(1,17):
    row={n:(q.copy(),loc.copy()) for n,(q,loc) in rest.items()}
    t=(phase-1)/15
    envelope=math.sin(math.pi*t)**2
    breath=math.sin(2*math.pi*t)*envelope
    ready=0.14*envelope
    for n in ('upperarm_r','lowerarm_r','upperarm_l','lowerarm_l'):
        row[n]=(rest[n][0].slerp(aim[n][0],ready),row[n][1])
    row['hand_r']=(c.b2.WRIST_STRAIGHT.copy(),row['hand_r'][1])
    q,xyz=row['pelvis']
    row['pelvis']=(q,xyz+Vector((0,-0.003*envelope,0.0015*breath)))
    c.b1.apply_pose(ctx,row)
    c.b1.rotate_local(c.RIG,'spine_01',Vector((1,0,0)),math.radians(0.30*breath))
    c.b1.rotate_local(c.RIG,'spine_02',Vector((1,0,0)),math.radians(0.35*breath))
    look=glance(phase)
    c.b1.rotate_local(c.RIG,'spine_03',Vector((0,0,1)),math.radians(0.15*look))
    c.b1.rotate_local(c.RIG,'neck_01',Vector((0,0,1)),math.radians(0.28*look))
    c.b1.rotate_local(c.RIG,'Head',Vector((0,0,1)),math.radians(0.57*look))
    poses.append(c.b1.capture(c.RIG))
poses,feet=c.b1.lock_feet(ctx,poses,step_world=(0,0,0),cyclic=True,
                           plant_height=0.045,plant_speed=0.03,ease=3)
poses,left_first=c.solve_left(ctx,poses,cyclic=True)
# The carrier switches between alert and relaxed at phase 16. Preserve the
# already approved rest pose exactly at both alert endpoints.
for index in (0,15):
    poses[index]={n:(q.copy(),loc.copy()) for n,(q,loc) in rest.items()}
name='Fire_Siphoner_Alert'
c.write_body(ctx,name,poses,close=False)
metrics=c.body_report(ctx,poses,feet)
metrics['rest_join_rotation_deg']=round(c.b1.pose_angle(poses[15],rest),3)
metrics['rest_join_location_mm']=round(max((poses[15][n][1]-rest[n][1]).length
                                          for n in c.b1.MOVE)*1000,3)
report={'action':name,'carrier':{'slots':'640-655','phases':'1-16',
                                  'facings':1,'updates_per_table_entry':4,
                                  'even_table_entries':72,'odd_table_entries':31},
        'source':'rest phase 16, subtle keyed breathing and two glances',
        'glance_deg':[round(glance(p),2) for p in range(1,17)],
        'metrics':metrics,
        'first_pass_left_roll_deg':[r['roll_deg'] for r in left_first]}
path=c.HERE/'alert_report.json';c.backup(path)
path.write_text(json.dumps(report,indent=2),encoding='utf8')
c.ac.play(c.RIG,c.bpy.data.actions[name]);c.bpy.context.scene.frame_set(1)
c.save_blend()
print('ALERT',json.dumps({k:v for k,v in report.items() if k not in ('glance_deg','first_pass_left_roll_deg')}))
