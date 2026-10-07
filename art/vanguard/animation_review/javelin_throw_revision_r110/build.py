"""Whole-chain elbow correction, wider braced step and coupled recovery retiming."""
import bpy,json,sys,math,hashlib,importlib.util
import numpy as np
from pathlib import Path
from types import SimpleNamespace
from mathutils import Matrix,Quaternion,Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
spec=importlib.util.spec_from_file_location('r110_leg_helpers',REPO/'art/hoplite/actions/b6_rest_relaxed/build.py');legs=importlib.util.module_from_spec(spec);spec.loader.exec_module(legs)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
src=json.loads((HERE.parent/'javelin_throw_grip_r109/manifest.json').read_text());assert sha(bpy.data.filepath)==src['sha256']
rig=bpy.data.objects[src['rig']];scene=bpy.context.scene;p=rig.pose.bones;ctx=SimpleNamespace(rig=rig,scene=scene);rest=h.b2.arm_rest(rig,'r')
source_action=bpy.data.actions[src['action']];spares=['Vanguard_Javelin_Left_B','Vanguard_Javelin_Left_C'];jav=bpy.data.objects['Vanguard_Javelin_Throw'];socket=bpy.data.objects['R84_Right_Palm_Javelin_Socket']
prop_actions={n:bpy.data.objects[n].animation_data.action for n in spares+[jav.name]}
projectile_curves={(c.data_path,c.array_index):c for c in h.c.ac.channelbag(prop_actions[jav.name]).fcurves}
def smooth(t):
 t=max(0,min(1,t));return t*t*(3-2*t)
def hermite(t,a,b,va,vb):
 u=(t-a[0])/(b[0]-a[0]);d=b[0]-a[0]
 return (2*u**3-3*u*u+1)*a[1]+(u**3-2*u*u+u)*d*va+(-2*u**3+3*u*u)*b[1]+(u**3-u*u)*d*vb
def mapped(f):
 if f<=58:return f
 if f<=76:return hermite(f,(58,58),(76,98),1,1)
 return hermite(f,(76,98),(101,121),1,1)
def envelope(s):
 # Carry stays exact at both ends; loaded elbow target has its own smooth fade.
 return smooth((s-5)/17) if s<22 else 1 if s<=58 else 1-smooth((s-58)/40)
frames=[1+i*.25 for i in range(401)];samples=[]
for f in frames:
 s=mapped(f);h.c.ac.play(rig,source_action)
 for n,a in prop_actions.items():h.c.ac.play(bpy.data.objects[n],a)
 scene.frame_set(int(s),subframe=s%1);bpy.context.view_layer.update()
 samples.append({'f':f,'s':s,'basis':{n:(b.rotation_quaternion.copy(),b.location.copy(),b.scale.copy()) for n,b in p.items()},'matrix':{n:b.matrix.copy() for n,b in p.items()},'props':{n:(bpy.data.objects[n].location.copy(),bpy.data.objects[n].rotation_quaternion.copy(),bpy.data.objects[n].scale.copy(),bpy.data.objects[n].hide_render) for n in spares+[jav.name]},'palm':socket.matrix_world.copy()})
geometry={o.name:h.geometry_signature(o) for o in bpy.data.objects if o.type=='MESH'}
for o in [rig]+[bpy.data.objects[n] for n in prop_actions]:o.animation_data_clear()
inv=rig.matrix_world.inverted();rows=[];keys={};last={};propkeys={n:{} for n in prop_actions};plast={};release=None
rolls=np.arange(-30,31,1);swivels=np.arange(-180,181,1);previous=None
def reset(sample):
 for n,(q,l,sc) in sample['basis'].items():p[n].rotation_quaternion=q;p[n].location=l;p[n].scale=sc
 for n,(l,q,sc,hidden) in sample['props'].items():
  o=bpy.data.objects[n];o.location=l;o.rotation_quaternion=q;o.scale=sc;o.hide_render=hidden
 bpy.context.view_layer.update()
