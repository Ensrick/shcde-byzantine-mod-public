"""Scoped outward elbow correction; preserve R78 grip target and original fingers."""
import bpy,json,sys,math,hashlib
import numpy as np
from pathlib import Path
from types import SimpleNamespace
from mathutils import Matrix,Quaternion
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate')]
import common as h
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=json.loads((HERE.parent/'javelin_elbow_out_r78/manifest.json').read_text());assert sha(bpy.data.filepath)==source['sha256']
rig=bpy.data.objects[source['rig']];scene=bpy.context.scene;ps=rig.pose.bones;action=bpy.data.actions[source['action']];samples=[]
socket=Matrix(source['overhand_socket_hand_local']);C=h.b2._np(socket.to_3x3());offset=np.array(socket.translation)
for f in range(1,98):
 h.c.ac.play(rig,action);scene.frame_set(f);bpy.context.view_layer.update()
 samples.append({'basis':{n:(p.rotation_quaternion.copy(),p.location.copy(),p.scale.copy()) for n,p in ps.items()},'frame':(rig.matrix_world@ps['hand_r'].matrix@socket).copy(),'elbow':np.array(ps['lowerarm_r'].head),'upper':h.b2._np(ps['upperarm_r'].matrix.to_3x3().normalized())})
ctx=SimpleNamespace(rig=rig,scene=scene);rest=h.b2.arm_rest(rig,'r');inv=rig.matrix_world.inverted();invR=h.b2._np(inv.to_3x3().normalized());arm_names=('upperarm_r','lowerarm_r','hand_r');geometry={n:h.geometry_signature(bpy.data.objects[n]) for n in source['geometry']}
def reset(f):
 rig.animation_data_clear()
 for n,(q,l,s) in samples[f-1]['basis'].items():ps[n].rotation_quaternion=q;ps[n].location=l;ps[n].scale=s
 bpy.context.view_layer.update()
def smooth(t):
 t=min(1,max(0,t));return t*t*(3-2*t)
def solve(f,prev=None):
 reset(f);base=samples[f-1];frame=base['frame'];prior=base['upper'];elbow0=base['elbow'];torso=h.b2.torso_frame(ctx);out=-np.array(torso['lat']);target=.020*(1-smooth((f-18)/22));guide=elbow0+target*out
 fade=target/.020;rolls=np.array(sorted(set([0.0]+list(np.arange(-4,4.01,.5)))));rots=h.b2.shaft_frames(np.array([list(frame.to_3x3().col[2].normalized())]),rolls,np.array([list(frame.to_3x3().col[0].normalized())]))[0];hr=invR@rots@C.T;wr=np.array(inv@frame.translation)-hr@offset
 shoulder=np.array(ps['upperarm_r'].head);w0=wr[list(rolls).index(0.)];u=(w0-shoulder)/np.linalg.norm(w0-shoulder);n1=out-u*np.dot(out,u);n1/=np.linalg.norm(n1);n2=np.cross(u,n1);e0=elbow0-shoulder-u*np.dot(elbow0-shoulder,u);ref_swivel=math.degrees(math.atan2(np.dot(e0,n2),np.dot(e0,n1)))
 swivels=np.array(sorted(set([ref_swivel]+list(np.arange(-180,181,.5)))))
 c=h.b2.arm_candidates(rest,shoulder,wr,hr,out,torso,swivels,twist_max=90,mats=True)
 y0=prior[:,1];z0=prior[:,2];y=c['r_up'][...,1];cross=np.cross(y0,y);dot=y@y0;z=z0+np.cross(cross,z0)+np.cross(cross,np.cross(cross,z0))/np.maximum(1+dot,1e-7)[...,None];cz=c['r_up'][...,2]
 axial=np.degrees(np.arctan2(np.sum(np.cross(z,cz)*y,axis=-1),np.sum(z*cz,axis=-1)));turn=np.degrees(np.arccos(np.clip((np.sum(c['r_up']*prior,axis=(-1,-2))-1)/2,-1,1)))
 elbow=np.array(ps['upperarm_r'].head)+y*rest['a'];gain=(elbow-elbow0)@out;height=wr[:,None,2]-elbow[...,2]
 valid=(c['short']<.0002)&(c['bend']>=8)&(c['bend']<=135)&(c['wrist_deg']<=25)&(c['pen']<.01)&(np.abs(axial)<=max(.2,12*fade))&(turn<=max(.3,18*fade))&(height>=.025)&(gain>=max(-.000002,target-.003))&(gain<=target+.003)&(np.abs(rolls)[:,None]<=max(.25,4*fade))
 assert valid.any(),('R79 opening elbow infeasible',f,target)
 cost=np.abs(gain-target)*8000+np.linalg.norm(elbow-guide,axis=-1)*100+c['wrist_deg']*.1+turn*2+np.abs(rolls)[:,None]*2
 if prev:
  for n in ('r_up','r_lo'):cost+=np.degrees(np.arccos(np.clip((np.sum(c[n]*prev[n],axis=(-1,-2))-1)/2,-1,1)))*.5
 i,j=np.unravel_index(np.where(valid,cost,np.inf).argmin(),valid.shape);val={'r_up':c['r_up'][i,j],'r_lo':c['r_lo'][i,j],'hand_rot':hr[i]};h.b2.apply_arm(ctx,'r',val)
 return {n:ps[n].rotation_quaternion.copy() for n in arm_names},val,{'target_outward_gain_m':float(target),'outward_gain_m':float(gain[i,j]),'extra_shoulder_axial_delta_deg':float(axial[i,j]),'upperarm_full_change_deg':float(turn[i,j]),'wrist_deg':float(c['wrist_deg'][i,j]),'elbow_below_wrist_m':float(height[i,j]),'forearm_twist_deg':float(c['twist'][i,j]),'shaft_roll_delta_deg':float(rolls[i])}
