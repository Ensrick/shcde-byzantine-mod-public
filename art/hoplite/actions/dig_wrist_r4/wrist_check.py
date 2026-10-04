"""Independent evaluated wrist/forearm geometry, including rejected R3 fixture."""
from pathlib import Path
import json,sys,math
HERE=Path(__file__).resolve().parent;src=HERE.parent/'dig_grip_r3/fit.py'
exec(compile(src.read_text().split('rolls=np.arange')[0],str(src),'exec'))
extra.restore()
for obj in extra.made:bpy.data.objects.remove(obj,do_unlink=True)
reports={}
for variant,folder,action in [('before','dig_grip_r3','SharedHuman_Dig_R3_Phases'),('candidate','dig_wrist_r4','SharedHuman_Dig_R4_Phases')]:
 cfg['blocks']['wrist_check']={'source':folder+'/dig.json','action':action,'extras':'dig'};poses,meta,full=rs.load_block(cfg,'wrist_check');extra=rs.DigExtras(ctx,full,poses);rows=[];hands=[]
 for phase,pose in poses.items():
  b1.apply_pose(ctx,pose);extra(phase);pb=ctx.rig.pose.bones;up,el,ha=(pb[n].head for n in ('upperarm_r','lowerarm_r','hand_r'));fore=(ha-el).normalized();hinge=(el-up).cross(ha-el).normalized();rest=b2.arm_rest(ctx.rig,'r')
  neutral=b2._basis(fore,hinge)@rest['lo_local'].inverted();relative=neutral.inverted()@pb['lowerarm_r'].matrix.to_3x3().normalized();twist=math.degrees(math.atan2(relative[0][2],relative[0][0]))
  wrist=pb['lowerarm_r'].matrix.to_quaternion().inverted()@pb['hand_r'].matrix.to_quaternion();angle=math.degrees(rest['lo_to_hand'].rotation_difference(wrist).angle);angle=min(angle,360-angle)
  palm=ctx.rig.matrix_world@pb['hand_r'].matrix@b2.palm_socket('r');shaft=extra.shovel.matrix_world;station=(palm.translation-(shaft@Vector((0,0,.5)))).length*1000;shaft_axis=shaft.to_3x3().col[2].normalized();knuckles=(ctx.rig.matrix_world@pb['index_01_r'].head)-(ctx.rig.matrix_world@pb['pinky_01_r'].head)
  rows.append({'phase':phase,'forearm_axial_twist_deg':twist,'full_wrist_rotation_deg':angle,'palm_station_error_mm':station,'knuckle_row_signed_shaft_dot':knuckles.normalized().dot(shaft_axis)});hands.append(pb['hand_r'].matrix.to_quaternion().copy())
 jumps=[min(d,360-d) for d in (math.degrees(hands[i].rotation_difference(hands[(i+1)%15]).angle) for i in range(15))]
 reports[variant]={'source':meta,'rows':rows,'hand_step_rotation_deg_including_loop_join':jumps,'maximum_forearm_twist_deg':max(abs(r['forearm_axial_twist_deg']) for r in rows),'maximum_full_wrist_deg':max(r['full_wrist_rotation_deg'] for r in rows),'maximum_hand_step_deg':max(jumps)}
 extra.restore()
 for obj in extra.made:bpy.data.objects.remove(obj,do_unlink=True)
assert reports['before']['maximum_forearm_twist_deg']>85,'Known rejected R3 quarter-turn fixture must fail'
assert reports['candidate']['maximum_forearm_twist_deg']<70.1
assert reports['candidate']['maximum_full_wrist_deg']<25.1
assert reports['candidate']['maximum_hand_step_deg']<65,'No half-turn discontinuity including loop join'
assert max(r['palm_station_error_mm'] for r in reports['candidate']['rows'])<.02
reports['status']='scoped measured checks pass; author review pending';reports['limitations']=['60-degree join or slow deformation can still be visually awkward.','These local comparison bounds are not universal anatomical limits.','The prior bend-only wrist metric did not detect the rejected quarter-turn forearm fixture.']
(HERE/'wrist_checks.json').write_text(json.dumps(reports,indent=2)+'\n');print('WRIST_CHECK',json.dumps({v:{k:r[k] for k in ('maximum_forearm_twist_deg','maximum_full_wrist_deg','maximum_hand_step_deg')} for v,r in reports.items() if v in ('before','candidate')}),flush=True)
