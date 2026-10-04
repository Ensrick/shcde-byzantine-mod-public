"""Lean-back, accelerated forward throw and complete recovery from frozen R79."""
import bpy,json,sys,math,hashlib
import numpy as np
from pathlib import Path
from types import SimpleNamespace
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
OUT=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-javelin-r80');OUT.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate')]
import common as h
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=json.loads((HERE.parent/'javelin_start_wider_r79/manifest.json').read_text())
assert sha(bpy.data.filepath)==source['sha256']
rig=bpy.data.objects[source['rig']];scene=bpy.context.scene;ps=rig.pose.bones
action=bpy.data.actions[source['action']];socket=Matrix(source['overhand_socket_hand_local'])
samples=[]
for f in range(1,98):
 h.c.ac.play(rig,action);scene.frame_set(f);bpy.context.view_layer.update()
 samples.append({'basis':{n:(p.rotation_quaternion.copy(),p.location.copy(),p.scale.copy()) for n,p in ps.items()},'shaft':(rig.matrix_world@ps['hand_r'].matrix@socket).copy(),'shoulder':(rig.matrix_world@ps['upperarm_r'].head).copy(),'left_matrices':{n:ps[n].matrix.copy() for n in ('upperarm_l','lowerarm_l','hand_l')},'left_wrist':ps['hand_l'].head.copy()})
donor=bpy.data.actions['R75_Original_OverhandThrow_Retarget'];donor_up={}
for f in range(8,19):
 h.c.ac.play(rig,donor);scene.frame_set(f);bpy.context.view_layer.update();donor_up[f]=ps['upperarm_r'].rotation_quaternion.copy()
ctx=SimpleNamespace(rig=rig,scene=scene);rest=h.b2.arm_rest(rig,'r')
left_rest=h.b2.arm_rest(rig,'l')
inv=rig.matrix_world.inverted();invR=h.b2._np(inv.to_3x3().normalized());C=h.b2._np(socket.to_3x3());offset=np.array(socket.translation)
arm_names=('upperarm_r','lowerarm_r','hand_r');spines=('spine_01','spine_02','spine_03')
geometry={n:h.geometry_signature(bpy.data.objects[n]) for n in source['geometry']}
changed_paths={f'pose.bones["{n}"].rotation_quaternion' for n in arm_names+spines+('upperarm_l','lowerarm_l','hand_l')}
protected={(c.data_path,c.array_index):[float(v) for p in c.keyframe_points for v in p.co] for c in h.c.ac.channelbag(action).fcurves if c.data_path not in changed_paths}
def smooth(t):
 t=max(0,min(1,t));return t*t*(3-2*t)
def curve(f,knots):
 x=np.array([k[0] for k in knots],float);y=np.array([k[1] for k in knots],float);d=np.diff(y)/np.diff(x);m=np.zeros(len(x))
 for i in range(1,len(x)-1):
  if d[i-1]*d[i]>0:
   h0=x[i]-x[i-1];h1=x[i+1]-x[i];w1=2*h1+h0;w2=h1+2*h0;m[i]=(w1+w2)/(w1/d[i-1]+w2/d[i])
 i=max(0,min(len(x)-2,int(np.searchsorted(x,f)-1)));t=(f-x[i])/(x[i+1]-x[i]);dt=x[i+1]-x[i]
 return (2*t**3-3*t*t+1)*y[i]+(t**3-2*t*t+t)*dt*m[i]+(-2*t**3+3*t*t)*y[i+1]+(t**3-t*t)*dt*m[i+1]
lean_knots=[(1,0),(18,-3),(30,-10),(38,-12),(44,-9),(50,2),(58,18),(66,17),(78,4),(97,0)]
def reset(f):
 rig.animation_data_clear()
 for n,(q,l,s) in samples[f-1]['basis'].items():ps[n].rotation_quaternion=q;ps[n].location=l;ps[n].scale=s
 bpy.context.view_layer.update()
 tilt=curve(f,lean_knots);axis=h.b2.torso_frame(ctx)['lat'].copy()
 for n,w in zip(spines,(.35,.40,.25)):h.c.b1.rotate_local(rig,n,axis,math.radians(tilt)*w)
 return tilt