loaded={};prev=None
for f in range(18,40):
 q,prev,metrics=solve(f,prev);loaded[f]=(q,metrics)
protected_keys={}
changed_paths={f'pose.bones["{n}"].rotation_quaternion' for n in arm_names}
for curve in h.c.ac.channelbag(action).fcurves:
 if curve.data_path not in changed_paths:
  assert all(p.interpolation=='LINEAR' for p in curve.keyframe_points)
  protected_keys[(curve.data_path,curve.array_index)]=[float(v) for p in curve.keyframe_points for v in p.co]
rows=[];keys={};last={};jav=bpy.data.objects['Vanguard_Javelin_Throw'];jav.animation_data_clear()
for f in range(1,98):
 reset(f)
 if 18<=f<=39:arm,metrics=loaded[f]
 else:
  ref=18;amount=smooth((f-1)/17) if f<18 else 0;arm={}
  for n in arm_names:
   delta=samples[ref-1]['basis'][n][0].inverted()@loaded[ref][0][n]
   arm[n]=samples[f-1]['basis'][n][0]@Quaternion((1,0,0,0)).slerp(delta,amount)
  metrics={'phase':'faded correction over preserved entry/recovery'}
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
keys.update(protected_keys)
# Preserve the requested later right-arm action using its exact Fcurve values;
# make_compatible can normalize a quaternion even when no pose edit is applied.
for curve in h.c.ac.channelbag(action).fcurves:
 if curve.data_path in changed_paths:
  values=keys[(curve.data_path,curve.array_index)]
  for point in curve.keyframe_points:
   f=int(point.co.x)
   if f==1 or f>=40:
    assert values[(f-1)*2]==f
    values[(f-1)*2+1]=float(point.co.y)

action=h.c.ac.write_keys('Vanguard_R79_Wider_Opening_Throw',rig,keys);h.c.ac.play(rig,action);scene.frame_set(40);bpy.context.view_layer.update();out=HERE/'vanguard_start_wider_r79.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
assert all(h.geometry_signature(bpy.data.objects[n])==s for n,s in geometry.items())
m={k:source[k] for k in ('appearance_source_scene','appearance_source_sha256','rig','frames','fps','duration_seconds','release_frame','trajectory','motion_source','fingers','overhand_socket_hand_local')};m.update(scene=str(out),sha256=sha(out),source_scene=source['scene'],source_sha256=source['sha256'],action=action.name,geometry=geometry,rows=rows,status='Opening elbow widened only; fresh checks and visual review pending',author_review='pending',installed_in_game=False,pending=source['pending'])
(HERE/'manifest.json').write_text(json.dumps(m,indent=2));print('## R79 opening elbow action saved',flush=True)
