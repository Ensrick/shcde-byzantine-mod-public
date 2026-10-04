"""Measure shaft channel from the authored reference fingers, never pose ours."""
import bpy,json,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
H=Path(__file__).resolve().parent;MAIN=H.parents[2].parent/'shcde-byzantine-mod'
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(MAIN/'art/shared_humanoid/assets/Male_Peasant.gltf'));rig=next(o for o in bpy.data.objects if o.type=='ARMATURE');rig.animation_data_clear()
g=json.loads((MAIN/'art/cataphract/review/shield_hand_r34/source_grip.json').read_text())
for n,m in g['source_digit_bases'].items():rig.pose.bones[n].matrix_basis=Matrix(m)
bpy.context.view_layer.update();inv=rig.pose.bones['hand_l'].matrix.inverted()
scale=json.loads((MAIN/'art/cataphract/review/shield_hand_r34/receipt.json').read_text())['wrist_frame_scale']
pts={d:[scale*(inv@rig.pose.bones[f'{d}_{j:02}_l'].head) for j in (1,2,3)]+[scale*(inv@rig.pose.bones[f'{d}_03_l'].tail)] for d in ('index','middle','ring','pinky')}
centers={d:sum(ps,Vector())/len(ps) for d,ps in pts.items()}
axis=(centers['pinky']-centers['index']).normalized();palm=Vector((.9887530208,0,.1495576203));x=(palm-axis*palm.dot(axis)).normalized();y=axis.cross(x).normalized()
data=np.array([[p.dot(x),p.dot(y)] for ps in pts.values() for p in ps]);A=np.column_stack((2*data,np.ones(len(data))));rhs=np.sum(data*data,axis=1);v=np.linalg.lstsq(A,rhs,rcond=None)[0]
mid=sum(centers.values(),Vector())/4;center=x*float(v[0])+y*float(v[1])+axis*mid.dot(axis)
out={'reference':'Original Quaternius Male_Peasant + UAL2 Idle_Shield_Loop frame 12; finger joint landmarks only','scale':scale,'digit_joint_points_hand_local':{d:[list(p) for p in ps] for d,ps in pts.items()},'digit_loop_centers_hand_local':{d:list(p) for d,p in centers.items()},'channel_axis_hand_local':list(axis),'channel_center_hand_local':list(center),'bone_center_circle_radius_m':float(np.sqrt(v[2]+v[0]**2+v[1]**2)),'coverage':'Reference landmarks propose rigid shield placement; actual handle/fist render required.'}
(H/'grip_landmarks.json').write_text(json.dumps(out,indent=2));print('## authored grip channel',out,flush=True)
