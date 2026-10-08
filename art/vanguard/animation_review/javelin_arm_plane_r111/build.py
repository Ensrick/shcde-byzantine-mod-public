"""Refit whole right chain along a cock-back/extend path; preserve R110 body."""
import bpy,sys,json,math,hashlib
import numpy as np
from pathlib import Path
from types import SimpleNamespace
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
src=json.loads((HERE.parent/'javelin_throw_revision_r110/manifest.json').read_text());assert sha(bpy.data.filepath)==src['sha256']
scene=bpy.context.scene;rig=bpy.data.objects[src['rig']];p=rig.pose.bones;ctx=SimpleNamespace(rig=rig);rest=h.b2.arm_rest(rig,'r')
action=bpy.data.actions[src['action']];socket=bpy.data.objects['R84_Right_Palm_Javelin_Socket'];jav=bpy.data.objects['Vanguard_Javelin_Throw'];ja=jav.animation_data.action
frames=[1+i*.25 for i in range(401)];samples=[];geometry={o.name:h.geometry_signature(o) for o in bpy.data.objects if o.type=='MESH'}
for f in frames:
 h.c.ac.play(rig,action);h.c.ac.play(jav,ja);scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 samples.append({'f':f,'basis':{b.name:(b.rotation_quaternion.copy(),b.location.copy(),b.scale.copy()) for b in p},'mats':{b.name:b.matrix.copy() for b in p},'palm':socket.matrix_world.copy(),'projectile':jav.matrix_world.copy()})
rig.animation_data_clear();jav.animation_data_clear();inv=rig.matrix_world.inverted();invR=h.b2._np(inv.to_3x3().normalized())
local=samples[0]['mats']['hand_r'].inverted()@inv@samples[0]['palm'];C=h.b2._np(local.to_3x3().normalized());offset=np.array(local.translation)
# Torso-relative PALM path. Body drive stays the complete R110 source, not a frozen trunk.
# Backward cock -> forward elbow extension -> continuous follow-through -> exact source recovery.
knots=[(18,.28,.02,.29),(30,.31,-.05,.30),(38,.31,-.065,.30),(47,.29,-.035,.31),(52,.27,.07,.34),(58,.23,.255,.365),(62,.18,.42,.14),(67,.17,.36,-.15),(76,.22,.34,-.27)]
xx=np.array([r[0] for r in knots]);yy=np.array([r[1:] for r in knots]);ds=np.diff(yy,axis=0)/np.diff(xx)[:,None];slopes=np.zeros_like(yy)
for j in range(1,len(xx)-1):
 for axis in range(3):
  a,b=ds[j-1,axis],ds[j,axis]
  if a*b>0:
   h0,h1=xx[j]-xx[j-1],xx[j+1]-xx[j];w1,w2=2*h1+h0,h1+2*h0;slopes[j,axis]=(w1+w2)/(w1/a+w2/b)
def path(f):
 j=max(0,min(len(xx)-2,int(np.searchsorted(xx,f)-1)));d=xx[j+1]-xx[j];u=(f-xx[j])/d
 return (2*u**3-3*u*u+1)*yy[j]+(u**3-2*u*u+u)*d*slopes[j]+(-2*u**3+3*u*u)*yy[j+1]+(u**3-u*u)*d*slopes[j+1]
