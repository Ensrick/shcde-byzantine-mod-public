"""Rebuild loaded arm from near-release reference, not unconstrained shoulder roll."""
import bpy,json,sys,math,hashlib
import numpy as np
from pathlib import Path
from types import SimpleNamespace
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate'),str(REPO/'art/tools')]
import common as h
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=json.loads((HERE.parent/'javelin_overhand_r76/manifest.json').read_text())
assert sha(bpy.data.filepath)==old['sha256']
rig=bpy.data.objects[old['rig']];scene=bpy.context.scene;ps=rig.pose.bones;h.c.ac.play(rig,bpy.data.actions[old['action']])
arm_names=('upperarm_r','lowerarm_r','hand_r')
scene.frame_set(1);bpy.context.view_layer.update();carry={n:ps[n].rotation_quaternion.copy() for n in arm_names}
scene.frame_set(57);bpy.context.view_layer.update();anchor={n:ps[n].rotation_quaternion.copy() for n in arm_names};shaft_x=bpy.data.objects['Vanguard_Javelin_Throw'].matrix_world.to_3x3().col[0].normalized().copy()
source=json.loads((HERE.parent/'javelin_backswing_r75/manifest.json').read_text());assert sha(source['scene'])==source['sha256'];bpy.ops.wm.open_mainfile(filepath=source['scene'])
rig=bpy.data.objects[source['rig']];scene=bpy.context.scene;ps=rig.pose.bones;action=bpy.data.actions[source['action']];samples=[]
for f in range(1,98):
 h.c.ac.play(rig,action);scene.frame_set(f);bpy.context.view_layer.update()
 samples.append({'basis':{n:(p.rotation_quaternion.copy(),p.location.copy(),p.scale.copy()) for n,p in ps.items()},'grip':h.palm(rig).copy()})
donor=bpy.data.actions['R75_Original_OverhandThrow_Retarget'];donor_arms={}
for f in range(12,19):
 h.c.ac.play(rig,donor);scene.frame_set(f);bpy.context.view_layer.update();donor_arms[f]={n:ps[n].rotation_quaternion.copy() for n in arm_names}
ctx=SimpleNamespace(rig=rig,scene=scene);rest=h.b2.arm_rest(rig,'r');inv=rig.matrix_world.inverted();invR=h.b2._np(inv.to_3x3().normalized())
socket=h.b2.L(h.c.PALM)@Matrix.Rotation(math.pi,4,'Y');C=h.b2._np(socket.to_3x3());offset=np.asarray(socket.translation)
geometry={n:h.geometry_signature(bpy.data.objects[n]) for n in source['geometry']}
def reset(f):
 rig.animation_data_clear()
 for n,(q,l,s) in samples[f-1]['basis'].items():ps[n].rotation_quaternion=q;ps[n].location=l;ps[n].scale=s
 bpy.context.view_layer.update()
def smooth(t):
 t=max(0,min(1,t));return t*t*(3-2*t)
def solve(f,prev=None):
 reset(f)
 for n,q in anchor.items():ps[n].rotation_quaternion=q
 bpy.context.view_layer.update();prior=h.b2._np(ps['upperarm_r'].matrix.to_3x3().normalized());target=h.palm(rig).translation.copy()
 rots=h.b2.shaft_frames(np.array([list(samples[f-1]['grip'].to_3x3().col[2].normalized())]),np.arange(-90,91,2),np.array([list(shaft_x)]))[0]
 hr=invR@rots@C.T;wr=np.asarray(inv@target)-hr@offset
 c=h.b2.arm_candidates(rest,np.asarray(ps['upperarm_r'].head),wr,hr,np.array((-.7,.3,.4)),h.b2.torso_frame(ctx),np.arange(-180,181,2),twist_max=90,mats=True)
 y0=prior[:,1];z0=prior[:,2];y=c['r_up'][...,1];cross=np.cross(y0,y);dot=y@y0
 z=z0+np.cross(cross,z0)+np.cross(cross,np.cross(cross,z0))/np.maximum(1+dot,1e-7)[...,None];cz=c['r_up'][...,2]
 axial=np.degrees(np.arctan2(np.sum(np.cross(z,cz)*y,axis=-1),np.sum(z*cz,axis=-1)))
 elbow=np.asarray(ps['upperarm_r'].head)+y*rest['a'];height=wr[:,None,2]-elbow[...,2]
 turn=np.degrees(np.arccos(np.clip((np.sum(c['r_up']*prior,axis=(-1,-2))-1)/2,-1,1)))
 valid=(c['short']<.0002)&(c['bend']>=8)&(c['bend']<=135)&(c['wrist_deg']<=25)&(c['pen']<.01)&(np.abs(axial)<=15)&(height>=.025)&(turn<=30)
 assert valid.any(),('R77 loaded arm infeasible',f)
 cost=turn*3+c['wrist_deg']+.05*np.abs(c['twist'])+.1*np.abs(axial)
 if prev:
  for n in ('r_up','r_lo'):
   cost+=np.degrees(np.arccos(np.clip((np.sum(c[n]*prev[n],axis=(-1,-2))-1)/2,-1,1)))*2
 i,j=np.unravel_index(np.where(valid,cost,np.inf).argmin(),valid.shape);val={'r_up':c['r_up'][i,j],'r_lo':c['r_lo'][i,j],'hand_rot':hr[i]};h.b2.apply_arm(ctx,'r',val)
 return {n:ps[n].rotation_quaternion.copy() for n in arm_names},val,{'shoulder_axial_delta_deg':float(axial[i,j]),'shoulder_full_delta_deg':float(turn[i,j]),'wrist_deg':float(c['wrist_deg'][i,j]),'elbow_below_wrist_m':float(height[i,j]),'forearm_twist_deg':float(c['twist'][i,j]),'shaft_roll_deg':float(np.arange(-90,91,2)[i])}
