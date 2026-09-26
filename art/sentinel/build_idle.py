"""One 16-frame side-on guard block used by both Archer standing idle states."""
import json
import math
import sys
from pathlib import Path

from mathutils import Matrix, Quaternion

sys.path.insert(0,str(Path(__file__).resolve().parent))
import core_common as c

ctx=c.b1.Ctx();assert ctx.uniform
c.attach_carry_bow(ctx)
guard=c.guard_pose()
poses=[]
for i in range(16):
    phase=i/15
    envelope=math.sin(math.pi*phase)**2
    breath=math.sin(2*math.pi*phase)*envelope
    glance=math.sin(2*math.pi*phase)*envelope
    row={n:(q.copy(),loc.copy()) for n,(q,loc) in guard.items()}
    for n,axis,deg in (
        ('spine_01',(1,0,0),.75),('spine_02',(1,0,0),.95),
        ('spine_03',(1,0,0),.70),('neck_01',(1,0,0),-.48),
        ('Head',(1,0,0),-.28),('upperarm_l',(0,1,0),.62),
        ('upperarm_r',(0,1,0),-.60),('lowerarm_l',(0,0,1),.30),
        ('lowerarm_r',(0,0,1),-.30)):
        q,loc=row[n]
        row[n]=(Quaternion(axis,math.radians(deg*breath)) @ q,loc)
    for n,deg in (('spine_03',-.35),('neck_01',1.1),('Head',2.4)):
        q,loc=row[n]
        row[n]=(Quaternion((0,0,1),math.radians(deg*glance)) @ q,loc)
    poses.append(row)
# The first and last phases are exactly B3 draw 1, including its planted feet
# and its hand at the hip quiver. All lower-body bones stay fixed throughout.
poses[0]={n:(q.copy(),loc.copy()) for n,(q,loc) in guard.items()}
poses[-1]={n:(q.copy(),loc.copy()) for n,(q,loc) in guard.items()}
name='Sentinel_Idle_Shared'
c.write_body(ctx,name,poses,close=False)
c.ac.play(c.RIG,c.bpy.data.actions[name]);c.bpy.context.scene.frame_set(1)
c.gear_core()
target=Matrix(c.GUARD['bow_matrix_world'])
bow_pos_mm=(c.BOW.matrix_world.translation-target.translation).length*1000
bow_angle=math.degrees(c.BOW.matrix_world.to_quaternion().rotation_difference(target.to_quaternion()).angle)
body_join=c.b1.pose_angle(poses[0],guard)
assert body_join<1e-5 and bow_pos_mm<.1 and bow_angle<.1,(body_join,bow_pos_mm,bow_angle)
feet={'planted_drift_mm':0.0,'sole_min_mm':1.0,
      'note':'pelvis and all leg/foot bones exactly fixed at the B3 draw-1 stance'}
report={'state':'idle','action':name,'carrier':{'slots':'688-703','phases':16,'facings':1,
        'alert_updates_per_entry':6,'rest_updates_per_entry':5,
        'alert_even_entries':34,'rest_table_entries':110},
        'B3_draw_1_handoff':{'max_body_local_rotation_deg':round(body_join,5),
                             'bow_position_error_mm':round(bow_pos_mm,4),
                             'bow_orientation_error_deg':round(bow_angle,5)},
        'metrics':c.body_report(ctx,poses,feet)}
out=c.HERE/'idle_report.json';c.backup(out);out.write_text(json.dumps(report,indent=2),encoding='utf8')
c.save()
print('IDLE',json.dumps(report))
