"""Append both subtle Skirmisher idle loops for each Vanguard kit."""
import json
import math
import sys
from pathlib import Path

from mathutils import Quaternion, Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import core_common as c
import b2_common as b2

ctx = c.b1.Ctx()
assert ctx.uniform
donor_action, first, last = ctx.retarget('UAL2','Idle_Shield_Loop')
source_times = [first+(last-first)*i/16 for i in range(16)]
donor = c.b1.sample(ctx,donor_action,source_times)
ref = donor[c.b1.closest_to_mean(donor)]
stance = c.b1.sample(ctx,c.bpy.data.actions['Sol_Outfit_Idle_UAL2_Upright'],[0])[0]
report = {'state':'idle','carrier':{'javelin_slots':'984-1239',
                                   'sword_slots':'1240-1495','loops':2,
                                   'phases_per_loop':16,'facings':8,
                                   'updates_per_phase':5},'kits':{}}
for kit in ('javelin','sword'):
    guard = c.guard_pose(ctx,kit)
    posture = {n:(guard[n][0] if c.b1.REGION[n].startswith('arm_') else stance[n][0]).copy()
               for n in c.b1.BODY}
    loc = {n:stance[n][1].copy() for n in c.b1.MOVE}
    loops = []
    checks = {}
    for label in ('A','B'):
        keep = {'core':0.035,'legs':0.025,'spine':0.055,'neck':0.025,
                'arm_r':0.025,'arm_l':0.018}
        poses = [c.b1.layer(p,ref,posture,keep,loc) for p in donor]
        for i,pose in enumerate(poses):
            ang = 2*math.pi*i/16
            breath = math.sin(ang+(0.0 if label=='A' else 0.6))
            shift = math.sin(ang)
            for n,axis,deg in (('spine_01',(1,0,0),0.35),
                               ('spine_02',(1,0,0),0.65),
                               ('spine_03',(1,0,0),0.40),
                               ('neck_01',(1,0,0),-0.55),
                               ('Head',(1,0,0),-0.25),
                               ('upperarm_r',(0,0,1),0.40),
                               ('upperarm_l',(0,0,1),-0.30)):
                q,xyz=pose[n]
                pose[n]=(Quaternion(axis,math.radians(deg*breath)) @ q,xyz)
            q,xyz=pose['pelvis']
            offset=Vector(((0.0025 if label=='A' else -0.0025)+0.0015*shift,
                           0.0,0.0025*breath))
            pose['pelvis']=(q,xyz+offset)
            pose['hand_r']=(b2.WRIST_STRAIGHT.copy(),pose['hand_r'][1])
        locked,feet=c.b1.lock_feet(ctx,poses,step_world=(0,0,0),cyclic=True,
                                   plant_height=0.04,plant_speed=0.03,ease=3)
        locked=c.smooth_arm_loop(locked,amount=0.25,passes=1)
        for pose in locked:
            pose['hand_r']=(b2.WRIST_STRAIGHT.copy(),pose['hand_r'][1])
        loops.extend(locked)
        checks[label]=c.report_pose(ctx,locked,feet)
        checks[label]['loop_seam_deg']=round(c.b1.pose_angle(locked[-1],locked[0]),2)
    name=f'Vanguard_Idle_{kit.capitalize()}'
    for suffix in ('','_Javelin_Path'):
        old=c.bpy.data.actions.get(name+suffix)
        if old:c.bpy.data.actions.remove(old)
    frames=list(range(1,34))
    action=c.b1.write_action(ctx,name,frames,loops+[loops[16]])
    c.add_grip_keys(action,frames)
    if kit=='javelin':c.socket_path(ctx,loops,name+'_Javelin_Path',closure=16)
    report['kits'][kit]={'action':name,'loops':{'A':'1-16','B':'17-32'},'checks':checks}
    print('IDLE_KIT',kit,json.dumps(checks))

c.ac.play(c.RIG,c.bpy.data.actions['Vanguard_Idle_Javelin'])
c.ac.play(c.JAVELIN,c.bpy.data.actions['Vanguard_Idle_Javelin_Javelin_Path'])
c.bpy.context.scene.frame_set(1)
c.gear('javelin')
out=c.HERE/'idle_report.json'
c.backup(out)
out.write_text(json.dumps(report,indent=2),encoding='utf8')
blend=c.HERE/'Vanguard_Actions.blend'
c.backup(blend)
c.bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
print('SAVED',blend)
