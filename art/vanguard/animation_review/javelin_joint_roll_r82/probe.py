"""Check whether a human-based carry avoids compensated shoulder/forearm roll."""
import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
m=json.loads((HERE.parent/'javelin_step_followthrough_r81/manifest.json').read_text());rig=bpy.data.objects[m['rig']];ctx=SimpleNamespace(rig=rig);ps=rig.pose.bones;rest=h.b2.arm_rest(rig,'r');socket=Matrix(m['overhand_socket_hand_local']);inv=rig.matrix_world.inverted();ir=h.b2._np(inv.to_3x3().normalized());C=h.b2._np(socket.to_3x3());off=np.array(socket.translation)
h.c.ac.play(rig,bpy.data.actions['R75_Original_OverhandThrow_Retarget']);donor={}
for f in (0,4,8,10,16,40):
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update();donor[f]=ps['upperarm_r'].rotation_quaternion.copy()
result=[]
for f,phase in [(1,0),(18,8),(38,8),(58,10)]:
 h.c.ac.play(rig,bpy.data.actions[m['action']]);bpy.context.scene.frame_set(f);bpy.context.view_layer.update();target=rig.matrix_world@ps['hand_r'].matrix@socket
 rig.animation_data_clear();ps['upperarm_r'].rotation_quaternion=donor[phase];bpy.context.view_layer.update();prior=h.b2._np(ps['upperarm_r'].matrix.to_3x3().normalized())
 axes=np.array([list(target.to_3x3().col[2])]);rolls=np.arange(-180,180.1,2);rots=h.b2.shaft_frames(axes,rolls)[0];hr=ir@rots@C.T;wr=np.array(inv@target.translation)-hr@off
 torso=h.b2.torso_frame(ctx);out=-np.array(torso['lat']);s=np.array(ps['upperarm_r'].head)
 c=h.b2.arm_candidates(rest,s,wr,hr,out,torso,np.arange(-180,180.1,2),twist_max=90,mats=True)
 y0=prior[:,1];z0=prior[:,2];y=c['r_up'][...,1];cross=np.cross(y0,y);dot=y@y0
 z=z0+np.cross(cross,z0)+np.cross(cross,np.cross(cross,z0))/np.maximum(1+dot,1e-7)[...,None]
 axial=np.degrees(np.arctan2(np.sum(np.cross(z,c['r_up'][...,2])*y,axis=-1),np.sum(z*c['r_up'][...,2],axis=-1)))
 turn=np.degrees(np.arccos(np.clip((np.sum(c['r_up']*prior,axis=(-1,-2))-1)/2,-1,1)))
 elbow=s+c['r_up'][...,1]*rest['a'];side=(elbow-s)@out
 valid=(c['short']<.0002)&(c['bend']>=8)&(c['bend']<=135)&(c['wrist_deg']<=25)&(c['pen']<.01)&(c['twist']>=-90)&(c['twist']<=-30)&(side>.025)
 cost=np.abs(c['twist']+70)*4+c['wrist_deg']*.4+np.abs(side-.10)*80
 row={'frame':f,'human_phase':phase,'valid_count':int(valid.sum())}
 if valid.any():
  i,j=np.unravel_index(np.where(valid,cost,np.inf).argmin(),valid.shape);row.update(shoulder_axial=float(axial[i,j]),turn=float(turn[i,j]),forearm_twist=float(c['twist'][i,j]),wrist=float(c['wrist_deg'][i,j]),shaft_roll=float(rolls[i]))
 result.append(row)
(HERE/'carry_probe.json').write_text(json.dumps(result,indent=2)+'\n');print('## probe',result,flush=True)