def solve(f,target,axis,prior,prev):
 torso=h.b2.torso_frame(ctx);out=-np.array(torso['lat']);shoulder=np.array(ps['upperarm_r'].head)
 xref=(rig.matrix_world@ps['hand_r'].matrix@socket).to_3x3().col[0].normalized()
 rolls=np.arange(-90,90.01,1);rots=h.b2.shaft_frames(np.array([list(axis)]),rolls,np.array([list(xref)]))[0]
 hr=invR@rots@C.T;wr=np.array(inv@target)-hr@offset
 c=h.b2.arm_candidates(rest,shoulder,wr,hr,out,torso,np.arange(-180,180.01,1),twist_max=90,mats=True)
 y0=prior[:,1];z0=prior[:,2];y=c['r_up'][...,1];cross=np.cross(y0,y);dot=y@y0
 z=z0+np.cross(cross,z0)+np.cross(cross,np.cross(cross,z0))/np.maximum(1+dot,1e-7)[...,None]
 axial=np.degrees(np.arctan2(np.sum(np.cross(z,c['r_up'][...,2])*y,axis=-1),np.sum(z*c['r_up'][...,2],axis=-1)))
 turn=np.degrees(np.arccos(np.clip((np.sum(c['r_up']*prior,axis=(-1,-2))-1)/2,-1,1)))
 elbow=shoulder+y*rest['a'];side=(elbow-shoulder)@out;height=wr[:,None,2]-elbow[...,2]
 valid=(c['short']<.0002)&(c['bend']>=8)&(c['bend']<=135)&(c['pen']<.01)&(np.abs(axial)<=30)&(turn<=100)&(side>=.035*(1-smooth((f-38)/10)))
 if f<=58:valid&=c['wrist_deg']<=25
 if f<58:valid&=height>=.015
 if not valid.any():
  diagnostic={'frame':f,'target':list(target),'shoulder':list(rig.matrix_world@ps['upperarm_r'].head),'wrist_min':float(c['wrist_deg'].min()),'reach_shortfall_min':float(c['short'].min()),'valid_without_axial':int(((c['short']<.0002)&(c['bend']<=135)&(c['wrist_deg']<=25)&(c['pen']<.01)).sum()),'min_axial_at_other_bounds':float(np.min(np.where((c['short']<.0002)&(c['bend']>=8)&(c['bend']<=135)&(c['wrist_deg']<=25)&(c['pen']<.01)&(turn<=100)&(side>=.035)&(height>=.015),np.abs(axial),np.inf))),'min_full_turn_at_axial_bound':float(np.min(np.where((c['short']<.0002)&(c['bend']>=8)&(c['bend']<=135)&(c['wrist_deg']<=25)&(c['pen']<.01)&(np.abs(axial)<=30),turn,np.inf)))}
  (HERE/'failed_target.json').write_text(json.dumps(diagnostic,indent=2));raise ValueError(diagnostic)
 cost=c['wrist_deg']*.7+turn*.5+np.abs(axial)*.4+np.abs(rolls)[:,None]*.6
 if prev:
  hand_step=np.degrees(np.arccos(np.clip((np.sum(hr*prev['hand_rot'],axis=(-1,-2))-1)/2,-1,1)))
  if f<=58:valid&=hand_step[:,None]<=12
  cost+=hand_step[:,None]*2
  for key in ('r_up','r_lo'):cost+=np.degrees(np.arccos(np.clip((np.sum(c[key]*prev[key],axis=(-1,-2))-1)/2,-1,1)))*2
 assert valid.any(),('No continuous grip branch',f)
 i,j=np.unravel_index(np.where(valid,cost,np.inf).argmin(),valid.shape)
 val={'r_up':c['r_up'][i,j],'r_lo':c['r_lo'][i,j],'hand_rot':hr[i]}
 if f>58:
  residual=Matrix((rest['C'].T@release_wrist).tolist()).to_quaternion().slerp(Quaternion((1,0,0,0)),smooth((f-58)/6))
  val['hand_rot']=val['r_lo']@rest['C']@h.b2._np(residual.to_matrix())
 h.b2.apply_arm(ctx,'r',val)
 return val,{'wrist_deg':float(c['wrist_deg'][i,j]),'bend_deg':float(c['bend'][i,j]),'extra_axial_turn_deg':float(axial[i,j]),'upperarm_change_deg':float(turn[i,j]),'elbow_out_m':float(side[i,j]),'shaft_roll_deg':float(rolls[i])}
def preserve_guard(f):
 base=samples[f-1];mat=base['left_matrices']
 # Preserve the original entire arm's world orientation, allowing translation
 # with its shoulder. This keeps the shield and spare javelins upright without
 # forcing a fixed world wrist target through the leaning torso.
 val={'r_up':h.b2._np(mat['upperarm_l'].to_3x3().normalized()),'r_lo':h.b2._np(mat['lowerarm_l'].to_3x3().normalized()),'hand_rot':h.b2._np(mat['hand_l'].to_3x3().normalized())}
 original_shoulder=mat['upperarm_l'].translation
 shifted_wrist=base['left_wrist']+(ps['upperarm_l'].head-original_shoulder)
 h.b2.apply_arm(ctx,'l',val)
 err=(ps['hand_l'].head-shifted_wrist).length;assert err<.00001,('Guard translation differs',f,err)
 return {'incremental_wrist_deg':0,'translated_source_wrist_error_m':err}
