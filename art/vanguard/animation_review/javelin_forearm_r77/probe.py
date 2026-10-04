"""Explicit shoulder-roll constraint and freely rotating cylindrical shaft."""
import bpy,json,sys,math,hashlib
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate'),str(REPO/'art/tools')]
import common as h
accepted=json.loads((HERE.parent/'javelin_overhand_r76/manifest.json').read_text())
bpy.ops.wm.open_mainfile(filepath=accepted['scene']);ar=bpy.data.objects[accepted['rig']];h.c.ac.play(ar,bpy.data.actions[accepted['action']]);bpy.context.scene.frame_set(57);bpy.context.view_layer.update()
anchor_arm={n:ar.pose.bones[n].rotation_quaternion.copy() for n in ('upperarm_r','lowerarm_r','hand_r')}
bpy.ops.wm.open_mainfile(filepath=str(HERE.parent/'javelin_backswing_r75/vanguard_backstep_javelin_r75.blend'))
m=json.loads((HERE.parent/'javelin_backswing_r75/manifest.json').read_text());rig=bpy.data.objects[m['rig']];scene=bpy.context.scene;ps=rig.pose.bones
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==m['sha256']
action=bpy.data.actions[m['action']];h.c.ac.play(rig,action)
rest=h.b2.arm_rest(rig,'r');ctx=SimpleNamespace(rig=rig,scene=scene)
inv=rig.matrix_world.inverted();invR=h.b2._np(inv.to_3x3().normalized())
socket=h.b2.L(h.c.PALM)@Matrix.Rotation(math.pi,4,'Y');C=h.b2._np(socket.to_3x3());offset=np.asarray(socket.translation)
scene.frame_set(57);bpy.context.view_layer.update();anchor=h.palm(rig).to_3x3().col[0].normalized()
reports=[]
for f in (1,8,18,30,40,52,57,66,72):
 scene.frame_set(f);bpy.context.view_layer.update();orig=h.palm(rig);original={n:ps[n].rotation_quaternion.copy() for n in anchor_arm}
 for n,q in anchor_arm.items():ps[n].rotation_quaternion=q
 bpy.context.view_layer.update();prior=ps['upperarm_r'].matrix.to_3x3().normalized();target=h.palm(rig).translation.copy()
 for n,q in original.items():ps[n].rotation_quaternion=q
 bpy.context.view_layer.update()
 v=min(1,max(0,(f-42)/16));v=v*v*(3-2*v)
 if f>58:
  w=min(1,(f-58)/14);v*=1-w*w*(3-2*w)
 # Target is derived from the near-release arm in the current torso frame.
 rots=h.b2.shaft_frames(np.array([list(orig.to_3x3().col[2].normalized())]),np.arange(-180,181,3),np.array([list(anchor)]))[0]
 hr=invR@rots@C.T;wr=np.asarray(inv@target)-hr@offset
 c=h.b2.arm_candidates(rest,np.asarray(ps['upperarm_r'].head),wr,hr,np.array((-.7,.3,.4)),h.b2.torso_frame(ctx),np.arange(-180,181,3),twist_max=90,mats=True)
 # Transport the reference upper-arm frame to each candidate bone direction;
 # remaining roll is the actual extra shoulder axial twist, not abduction.
 y0=np.asarray(prior.col[1]);z0=np.asarray(prior.col[2]);y=c['r_up'][...,1];cross=np.cross(y0,y);dot=y@y0
 z=z0+np.cross(cross,z0)+np.cross(cross,np.cross(cross,z0))/np.maximum(1+dot,1e-7)[...,None]
 cz=c['r_up'][...,2];axial=np.degrees(np.arctan2(np.sum(np.cross(z,cz)*y,axis=-1),np.sum(z*cz,axis=-1)))
 elbow=np.asarray(ps['upperarm_r'].head)+y*rest['a'];height=wr[:,None,2]-elbow[...,2]
 valid=(c['short']<.0002)&(c['bend']>=8)&(c['bend']<=135)&(c['wrist_deg']<=25)&(c['pen']<.01)&(np.abs(axial)<=30)
 if 18<=f<=57:valid&=height>=.025
 turn=np.degrees(np.arccos(np.clip((np.sum(c['r_up']*np.asarray(prior),axis=(-1,-2))-1)/2,-1,1)))
 cost=turn*3+c['wrist_deg']+.05*np.abs(c['twist'])+.1*np.abs(axial)
 if valid.any():
  i,j=np.unravel_index(np.where(valid,cost,np.inf).argmin(),valid.shape)
  row={'frame':f,'valid':True,'shoulder_axial_delta_deg':float(axial[i,j]),'shoulder_full_delta_deg':float(turn[i,j]),'wrist_deg':float(c['wrist_deg'][i,j]),'elbow_below_wrist_m':float(height[i,j]),'forearm_twist':float(c['twist'][i,j]),'shaft_roll_deg':float(np.arange(-180,181,3)[i]),'r_up':c['r_up'][i,j].tolist(),'r_lo':c['r_lo'][i,j].tolist(),'hand_rot':hr[i].tolist()}
 else:row={'frame':f,'valid':False,'valid_before_shoulder_constraint':int(((c['short']<.0002)&(c['wrist_deg']<=25)&(c['pen']<.01)).sum())}
 reports.append(row);print('## R77 probe', {k:v for k,v in row.items() if k not in ('r_up','r_lo','hand_rot')},flush=True)
(HERE/'probe.json').write_text(json.dumps(reports,indent=2))
