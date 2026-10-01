"""Bounded elbow/carry correction and support-event retiming, on frozen R1."""
import sys,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
import numpy as np
c=json.loads((HERE/'edit_contract.json').read_text(encoding='utf-8'))
assert sha(bpy.data.filepath)==c['base_sha256']
assert sha(c['motion'])==c['motion_sha256']
assert sha(c['carry'])==c['carry_sha256']
ctx=b1.Ctx();rig=ctx.rig;selected=selection(ctx)
src=json.loads(Path(c['motion']).read_text(encoding='utf-8'))
old=rs.load_block({'blocks':{'clip':{'source':'ladder_candidate/round1/climb.json','action':ACTION}}},'clip')[0]
run=rs.load_block({'blocks':{'clip':{'source':'../medieval_guard_candidate/round3/run.json','action':'Hoplite_Run_Phases'}}},'clip')[0]
# Capture actual saved foot targets; source phases 6-9 become 9-12.
feet={}
b1.apply_pose(ctx,old[1]);start_pelvis=rig.matrix_world @ rig.pose.bones['pelvis'].head
for k in (1,7,8,9):
 b1.apply_pose(ctx,old[k]);pb=rig.pose.bones
 feet[k]=(rig.matrix_world @ pb['foot_r'].head,pb['foot_r'].matrix.to_quaternion(),pb['ball_r'].matrix.to_quaternion())
rest=b2.arm_rest(rig,'l')
mirror=Matrix.Diagonal((-1.,1.,1.))
rlo=rig.data.bones['lowerarm_r'].matrix_local.to_3x3().normalized()
rhand=rig.data.bones['hand_r'].matrix_local.to_3x3().normalized()
rest['C']=b2._np(mirror @ (rlo.inverted() @ rhand @ b2.WRIST_STRAIGHT.to_matrix()) @ mirror)
out=[];rows=[]
for k in sorted(old):
 p={n:(q.copy(),loc.copy()) for n,(q,loc) in old[k].items()}
 for n in ('upperarm_r','lowerarm_r','hand_r'):p[n]=(run[0][n][0].copy(),p[n][1])
 b1.apply_pose(ctx,p);pb=rig.pose.bones
 original_hand=pb['hand_l'].matrix.copy();old_elbow=pb['lowerarm_l'].head.copy()
 torso=b2.torso_frame(ctx)
 pole=-torso['axis']+.15*torso['lat']+.1*torso['dep']
 palm=Matrix.Diagonal((-1.,1.,1.,1.)) @ b2.L(b2.PALM) @ Matrix.Diagonal((-1.,1.,1.,1.))
 target_palm=(original_hand @ palm).translation
 rolls=np.arange(-110.,110.1,2.)
 hand_rots=[Matrix.Rotation(math.radians(r),3,'X') @ original_hand.to_3x3().normalized() for r in rolls]
 wrists=[target_palm-r @ palm.translation for r in hand_rots]
 candidates=b2.arm_candidates(rest,np.array(pb['upperarm_l'].head),np.array(wrists),np.array([b2._np(r) for r in hand_rots]),np.array(pole),torso,np.arange(-30.,30.1,1.),twist_max=87,mats=True)
 cost=b2.arm_cost(candidates,pole_weight=1.2,limit=18,twist_range=(-80,87))+.08*np.abs(rolls)[:,None]
 i,j=np.unravel_index(np.argmin(cost),cost.shape);val={n:a[i,j] for n,a in candidates.items()};val['hand_rot']=b2._np(hand_rots[i])
 b2.apply_arm(ctx,'l',val)
 for n in ('upperarm_l','lowerarm_l','hand_l'):pb[n].location=p[n][1];pb[n].scale=(1,1,1)
 bpy.context.view_layer.update()
 new_elbow=pb['lowerarm_l'].head.copy();hand_error=((pb['hand_l'].matrix @ palm).translation-target_palm).length
 assert hand_error<1e-5,hand_error
 # Upright beside right shoulder: running carry would cross the review ladder.
 carry_target=Vector((-.36,-.07,1.35))+(rig.matrix_world @ pb['pelvis'].head-start_pelvis)
 carried,carry_report=b2.place_spear_line(ctx,b1.capture(rig),carry_target,Vector((0,.06,1)),Vector((-1,.1,-1)),cone_deg=0,twist_max=87,limit=20,twist_range=(-80,87))
 # Retarget right leg to existing foot contacts, without changing ascent/left leg.
 target,rot,toes=feet[1 if k<=9 else k-3]
 thigh,calf=pb['thigh_r'],pb['calf_r'];pole=Vector((-.22,-1.,0.)).normalized()
 b1.aim(rig,thigh.name,calf.head.copy(),thigh.head+pole*(calf.head-thigh.head).length)
 short=b1.solve_leg(ctx,'r',target,rot)
 pb['ball_r'].matrix=Matrix.Translation(pb['ball_r'].head.copy()) @ toes.to_matrix().to_4x4()
 for n in ('thigh_r','calf_r','foot_r','ball_r'):pb[n].location=p[n][1];pb[n].scale=(1,1,1)
 bpy.context.view_layer.update();got=b1.capture(rig)
 allowed=c['allowed_rotations']
 assert all(b1.pose_angle(p,got,[n])<.002 for n in p if n not in allowed)
 for n in got:got[n]=(got[n][0],p[n][1])
 rows.append({'phase':k,'left_elbow_before':list(old_elbow),'left_elbow_after':list(new_elbow),'left_hand_error_mm':hand_error*1000,'hand_roll_around_rung_deg':float(rolls[i]),'wrist_rotation_diagnostic_deg':float(val['wrist_deg']),'forearm_twist_diagnostic_deg':float(val['twist']),'elbow_bend_deg':float(val['bend']),'elbow_swivel_deg':float(val['swivel']),'right_ankle_short_mm':short*1000,'right_ankle_target_miss_mm':(rig.matrix_world @ pb['foot_r'].head-target).length*1000,'carry':{key:value for key,value in carry_report.items() if key!='spear'}})
 out.append(got)
result=copy.deepcopy(src)
qrows=b1.pose_rows(out)['rotation_quaternion']
for n in c['allowed_rotations']:result['actions'][ACTION]['rotation_quaternion'][n]=qrows[n]
result['meta'].update(spear_hidden=False,shield_back_fwd_m=-.37,revision='R2: upright spear carry, lowered left elbow, right foot moves after left hand lands',support_events={'left_foot_moving':[2,3],'left_hand_moving':[7,8],'right_foot_moving':[10,11]},baseline_sha256=c['motion_sha256'])
(HERE/'climb.json').write_bytes(json.dumps(result,indent=2).encode('utf-8'))
(HERE/'selection.json').write_bytes(json.dumps(selected,indent=2).encode('utf-8'))
(HERE/'solve.json').write_bytes(json.dumps(rows,indent=2).encode('utf-8'))
manifest={'base':c['base'],'base_sha256':c['base_sha256'],'motion':c['motion'],'motion_sha256':c['motion_sha256'],'action':ACTION,'action_sha256':sha(HERE/'climb.json'),'status':'Three-limb spear carry candidate; pending author review; no runtime or install'}
(HERE/'manifest.json').write_bytes(json.dumps(manifest,indent=2).encode('utf-8'))
print('## R2 solve',json.dumps(rows),flush=True)