def solve_arm(sample):
 global previous
 amount=envelope(sample['s'])
 if amount<1e-7:return {'gain_m':0,'preserved_endpoint':True}
 torso=h.b2.torso_frame(ctx);out=-np.array(torso['lat']);S=np.array(p['upperarm_r'].head);E=np.array(p['lowerarm_r'].head);W=np.array(p['hand_r'].head)
 prior=h.b2._np(p['upperarm_r'].matrix.to_3x3().normalized());hand=h.b2._np(p['hand_r'].matrix.to_3x3().normalized())
 # Rotate about the current palm axis only: no finger/socket edits, no shaft aim change.
 palm=sample['palm'];local_socket=sample['matrix']['hand_r'].inverted()@inv@palm;C=h.b2._np(local_socket.to_3x3().normalized());offset=np.array(local_socket.translation)
 rots=h.b2.shaft_frames(np.array([list(palm.to_3x3().col[2].normalized())]),rolls,np.array([list(palm.to_3x3().col[0].normalized())]))[0]
 hr=h.b2._np(inv.to_3x3().normalized())@rots@C.T;wr=np.array(inv@palm.translation)-hr@offset
 c=h.b2.arm_candidates(rest,S,wr,hr,out,torso,swivels,twist_max=90,mats=True)
 y0=prior[:,1];z0=prior[:,2];y=c['r_up'][...,1];cross=np.cross(y0,y);dot=y@y0;z=z0+np.cross(cross,z0)+np.cross(cross,np.cross(cross,z0))/np.maximum(1+dot,1e-7)[...,None]
 axial=np.degrees(np.arctan2(np.sum(np.cross(z,c['r_up'][...,2])*y,axis=-1),np.sum(z*c['r_up'][...,2],axis=-1)))
 turn=np.degrees(np.arccos(np.clip((np.sum(c['r_up']*prior,axis=(-1,-2))-1)/2,-1,1)))
 elbow=S+y*rest['a'];gain=(elbow-E)@out;goal=.045*amount
 valid=(c['short']<.0002)&(c['bend']>=8)&(c['bend']<=140)&(c['wrist_deg']<=25)&(np.abs(axial)<=22)&(turn<=32)&(gain>=goal*.72)&(gain<=goal+.015)
 # Coarse cylinder is diagnostic, not actual clothing contact; validated later on saved meshes.
 cost=np.abs(gain-goal)*2200+c['wrist_deg']*.9+np.abs(axial)*.6+np.abs(rolls[:,None])*.08+c['pen']*30
 if previous:
  for n in ('r_up','r_lo'):cost+=np.degrees(np.arccos(np.clip((np.sum(c[n]*previous[n],axis=(-1,-2))-1)/2,-1,1)))*.35
 assert valid.any(),('No safe outward arm target',sample['f'],sample['s'],goal)
 i,j=np.unravel_index(np.where(valid,cost,np.inf).argmin(),valid.shape);val={'r_up':c['r_up'][i,j],'r_lo':c['r_lo'][i,j],'hand_rot':hr[i]};h.b2.apply_arm(ctx,'r',val);previous=val
 return {'gain_m':float(gain[i,j]),'goal_m':goal,'shoulder_extra_axial_deg':float(axial[i,j]),'upper_full_delta_deg':float(turn[i,j]),'wrist_deg':float(c['wrist_deg'][i,j]),'shaft_roll_delta_deg':float(rolls[i]),'forearm_roll_deg':float(c['twist'][i,j])}
