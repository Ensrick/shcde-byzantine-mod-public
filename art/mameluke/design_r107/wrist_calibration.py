from pathlib import Path
import sys,json,math,bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import arm
x=arm.open_source();r=x['r'];rows=[]
for wx,wz in [(0,0),(-24,0),(24,0),(0,-14),(0,14)]:
 arm.set_arm(x,[-25,-18,35,0]);arm.p.a.controls.set_pose(r,x['profile'],proximal=(-25,x['neutral']['proximal'][1],-18),flex=35,twist=x['neutral']['twist'],end=(wx,0,wz));x['w'].matrix_world=(r.matrix_world@r.pose.bones['hand_r'].matrix)@x['mount'];bpy.context.view_layer.update()
 end=r.matrix_world@r.pose.bones['CAT_R1_ARM_R_End'].matrix;radial=(r.matrix_world@r.pose.bones['index_01_r'].head)-(r.matrix_world@r.pose.bones['pinky_01_r'].head);radial.normalize();f=(r.matrix_world@r.pose.bones['lowerarm_r'].matrix).to_3x3().col[1].normalized();radial=(radial-f*radial.dot(f)).normalized()
 h=(r.matrix_world@r.pose.bones['hand_r'].matrix).translation;t=x['w'].matrix_world@x['localtip'];row={'end_deg':[wx,wz],'radial_world':list(radial),'actual_radial_in_End_frame':list(end.to_quaternion().inverted()@radial),'forearm_world':list(f),'blade_axis':list((t-h).normalized()),'hand':list(h),'tip':list(t)};rows.append(row);print('## measured wrist axis',json.dumps(row),flush=True)
(H/'wrist_axes.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
