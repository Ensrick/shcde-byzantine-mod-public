"""Measure axial forearm orientation on original human motion/raw retarget."""
import bpy,sys,json,math,numpy as np
from pathlib import Path
from types import SimpleNamespace
from mathutils import Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3];sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
rig=bpy.data.objects['Vanguard_R73_Original_Motion_Review_Rig'];ctx=SimpleNamespace(rig=rig);rest=h.b2.arm_rest(rig,'r');rows=[]
assert 'R75_Original_OverhandThrow_Retarget' in bpy.data.actions
h.c.ac.play(rig,bpy.data.actions['R75_Original_OverhandThrow_Retarget'])
for f in (0,6,8,10,12,14,16,18,24,40):
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update();p=rig.pose.bones;t=h.b2.torso_frame(ctx);out=-t['lat'];front=-t['dep'];up=t['axis'];S=p['upperarm_r'].head;E=p['lowerarm_r'].head;W=p['hand_r'].head;u=(E-S).normalized();lo=(W-E).normalized();hinge=u.cross(lo).normalized();lo0=h.b2._basis(lo,hinge)@rest['lo_local'].transposed();relative=lo0.inverted()@p['lowerarm_r'].matrix.to_3x3().normalized();roll=math.degrees(math.atan2(relative[0][2]-relative[2][0],relative[0][0]+relative[2][2]));row={'phase':f,'elbow':[float((E-S).dot(a)) for a in (out,front,up)],'wrist':[float((W-S).dot(a)) for a in (out,front,up)],'forearm_roll':roll,'hinge_error':h.metrics(ctx)['hinge_error_deg']};rows.append(row);print('## donor',row,flush=True)
(HERE/'donor_profile.json').write_text(json.dumps(rows,indent=2)+'\n')