for k,sample in enumerate(samples):
 reset(sample);f=sample['f'];s=sample['s'];arm=solve_arm(sample);legmetrics={}
 # Keep the left support foot planted. The existing right backstep/forward step gains 14cm of lateral width.
 width=.14*(smooth((s-8)/24) if s<32 else 1 if s<=98 else 1-smooth((s-98)/23))
 if width>1e-7:
  target=rig.matrix_world@sample['matrix']['foot_r'].translation+Vector((-width,0,0));footrot=sample['matrix']['foot_r'].to_quaternion();solve_target=target.copy()
  for iteration in range(5):
   short=legs.solve_leg_hinge(ctx,'r',solve_target,footrot,Vector((0,-1,.15)))
   for n in h.c.b1.LEGS['r']:p[n].location=sample['basis'][n][1];p[n].scale=sample['basis'][n][2]
   bpy.context.view_layer.update();miss=target-rig.matrix_world@p['foot_r'].head
   if miss.length<1e-6:break
   solve_target+=miss
  assert short<.002 and miss.length<1e-5,('Wider stance unreachable',f,short,miss.length)
  legmetrics={'width_added_m':width,'reach_short_m':short,'ankle_target_error_m':miss.length}
 # Constraint keeps the held shaft seated. Rebase only preview flight onto the revised release pose.
 c=jav.constraints['R84_Held_Javelin_Palm'];c.influence=1 if f<58 else 0
 if f==58:release=socket.matrix_world.copy()
 if f>=58:
  # Keep preview flight in real candidate time (58 release, 62 hide), not body recovery time.
  for field in ('location','rotation_quaternion','scale'):
   vals=getattr(jav,field)
   for i in range(len(vals)):vals[i]=projectile_curves[(field,i)].evaluate(f)
  jav.hide_render=f>=62;bpy.context.view_layer.update()
  old_release=samples[228]['palm'];oldworld=jav.matrix_world.copy();newworld=release@old_release.inverted()@oldworld;jav.matrix_world=newworld
 for n,b in p.items():
  q=b.rotation_quaternion.copy()
  if n in last:q.make_compatible(last[n])
  last[n]=q.copy()
  for field,vals in [('rotation_quaternion',q),('location',b.location),('scale',b.scale)]:
   for i,v in enumerate(vals):keys.setdefault((f'pose.bones["{n}"].{field}',i),[]).extend((f,float(v)))
 for n in prop_actions:
  o=bpy.data.objects[n];q=o.rotation_quaternion.copy()
  if n in plast:q.make_compatible(plast[n])
  plast[n]=q.copy()
  for field,vals in [('rotation_quaternion',q),('location',o.location),('scale',o.scale),('hide_render',[float(o.hide_render)])]:
   for i,v in enumerate(vals):propkeys[n].setdefault((field,i),[]).extend((f,float(v)))
 rows.append({'frame':f,'source_frame':s,'arm':arm,'leg':legmetrics})
 if k%80==0:print('## R110 solved',f,arm,legmetrics,flush=True)
action=h.c.ac.write_keys('Vanguard_R110_Braced_Throw_Recovery',rig,keys)
for n,pk in propkeys.items():
 o=bpy.data.objects[n];a=h.c.ac.write_keys('R110_'+n,o,pk)
 for curve in h.c.ac.channelbag(a).fcurves:
  if curve.data_path=='hide_render':
   for point in curve.keyframe_points:point.interpolation='CONSTANT'
 if n==jav.name:
  curve=h.c.ac.channelbag(a).fcurves.new('constraints["R84_Held_Javelin_Palm"].influence')
  for f,v in ((1,1),(58,0)):point=curve.keyframe_points.insert(f,v);point.interpolation='CONSTANT'
scene.frame_start=1;scene.frame_end=101;scene.render.fps=40;h.c.ac.play(rig,action);scene.frame_set(38);bpy.context.view_layer.update()
sys.path.insert(0,str(HERE));import dense_protected
dense_protected.apply(source_action,rig,('upperarm_r','lowerarm_r','hand_r','thigh_r','calf_r','foot_r'),prop_actions)
out=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-javelin-throw-revision-r110');out.mkdir(parents=True,exist_ok=True);blend=out/'vanguard_javelin_throw_r110.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
assert {o.name:h.geometry_signature(o) for o in bpy.data.objects if o.type=='MESH'}==geometry
m={'scene':str(blend),'sha256':sha(blend),'rig':rig.name,'action':action.name,'frames':[1,101],'source_fps':40,'preview_fps':20,'raw_render_root':str(out),'source_scene':src['scene'],'source_sha256':src['sha256'],'source_action':src['action'],'release_frame':58,'lowering_end':76,'source_lowering_end':98,'projectile_hide_frame':62,'geometry':geometry,'rows':rows,'status':'Separate candidate; saved checks and complete visual review pending','author_review':'pending','installed_in_game':False,'mapping':'Exact source through 58; C1 Hermite 58..76 -> 58..98, 76..101 -> 98..121','changed_rotations':['upperarm_r','lowerarm_r','hand_r','thigh_r','calf_r','foot_r'],'scope':'Quarter-frame coupled body/prop resampling; local anatomical profile, not universal ROM. Original fingers, left guard and equipment fitting protected.'}
m['protected_resampling']='Original source curve corners retained; protected body and independent spares sampled every sixteenth frame. Right-arm and rear-leg changed rotations remain quarter-frame solves.'
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('## R110 candidate saved',flush=True)
