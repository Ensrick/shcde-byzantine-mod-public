from pathlib import Path
import json,sys,math
HERE=Path(__file__).resolve().parent
src=HERE.parent/'dig_grip_r3/fit.py'
code=src.read_text().split('rolls=np.arange')[0].replace("'dig_back_fix_r2/dig.json'","'dig_grip_r3/dig.json'").replace("'SharedHuman_Dig_R2_Phases'","'SharedHuman_Dig_R3_Phases'")
exec(compile(code,str(src),'exec'))
rows=[]
old=json.loads((HERE.parent/'dig_grip_r3/build_checks.json').read_text())['rows']
for phase,pose in poses.items():
 b1.apply_pose(ctx,pose);extra(phase);pb=ctx.rig.pose.bones
 q=(b2.WRIST_REST@pb['hand_r'].rotation_quaternion).normalized();q=q if q.w>=0 else -q
 twist=math.degrees(2*math.atan2(q.y,q.w))
 row={'phase':phase,'wrist_full_deg':math.degrees(q.angle),'wrist_twist_deg':twist,'wrist_bend_deg':b2.wrist_bend(ctx),'hand_local':list(pb['hand_r'].rotation_quaternion),'r3_fit':old[phase-1]['arms']['r'],'joints':{n:list(pb[n].head) for n in ('upperarm_r','lowerarm_r','hand_r')},'hand_world_quat':list(pb['hand_r'].matrix.to_quaternion()),'forearm_local':list(pb['lowerarm_r'].rotation_quaternion)}
 rows.append(row);print('WRIST',phase,round(row['wrist_full_deg'],2),round(twist,2),'roll',row['r3_fit']['roll_deg'],'foretwist',row['r3_fit']['twist_deg'],flush=True)
(HERE/'probe.json').write_text(json.dumps(rows,indent=2)+'\n')