def smooth(x):x=max(0,min(1,x));return x*x*(3-2*x)
rolls=np.arange(-180,181,2);swivels=np.arange(-180,181,2);keys={};last={};rows=[];previous=None;release=None;flightkeys={}
# Solver's geometric zero is not this rig's neutral pronation frame. The untouched
# human donor's lower-arm orientation has a stable 71.07..71.18deg offset in this
# convention. Retain a bounded +/-75deg interval ABOUT that calibrated neutral.
neutral_roll=71.1775
for k,s in enumerate(samples):
 f=s['f']
 for n,(q,l,sc) in s['basis'].items():p[n].rotation_quaternion=q;p[n].location=l;p[n].scale=sc
 bpy.context.view_layer.update();t=h.b2.torso_frame(ctx);out=-np.array(t['lat']);front=-np.array(t['dep']);up=np.array(t['axis']);S=np.array(p['upperarm_r'].head)
 amount=smooth((f-5)/13) if f<18 else 1 if f<=67 else 1-smooth((f-67)/22)
 if amount<1e-7:previous={'r_up':h.b2._np(p['upperarm_r'].matrix.to_3x3().normalized()),'r_lo':h.b2._np(p['lowerarm_r'].matrix.to_3x3().normalized()),'hand_rot':h.b2._np(p['hand_r'].matrix.to_3x3().normalized())}
 if amount>1e-7:
  coords=path(np.clip(f,18,76));target0=np.array(inv@s['palm'].translation);target1=S+out*coords[0]+front*coords[1]+up*coords[2]
  position_weight=amount*(1-smooth((f-49)/9)) if f<=58 else amount
  target=target0*(1-position_weight)+target1*position_weight
  axis=np.array(s['palm'].to_3x3().col[2].normalized());xref=np.array(s['palm'].to_3x3().col[0].normalized())
  rots=h.b2.shaft_frames(axis[None,:],rolls,xref[None,:])[0];hr=invR@rots@C.T;wr=target-hr@offset
  # The bend-plane guide is outside/back in cocking, outside/down in follow-through.
  cock=1-smooth((f-47)/13);pole=out*.9-front*.5*cock-up*.12*(1-cock)
  if f>58:
   # Once the projectile has left, do not solve the bare hand as though it still
   # held a horizontally aimed spear. Choose a coherent arm hinge and neutral
   # wrist for forward extension, blending its palm roll from the release pose.
   wrist_target=target-hr[len(rolls)//2]@offset
   reach=wrist_target-S;d=np.linalg.norm(reach);u=reach/d;a,b=rest['a'],rest['b'];safe_reach=math.sqrt(a*a+b*b+2*a*b*math.cos(math.radians(8)));d=min(d,safe_reach);wrist_target=S+u*d;along=(a*a-b*b+d*d)/(2*d);radius=math.sqrt(max(0,a*a-along*along))
   guide=pole-u*np.dot(pole,u);guide/=np.linalg.norm(guide);elbow=S+u*along+guide*radius;loaxis=wrist_target-elbow;hinge=np.cross(guide,u);hinge/=np.linalg.norm(hinge)
   rup=h.b2._np(h.b2._basis(elbow-S,hinge))@rest['up_local_T']
   follow=smooth((f-58)/4);ch=p['spine_03'].matrix.to_3x3().normalized();free_q=(ch.inverted()@Matrix(rup.tolist())).to_quaternion();rup=h.b2._np(ch@release_upper.slerp(free_q,follow).to_matrix())
   free_bend=math.degrees(Vector(elbow-S).angle(Vector(loaxis)));bend=release_bend+(free_bend-release_bend)*follow
   hinge=rup@h.b2._np(rest['up_local'])[:,1];lower=Quaternion(Vector(hinge),math.radians(bend))@Vector(rup[:,1]);rlo0=h.b2._np(h.b2._basis(lower,hinge))@rest['lo_local_T']
   # Source-calibrated neutral pronation; let the whole arm settle, not unwind.
   roll=release_roll+(neutral_roll-release_roll)*smooth((f-58)/18)
   rlo=rlo0@h.b2._np(Quaternion(Vector((0,1,0)),math.radians(roll)).to_matrix());hand=rlo@rest['C']
   free={'r_up':rup,'r_lo':rlo,'hand_rot':hand}
   if f<62:
    # Smooth the existing residual wrist flexion over the first four frames.
    free['hand_rot']=rlo@rest['C']@h.b2._np(release_wrist.slerp(Quaternion(),smooth((f-58)/4)).to_matrix())
   h.b2.apply_arm(ctx,'r',free);previous=free
   # Blend back to the complete original chain together near the carry join.
   recovery=smooth((f-76)/13)
   if recovery:
    for n in ('upperarm_r','lowerarm_r','hand_r'):p[n].rotation_quaternion=p[n].rotation_quaternion.slerp(s['basis'][n][0],recovery)
    bpy.context.view_layer.update()
   rows.append({'frame':f,'free_followthrough':True,'wrist_deg':h.metrics(ctx)['wrist_deg'],'elbow_out_forward_up':[float((np.array(p['lowerarm_r'].head)-S)@ax) for ax in (out,front,up)],'wrist_out_forward_up':[float((np.array(p['hand_r'].head)-S)@ax) for ax in (out,front,up)]})
  else:
   cand=h.b2.arm_candidates(rest,S,wr,hr,pole,t,swivels,twist_max=180,mats=True)
   E=S+cand['r_up'][...,1]*rest['a'];prior=h.b2._np(s['mats']['upperarm_r'].to_3x3().normalized())
   valid=(cand['short']<.0002)&(cand['bend']>=8)&(cand['bend']<=140)&(cand['wrist_deg']<=25)&(cand['pen']<.01)&(np.abs(cand['twist']-neutral_roll)<=75)
   guide0=np.array(s['mats']['lowerarm_r'].translation);guide1=S+out*.215-front*.055*cock+front*.19*(1-cock)+up*.015;guide=guide0*(1-amount)+guide1*amount
   cost=np.linalg.norm(E-guide,axis=-1)*450+np.abs(cand['swivel'])*.11+cand['wrist_deg']*.8+np.abs(cand['twist']-neutral_roll)*.09+np.abs(rolls[:,None])*.025
   if previous:
    for field in ('r_up','r_lo'):
     ang=np.degrees(np.arccos(np.clip((np.sum(cand[field]*previous[field],axis=(-1,-2))-1)/2,-1,1)));cost+=ang*2;valid&=ang<=6
    ha=np.degrees(np.arccos(np.clip((np.sum(hr*previous['hand_rot'],axis=(-1,-2))-1)/2,-1,1)));cost+=ha[:,None]*1.2;valid&=ha[:,None]<=6
   if not valid.any():
    fail={'frame':f,'target':target.tolist(),'min_wrist':float(cand['wrist_deg'].min()),'min_short':float(cand['short'].min()),'valid_reach_count':int((cand['short']<.0002).sum())};(HERE/'failed_target.json').write_text(json.dumps(fail,indent=2));raise ValueError(fail)
   i,j=np.unravel_index(np.where(valid,cost,np.inf).argmin(),valid.shape);v={'r_up':cand['r_up'][i,j],'r_lo':cand['r_lo'][i,j],'hand_rot':hr[i]};h.b2.apply_arm(ctx,'r',v)
   for n in ('upperarm_r','lowerarm_r','hand_r'):p[n].location=s['basis'][n][1];p[n].scale=s['basis'][n][2]
   bpy.context.view_layer.update();previous=v
   if f==58:
    release_roll=float(cand['twist'][i,j]);release_wrist=Matrix((rest['C'].T@h.b2._np(p['lowerarm_r'].matrix.to_3x3().normalized().inverted()@p['hand_r'].matrix.to_3x3().normalized())).tolist()).to_quaternion()
    release_bend=float(cand['bend'][i,j]);release_upper=(p['spine_03'].matrix.to_3x3().normalized().inverted()@p['upperarm_r'].matrix.to_3x3().normalized()).to_quaternion()
   rows.append({'frame':f,'wrist_deg':float(cand['wrist_deg'][i,j]),'forearm_roll_deg':float(cand['twist'][i,j]),'shaft_axial_delta_deg':float(rolls[i]),'bend_deg':float(cand['bend'][i,j]),'palm_target_error_m':(inv@socket.matrix_world.translation-Vector(target)).length,'elbow_out_forward_up':[float((np.array(p['lowerarm_r'].head)-S)@ax) for ax in (out,front,up)],'wrist_out_forward_up':[float((np.array(p['hand_r'].head)-S)@ax) for ax in (out,front,up)]})
 for n in ('upperarm_r','lowerarm_r','hand_r'):
  q=p[n].rotation_quaternion.copy()
  if n in last:q.make_compatible(last[n])
  last[n]=q.copy()
  for i,vv in enumerate(q):keys.setdefault((f'pose.bones["{n}"].rotation_quaternion',i),[]).extend((f,float(vv)))
 if f==58:release=socket.matrix_world.copy()
 if f>=58:
  jav.matrix_world=release@samples[228]['palm'].inverted()@s['projectile']
  q=jav.rotation_quaternion.copy()
  if 'flight' in last:q.make_compatible(last['flight'])
  last['flight']=q.copy()
  for field,vals in (('location',jav.location),('rotation_quaternion',q),('scale',jav.scale)):
   for i,vv in enumerate(vals):flightkeys.setdefault((field,i),[]).extend((f,float(vv)))
 if k%80==0:print('## R111 solve',f,rows[-1] if rows else {},flush=True)
# Copy original exact body/leg/finger/guard curves; replace only three right rotations.
(HERE/'solved_motion.json').write_text(json.dumps({'source_sha256':src['sha256'],'keys':[[list(k),v] for k,v in keys.items()],'flightkeys':[[list(k),v] for k,v in flightkeys.items()],'rows':rows},indent=2)+'\n')
new=action.copy();new.name='Vanguard_R111_Cocked_Arm_Extended_Throw';bag=h.c.ac.channelbag(new)
for (data,i),values in keys.items():
 old=next(c for c in bag.fcurves if c.data_path==data and c.array_index==i);bag.fcurves.remove(old);fc=bag.fcurves.new(data,index=i);fc.keyframe_points.add(len(values)//2);fc.keyframe_points.foreach_set('co',values)
 for pp in fc.keyframe_points:pp.interpolation='LINEAR'
 fc.update()
newja=ja.copy();newja.name='R111_Release_Rebased_Projectile';bag=h.c.ac.channelbag(newja)
for (data,i),values in flightkeys.items():
 fc=next(c for c in bag.fcurves if c.data_path==data and c.array_index==i)
 # Held interval stays original (constraint overrides it); release/flight/recovery is rebased.
 for j in range(len(fc.keyframe_points)-1,-1,-1):
  if fc.keyframe_points[j].co.x>=58:fc.keyframe_points.remove(fc.keyframe_points[j],fast=True)
 for f,v in zip(values[::2],values[1::2]):pp=fc.keyframe_points.insert(f,v,options={'FAST'});pp.interpolation='LINEAR'
 fc.update()
h.c.ac.play(rig,new);h.c.ac.play(jav,newja);scene.frame_set(38);bpy.context.view_layer.update()
out=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-javelin-arm-plane-r111');out.mkdir(parents=True,exist_ok=True);blend=out/'vanguard_javelin_throw_r111.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
assert geometry=={o.name:h.geometry_signature(o) for o in bpy.data.objects if o.type=='MESH'}
m={'scene':str(blend),'sha256':sha(blend),'source_scene':src['scene'],'source_sha256':src['sha256'],'source_action':src['action'],'rig':rig.name,'action':new.name,'frames':[1,101],'source_fps':40,'preview_fps':20,'release_frame':58,'projectile_hide_frame':62,'raw_render_root':str(out),'changed_rotations':['upperarm_r','lowerarm_r','hand_r'],'geometry':geometry,'rows':rows,'author_review':'pending','installed_in_game':False,'status':'Trial arm path; saved checks and pixels pending','scope':'Original R110 complete body/wider brace/recovery timing and shield/spare/finger curves copied exactly. Right chain and coherent released projectile adjusted.'}
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('## R111 trial saved',flush=True)
