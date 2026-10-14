"""Corrective native arm: fixed original axial twist, one wrist flexion axis."""
from pathlib import Path
import sys,json,math,importlib.util
import bpy,numpy as np
H=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('r106_pose',H.parent/'design_r106/pose.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
def open_source():
 x=p.open_source();r=x['r'];x['neutral']=dict(proximal=[math.degrees(v) for v in r.pose.bones['CAT_R1_ARM_R_Proximal'].rotation_euler],twist=math.degrees(r.pose.bones['CAT_R1_ARM_R_Twist'].rotation_euler.y),end=[math.degrees(v) for v in r.pose.bones['CAT_R1_ARM_R_End'].rotation_euler])
 for n in p.NAMES:bpy.data.objects[n].animation_data.action=None
 return x
def set_arm(x,values):
 # Four parameters only: shoulder forward/back and abduction, elbow,
 # measured blade-forward wrist hinge. Shoulder and forearm axial stay fixed.
 # In this actual end-driver/grip frame EndZ lowers the saber forward; EndX
 # mostly rolls its plane. Axis names are not the author's anatomical words.
 px,pz,flex,wrist=map(float,values);r=x['r'];neutral=x['neutral']
 p.a.controls.set_pose(r,x['profile'],proximal=(px,neutral['proximal'][1],pz),flex=flex,twist=neutral['twist'],end=(0,0,wrist))
 x['w'].matrix_world=(r.matrix_world@r.pose.bones['hand_r'].matrix)@x['mount'];bpy.context.view_layer.update()
 return {'hand':list((r.matrix_world@r.pose.bones['hand_r'].matrix).translation),'elbow':list(r.matrix_world@r.pose.bones['lowerarm_r'].matrix.translation),'shoulder':list(r.matrix_world@r.pose.bones['upperarm_r'].matrix.translation),'tip':list(x['w'].matrix_world@x['localtip']),'twist_deg':math.degrees(r.pose.bones['CAT_R1_ARM_R_Twist'].rotation_euler.y),'wrist_deg':[math.degrees(v) for v in r.pose.bones['CAT_R1_ARM_R_End'].rotation_euler]}
