"""R75 grip correction: explicit overhand roll, complete-arm solve, no finger edits."""
import bpy,json,sys,math,hashlib
import numpy as np
from pathlib import Path
from types import SimpleNamespace
from mathutils import Vector,Quaternion,Matrix
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate'),str(REPO/'art/tools')]
import common as h,gear_kit as gk
source=json.loads((HERE.parent/'javelin_backswing_r75/manifest.json').read_text());scene=bpy.context.scene;rig=bpy.data.objects[source['rig']];ps=rig.pose.bones
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(bpy.data.filepath)==source['sha256'];old=bpy.data.actions[source['action']]
samples=[]
for f in range(1,98):
 h.c.ac.play(rig,old);scene.frame_set(f);bpy.context.view_layer.update()
 samples.append({'basis':{n:(p.rotation_quaternion.copy(),p.location.copy(),p.scale.copy()) for n,p in ps.items()},'grip':h.palm(rig).copy()})
ctx=SimpleNamespace(rig=rig,scene=scene,finger_pose={n:Quaternion(q) for n,q in source['fingers'].items()});rest=h.b2.arm_rest(rig,'r');inv=rig.matrix_world.inverted();invR=h.b2._np(inv.to_3x3().normalized());socket=h.b2.L(h.c.PALM)@Matrix.Rotation(math.pi,4,'Y');C=h.b2._np(socket.to_3x3());offset=np.asarray(socket.translation)
geometry={n:h.geometry_signature(bpy.data.objects[n]) for n in source['geometry']};keys={};last={};rows=[];previous=None;initial=None;recover=None
jav=bpy.data.objects['Vanguard_Javelin_Throw'];jav.animation_data_clear();jav.hide_viewport=False
def reset(f):
 rig.animation_data_clear()
 for n,(q,l,s) in samples[f-1]['basis'].items():ps[n].rotation_quaternion=q;ps[n].location=l;ps[n].scale=s
 bpy.context.view_layer.update()
def solve(grip):
 hr=invR@h.b2._np(grip.to_3x3().normalized())@C.T;requested=grip.translation.copy()
 def evaluate(target):
  wr=np.asarray(inv@target)-hr@offset
  c=h.b2.arm_candidates(rest,np.asarray(ps['upperarm_r'].head),wr[None,:],hr[None,:,:],np.array((-.7,.3,.4)),h.b2.torso_frame(ctx),np.arange(-180,181,2),twist_max=90,mats=True)
  valid=(c['short']<.0002)&(c['bend']>=8)&(c['bend']<=135)&(c['wrist_deg']<=25)&(c['pen']<.01)
  return c,valid
 cand,valid=evaluate(requested);target=requested
 if not valid.any():
  directions=[Vector(d).normalized() for d in [(0,0,1),(0,0,-1),(-1,0,0),(1,0,0),(0,1,0),(0,-1,0),(-1,1,0),(1,1,0),(0,1,1),(0,-1,1),(-1,0,1),(1,0,1)]]
  for distance in (.025,.05,.075,.10,.125):
   feasible=[]
   for d in directions:
    t=requested+d*distance;c,v=evaluate(t)
    if v.any():feasible.append((float(c['wrist_deg'][v].min()),t,c,v))
   if feasible:
    _,target,cand,valid=min(feasible,key=lambda x:x[0]);break
 if not valid.any():
  detail={'frame':f,'requested_grip':list(requested),'roll_radians':roll,'wrist_min':float(cand['wrist_deg'].min()),'short_min':float(cand['short'].min())};(HERE/'failed_target.json').write_text(json.dumps(detail,indent=2));raise ValueError(detail)
 score=cand['wrist_deg']*3+np.abs(cand['swivel'])*.12+np.abs(cand['twist'])*.05+cand['pen']*2000
 if previous:
  for n in ('r_up','r_lo'):score+=4*np.degrees(np.arccos(np.clip((np.sum(cand[n]*previous[n],axis=(-1,-2))-1)/2,-1,1)))
 i,j=np.unravel_index(np.where(valid,score,np.inf).argmin(),score.shape);val={'r_up':cand['r_up'][i,j],'r_lo':cand['r_lo'][i,j],'hand_rot':hr};h.b2.apply_arm(ctx,'r',val)
 return val,{'wrist_deg':float(cand['wrist_deg'][i,j]),'elbow_bend_deg':float(cand['bend'][i,j]),'forearm_twist_deg':float(cand['twist'][i,j]),'target_correction_m':(target-requested).length,'actual_target':list(target)}