aim=Vector(source['trajectory']);rows=[];keys={};last={};prev=None;recovery=None;release_wrist=None
jav=bpy.data.objects['Vanguard_Javelin_Throw'];jav.animation_data_clear();release=None
for f in range(1,98):
 tilt=reset(f);base=samples[f-1];shoulder=rig.matrix_world@ps['upperarm_r'].head
 shifted=base['shaft'].translation+(shoulder-base['shoulder'])
 progress=max(0,min(1,(f-38)/20))**2
 target=shifted.lerp(shoulder+Vector((-.18,-.14,.30)),progress)
 axis=base['shaft'].to_3x3().col[2].normalized()
 metrics={'phase':'protected lift'}
 if 18<=f<=72:
  if f>58:
   target=shoulder+Vector((-.18,-.14,.30)).lerp(Vector((-.16,-.28,-.23)),smooth((f-58)/14))
   axis=aim.slerp(Vector((0,-.8,-.6)).normalized(),smooth((f-58)/14))
  # Use the human-authored throwing upper-arm motion as the phase reference,
  # rather than restricting a full throw to the old held-arm orientation.
  phase=8+2*progress if f<=58 else 10+6*smooth((f-58)/14)
  i=min(18,int(phase));j=min(18,i+1);dq=donor_up[i].slerp(donor_up[j],phase-i)
  delta=donor_up[8].inverted()@dq
  original=ps['upperarm_r'].rotation_quaternion.copy()
  ps['upperarm_r'].rotation_quaternion=original@delta;bpy.context.view_layer.update()
  prior=h.b2._np(ps['upperarm_r'].matrix.to_3x3().normalized())
  ps['upperarm_r'].rotation_quaternion=original;bpy.context.view_layer.update()
  prev,metrics=solve(f,target,axis,prior,prev)
  if f==58:release_wrist=h.b2._np(ps['lowerarm_r'].matrix.to_3x3().normalized()).T@h.b2._np(ps['hand_r'].matrix.to_3x3().normalized())
  if f==72:recovery={n:ps[n].rotation_quaternion.copy() for n in arm_names}
 elif f>72:
  t=smooth((f-72)/25)
  for n in arm_names:ps[n].rotation_quaternion=recovery[n].slerp(samples[0]['basis'][n][0],t)
  metrics={'phase':'complete recovery to protected carry'}
 guard=preserve_guard(f)
 for n,q in source['fingers'].items():ps[n].rotation_quaternion=Quaternion(q)
 bpy.context.view_layer.update();palm=rig.matrix_world@ps['hand_r'].matrix@socket
 if f<58:jav.matrix_world=palm
 else:
  if release is None:release=palm.copy()
  flight=release.copy();dt=(f-58)/40;flight.translation+=aim*(4.0*dt)+Vector((0,0,-.5*9.81*dt*dt));jav.matrix_world=flight
 jav.hide_render=f>=62
 for prop in ('location','rotation_quaternion','scale','hide_render'):jav.keyframe_insert(prop,frame=f)
 for n,p in ps.items():
  q=p.rotation_quaternion.copy()
  if n in last:q.make_compatible(last[n])
  last[n]=q.copy()
  for field,values in [('rotation_quaternion',q),('location',p.location),('scale',p.scale)]:
   for i,v in enumerate(values):keys.setdefault((f'pose.bones["{n}"].{field}',i),[]).extend((f,v))
 rows.append({'frame':f,'added_torso_pitch_deg':tilt,'forward_progress':progress,'hand_target':list(target),'actual_grip':list(palm.translation),'right_arm':metrics,'guard':guard})
 if f%16==1:print('## R80 lean and throw solved',f,flush=True)
keys.update(protected)
for c in h.c.ac.channelbag(action).fcurves:
 if c.data_path in changed_paths:
  values=keys[(c.data_path,c.array_index)]
  for p in c.keyframe_points:
   f=int(p.co.x)
   if f in (1,97):values[(f-1)*2+1]=float(p.co.y)
new=h.c.ac.write_keys('Vanguard_R80_Lean_Back_Forward_Throw',rig,keys);h.c.ac.play(rig,new)
scene.frame_set(38);bpy.context.view_layer.update()
out=OUT/'vanguard_lean_throw_r80.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
assert all(h.geometry_signature(bpy.data.objects[n])==s for n,s in geometry.items())
m={k:source[k] for k in ('appearance_source_scene','appearance_source_sha256','rig','frames','fps','duration_seconds','release_frame','trajectory','motion_source','fingers','overhand_socket_hand_local')}
m.update(scene=str(out),sha256=sha(out),source_scene=source['scene'],source_sha256=source['sha256'],action=new.name,geometry=geometry,rows=rows,lean_knots=lean_knots,raw_render_root=str(OUT),flight_preview_frames=[58,61],flight_note='Offline preview trajectory only; not game projectile logic',status='Complete lean-back throw candidate built; checks and visual review pending',author_review='pending',installed_in_game=False,pending=['Motion review','Native-control migration and sprites after approval'])
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('## R80 full throw saved',flush=True)
