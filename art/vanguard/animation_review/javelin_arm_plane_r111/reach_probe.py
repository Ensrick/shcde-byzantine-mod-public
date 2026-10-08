"""Determine reachable outward/back elbow poses without widening joint bounds."""
import bpy,sys,json,numpy as np
from pathlib import Path
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3];sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
rig=bpy.data.objects['Vanguard_R73_Original_Motion_Review_Rig'];h.c.ac.play(rig,bpy.data.actions['Vanguard_R110_Braced_Throw_Recovery']);bpy.context.scene.frame_set(38);bpy.context.view_layer.update();p=rig.pose.bones;ctx=SimpleNamespace(rig=rig);t=h.b2.torso_frame(ctx);out=-np.array(t['lat']);front=-np.array(t['dep']);up=np.array(t['axis']);S=np.array(p['upperarm_r'].head);rest=h.b2.arm_rest(rig,'r');inv=rig.matrix_world.inverted();palm=bpy.data.objects['R84_Right_Palm_Javelin_Socket'].matrix_world;local=p['hand_r'].matrix.inverted()@inv@palm;C=h.b2._np(local.to_3x3().normalized());off=np.array(local.translation);rolls=np.arange(-180,181,3)
rots=h.b2.shaft_frames(np.array([list(palm.to_3x3().col[2].normalized())]),rolls,np.array([list(palm.to_3x3().col[0].normalized())]))[0];hr=h.b2._np(inv.to_3x3().normalized())@rots@C.T;rows=[]
for x in (.28,.32,.36,.40):
 for y in (-.10,-.05,0,.05):
  for z in (.20,.25,.30):
   target=S+out*x+front*y+up*z;c=h.b2.arm_candidates(rest,S,target-hr@off,hr,out-front*.5,t,np.arange(-180,181,3),twist_max=75,mats=True);E=S+c['r_up'][...,1]*rest['a'];ef=(E-S)@front;eo=(E-S)@out;eu=(E-S)@up
   valid=(c['short']<.0002)&(c['bend']>=8)&(c['bend']<=140)&(c['wrist_deg']<=25)&(c['pen']<.01)&(eo>.15)
   if valid.any():
    cost=ef*2000+c['wrist_deg']+np.abs(rolls[:,None])*.04;i,j=np.unravel_index(np.where(valid,cost,np.inf).argmin(),valid.shape);rows.append({'palm':[x,y,z],'elbow':[float(eo[i,j]),float(ef[i,j]),float(eu[i,j])],'wrist':float(c['wrist_deg'][i,j]),'roll':float(rolls[i]),'twist':float(c['twist'][i,j])})
rows.sort(key=lambda r:r['elbow'][1]);(HERE/'reach_probe.json').write_text(json.dumps(rows,indent=2)+'\n')
for row in rows[:15]:print('## reachable',row,flush=True)