for f in range(1,98):
 reset(f);roll=math.pi;desired=samples[f-1]['grip'].copy()
 # The flipped, undirected shaft channel changes which side of the pole the
 # wrist occupies. Retract the release target smoothly rather than stretch the
 # elbow or add a wrist kink to reach the previous underhand endpoint.
 v=min(1,max(0,(f-42)/16));v=v*v*(3-2*v)
 if f>58:
  w=min(1,(f-58)/14);v*=1-w*w*(3-2*w)
 desired.translation.y+=.18*v
 if f<=72:
  previous,metrics=solve(desired);arm={n:ps[n].rotation_quaternion.copy() for n in h.c.b1.ARMS['r']}
  if f==1:initial=arm
  if f==72:recover=arm
 else:
  t=(f-72)/25;t=t*t*(3-2*t)
  for n in h.c.b1.ARMS['r']:ps[n].rotation_quaternion=recover[n].slerp(initial[n],t)
  metrics={'recovery':'whole-chain return to initial carry pose'}
 for n,q in ctx.finger_pose.items():ps[n].rotation_quaternion=q
 bpy.context.view_layer.update();grip=rig.matrix_world@ps['hand_r'].matrix@socket;jav.matrix_world=grip;jav.hide_render=f>=58
 for prop in ('location','rotation_quaternion','scale','hide_render'):jav.keyframe_insert(prop,frame=f)
 for n,p in ps.items():
  q=p.rotation_quaternion.copy()
  if n in last:q.make_compatible(last[n])
  last[n]=q.copy()
  for field,values in [('rotation_quaternion',q),('location',p.location),('scale',p.scale)]:
   for i,v in enumerate(values):keys.setdefault((f'pose.bones["{n}"].{field}',i),[]).extend((f,v))
 rows.append({'frame':f,'grip_channel_turn_deg':math.degrees(roll),'actual_grip':list(grip.translation),'shaft_axis_error_deg':math.degrees(grip.to_3x3().col[2].normalized().angle(samples[f-1]['grip'].to_3x3().col[2].normalized())),'hand_channel_axis_dot_rejected':h.palm(rig).to_3x3().col[2].normalized().dot(samples[f-1]['grip'].to_3x3().col[2].normalized()),'hand_transverse_axis_dot_rejected':h.palm(rig).to_3x3().col[0].normalized().dot(samples[f-1]['grip'].to_3x3().col[0].normalized()),'arm':metrics})
 if f%16==1:print('## R76 grip solved',f,flush=True)
# Directed socket polarity catches the upside-down grip missed by R75's
# origin/undirected shaft checks. These assert the requested change, not artistry.
for row in rows[:57]:
 assert row['shaft_axis_error_deg']<.05,row
 assert row['hand_channel_axis_dot_rejected']<-.999,row
 assert row['hand_transverse_axis_dot_rejected']<-.999,row
action=h.c.ac.write_keys('Vanguard_R76_Overhand_Backstep_Throw',rig,keys);h.c.ac.play(rig,action);scene.frame_set(1);bpy.context.view_layer.update();out=HERE/'vanguard_overhand_javelin_r76.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
assert all(h.geometry_signature(bpy.data.objects[n])==s for n,s in geometry.items());assert sha(source['scene'])==source['sha256']
record={k:source[k] for k in ['appearance_source_scene','appearance_source_sha256','rig','frames','fps','duration_seconds','release_frame','trajectory','motion_source','fingers']};record.update({'scene':str(out),'sha256':sha(out),'source_scene':source['scene'],'source_sha256':source['sha256'],'action':action.name,'geometry':geometry,'rows':rows,'overhand_socket_hand_local':[list(r) for r in socket],'grip_polarity':'Shaft line unchanged; weapon points toward pinky side rather than index side. Hand/forearm turn over; no finger changes.','forearm_axial_turn_bound_deg':90,'status':'Overhand grip correction built; full saved-file checks and visual review pending','author_review':'pending','installed_in_game':False});(HERE/'manifest.json').write_text(json.dumps(record,indent=2));print('## R76 saved separate complete overhand candidate',flush=True)


