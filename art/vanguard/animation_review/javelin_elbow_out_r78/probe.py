"""Outward elbow guide with unchanged shaft target and original hand geometry."""
import bpy,json,sys,hashlib,math
import numpy as np
from pathlib import Path
from types import SimpleNamespace
from mathutils import Matrix
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate')]
import common as h
m=json.loads((HERE.parent/'javelin_forearm_r77/manifest.json').read_text());assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==m['sha256'];rig=bpy.data.objects[m['rig']];scene=bpy.context.scene;ps=rig.pose.bones;h.c.ac.play(rig,bpy.data.actions[m['action']]);ctx=SimpleNamespace(rig=rig,scene=scene);rest=h.b2.arm_rest(rig,'r');inv=rig.matrix_world.inverted();invR=h.b2._np(inv.to_3x3().normalized());socket=Matrix(m['overhand_socket_hand_local']);C=h.b2._np(socket.to_3x3());offset=np.array(socket.translation)
reports=[]
for f in (18,30,40,52,57):
 scene.frame_set(f);bpy.context.view_layer.update();prior=h.b2._np(ps['upperarm_r'].matrix.to_3x3().normalized());elbow0=np.array(ps['lowerarm_r'].head);frame=rig.matrix_world@ps['hand_r'].matrix@socket;target=frame.translation;torso=h.b2.torso_frame(ctx);out=-np.array(torso['lat']);guide=elbow0+.055*out
 rots=h.b2.shaft_frames(np.array([list(frame.to_3x3().col[2].normalized())]),np.arange(-75,76,2),np.array([list(frame.to_3x3().col[0].normalized())]))[0];hr=invR@rots@C.T;wr=np.array(inv@target)-hr@offset
 c=h.b2.arm_candidates(rest,np.array(ps['upperarm_r'].head),wr,hr,out,h.b2.torso_frame(ctx),np.arange(-180,181,2),twist_max=90,mats=True)
 y0=prior[:,1];z0=prior[:,2];y=c['r_up'][...,1];cross=np.cross(y0,y);dot=y@y0;z=z0+np.cross(cross,z0)+np.cross(cross,np.cross(cross,z0))/np.maximum(1+dot,1e-7)[...,None];cz=c['r_up'][...,2]
 axial=np.degrees(np.arctan2(np.sum(np.cross(z,cz)*y,axis=-1),np.sum(z*cz,axis=-1)));turn=np.degrees(np.arccos(np.clip((np.sum(c['r_up']*prior,axis=(-1,-2))-1)/2,-1,1)))
 elbow=np.array(ps['upperarm_r'].head)+y*rest['a'];gain=(elbow-elbow0)@out;height=wr[:,None,2]-elbow[...,2]
 valid=(c['short']<.0002)&(c['bend']>=8)&(c['bend']<=135)&(c['wrist_deg']<=25)&(c['pen']<.01)&(np.abs(axial)<=25)&(turn<=35)&(height>=.025)
 if valid.any():
  cost=np.linalg.norm(elbow-guide,axis=-1)*1800+c['wrist_deg']*.2+np.abs(axial)*.1
  i,j=np.unravel_index(np.where(valid,cost,np.inf).argmin(),valid.shape);row={'frame':f,'outward_gain_m':float(gain[i,j]),'max_feasible_outward_gain_m':float(gain[valid].max()),'extra_shoulder_roll_deg':float(axial[i,j]),'wrist_deg':float(c['wrist_deg'][i,j]),'total_upperarm_change_deg':float(turn[i,j])}
 else:row={'frame':f,'valid':False}
 reports.append(row);print('## R78 elbow',row,flush=True)
(HERE/'probe.json').write_text(json.dumps(reports,indent=2))