loaded={};prev=None
for f in range(18,58):
 q,prev,metrics=solve(f,prev);loaded[f]=(q,metrics)
rows=[];keys={};last={};jav=bpy.data.objects['Vanguard_Javelin_Throw'];jav.animation_data_clear()
for f in range(1,98):
 reset(f)
 if f<18:
  t=smooth((f-1)/17);arm={n:carry[n].slerp(loaded[18][0][n],t) for n in arm_names};metrics={'phase':'entry'}
 elif f<=57:arm,metrics=loaded[f]
 else:
  # Retain the human donor's coordinated follow-through, applied as a small
  # local motion layer on the near-release equipped pose, then recover fully.
  phase=12+6*smooth((f-57)/11);p0=int(phase);p1=min(18,p0+1);t=phase-p0
  rec=smooth((f-68)/29);weight=.45*math.sin(math.pi*smooth((f-57)/40))
  arm={}
  for n in arm_names:
   dq=donor_arms[p0][n].slerp(donor_arms[p1][n],t);delta=donor_arms[12][n].inverted()@dq
   followed=loaded[57][0][n]@Quaternion((1,0,0,0)).slerp(delta,weight)
   arm[n]=followed.slerp(carry[n],rec)
  metrics={'phase':'human-reference follow-through and complete recovery'}
 for n,q in arm.items():ps[n].rotation_quaternion=q
 for n,q in source['fingers'].items():ps[n].rotation_quaternion=Quaternion(q)
 bpy.context.view_layer.update();jav.matrix_world=rig.matrix_world@ps['hand_r'].matrix@socket;jav.hide_render=f>=58
 for prop in ('location','rotation_quaternion','scale','hide_render'):jav.keyframe_insert(prop,frame=f)
 for n,p in ps.items():
  q=p.rotation_quaternion.copy()
  if n in last:q.make_compatible(last[n])
  last[n]=q.copy()
  for field,values in [('rotation_quaternion',q),('location',p.location),('scale',p.scale)]:
   for i,v in enumerate(values):keys.setdefault((f'pose.bones["{n}"].{field}',i),[]).extend((f,v))
 rows.append({'frame':f,'arm':metrics})
action=h.c.ac.write_keys('Vanguard_R77_Forearm_Throw',rig,keys);h.c.ac.play(rig,action);scene.frame_set(40);bpy.context.view_layer.update();out=HERE/'vanguard_forearm_throw_r77.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
assert all(h.geometry_signature(bpy.data.objects[n])==s for n,s in geometry.items())
record={k:source[k] for k in ('appearance_source_scene','appearance_source_sha256','rig','frames','fps','duration_seconds','release_frame','trajectory','motion_source','fingers')};record.update(scene=str(out),sha256=sha(out),source_scene=source['scene'],source_sha256=source['sha256'],rejected_source_scene=old['scene'],rejected_source_sha256=old['sha256'],action=action.name,geometry=geometry,rows=rows,overhand_socket_hand_local=[list(r) for r in socket],status='Separate shoulder-roll-constrained complete candidate; saved checks and visual review pending',author_review='pending',installed_in_game=False)
(HERE/'manifest.json').write_text(json.dumps(record,indent=2));print('## R77 complete action saved',flush=True)
