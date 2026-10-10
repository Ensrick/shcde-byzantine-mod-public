"""Whole paired-arm fit on the actual Varangian rig; fixed source bounds/fists."""
import bpy,sys,json,math,hashlib
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');own=Path(__file__).parent;out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base'),str(repo/'art/lord/animation_review/motion_safety_r16')]
import gear_kit as gk,render_sprites as rs,game_team_tint
from guard import constraints,matrix_values,require
s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];source=Path(bpy.data.filepath)
require(hashlib.sha256(source.read_bytes()).hexdigest()=='647893d61da1358c96745c23663c8dae0428e37c872011fc81384eb38788a7e8','Wrong baseline')
source_mace_world=bpy.data.objects['Lord_Mace'].matrix_world.copy()
cal=json.loads(Path('D:/CodexArtBackups/lord-varangian/diagonal_r1/body_r4/calibration.json').read_text());data=cal
helper=repo/'art/varangian/review/danish_arm_anatomy_r2/fit_pose.py'
code=helper.read_text().split("r= Limb('arm_r')")[0]
code=code.replace("HERE=Path(__file__).resolve().parent;data=json.loads((HERE/'calibration.json').read_text())",'')
exec(compile(code,str(helper),'exec'),globals())
r=Limb('arm_r');l=Limb('arm_l');nr=r.size
seal={p.name:constraints(p) for p in rig.pose.bones};rest={b.name:matrix_values(b.matrix_local) for b in rig.data.bones};fists={p.name:matrix_values(p.matrix_basis) for p in rig.pose.bones if any(t in p.name for t in ['thumb_','index_','middle_','ring_','pinky_'])}
names=[n for model in [r,l] for n in model.setup['controls'].values()]
transforms={n:(tuple(rig.pose.bones[n].location),tuple(rig.pose.bones[n].scale),rig.pose.bones[n].rotation_mode) for n in names}
for model in [r,l]:
 model.static={n:np.array(rig.pose.bones[n].matrix) for n in model.static}
 for n,v in model.rest.items():require(np.max(np.abs(v-np.array(rig.data.bones[n].matrix_local)))<1e-6,'Calibration rest mismatch '+n)
 for role,n in model.setup['controls'].items():
  low,high=model.setup['limits_deg'][role];c=next(c for c in rig.pose.bones[n].constraints if c.type=='LIMIT_ROTATION')
  require(all(abs(getattr(c,'min_'+a)-math.radians(low[i]))<1e-6 and abs(getattr(c,'max_'+a)-math.radians(high[i]))<1e-6 for i,a in enumerate('xyz')),'Changed source bound '+n)
def values(model):return np.array([rig.pose.bones[model.setup['controls'][k]].rotation_euler[a] for k in model.keys for a,i in model.indices[k]])
anchor=np.r_[values(r),values(l)];pr=np.array(cal['palm_r']);pl=np.array(cal['palm_l'])
rp=r.fk(anchor[:nr])['hand_r']@pr;lp=l.fk(anchor[nr:])['hand_l']@pl
for model,v in [(r,anchor[:nr]),(l,anchor[nr:])]:
 for n in model.setup['originals']:require(np.max(np.abs(model.fk(v)[n]-np.array(rig.pose.bones[n].matrix)))<2e-6,'FK roundtrip '+n)
delta=np.array([.045,.090,.045]);mid=(rp[:3,3]+lp[:3,3])/2
def goals(v):
 d=v[-6:-3];rot=euler(v[-3:]);T=np.eye(4);T[:3,:3]=rot;T[:3,3]=mid+d-rot@mid;return T@rp,T@lp,T
gr,gl,_=goals(np.r_[anchor,delta,np.zeros(3)])
er=np.array(rig.pose.bones['upperarm_r'].head)+np.array([-.050,.000,-.215]);el=np.array(rig.pose.bones['upperarm_l'].head)+np.array([.025,.000,-.215])
def residual(v):
 mr=r.fk(v[:nr]);ml=l.fk(v[nr:-6]);a=mr['hand_r']@pr;b=ml['hand_l']@pl;gr,gl,_=goals(v)
 return np.r_[5000*(a[:3,3]-gr[:3,3]),5000*(b[:3,3]-gl[:3,3]),
  1800*(a[:3,2]-gr[:3,2]),1800*(b[:3,2]-gl[:3,2]),
  8*logrot(gr[:3,:3].T@a[:3,:3]),8*logrot(gl[:3,:3].T@b[:3,:3]),
  60*(mr['lowerarm_r'][:3,3]-er),60*(ml['lowerarm_l'][:3,3]-el),.05*(v[:-6]-anchor),60*(v[-6:-3]-delta),1.5*v[-3:]]
lo=np.r_[r.lo,l.lo,[.015,.075,.025],[-.60]*3];hi=np.r_[r.hi,l.hi,[.080,.105,.075],[.60]*3]
best=None
for attempt in range(7):
 start=np.r_[anchor,delta,np.zeros(3)]
 if attempt:
  start[:len(anchor)]+=np.random.default_rng(246+attempt).normal(0,.12,len(anchor))
 v0,c=fit(residual,start,lo,hi,250)
 if best is None or c<best[1]:best=v0,c
 print('## R22 coupled attempt',attempt,c,flush=True)
v,cost=best;gr,gl,T=goals(v);delta=v[-6:-3]
report=dict(source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),source_palms={'r':rp.tolist(),'l':lp.tolist()},delta_m=delta.tolist(),weapon_rigid_delta=T.tolist(),controls={},errors={})
for side,model,x,goal in [('r',r,v[:nr],gr),('l',l,v[nr:-6],gl)]:
 pose=model.fk(x);palm=pose['hand_'+side]@np.array(cal['palm_'+side]);error=float(np.linalg.norm(palm[:3,3]-goal[:3,3]));axis=float(np.degrees(np.arccos(np.clip(palm[:3,2]@goal[:3,2],-1,1))))
 report['errors'][side]=dict(palm_m=error,axis_deg=axis,elbow=pose['lowerarm_'+side][:3,3].tolist(),flex_deg=model.values(x)['flex']);require(error<.004 and axis<2,'Unreachable compact carry '+side+' '+str(report['errors'][side]))
 report['controls'][side]=model.values(x)
 for role,inds in model.indices.items():
  xyz=np.zeros(3)
  for a,i in inds:xyz[a]=x[i]
  rig.pose.bones[model.setup['controls'][role]].rotation_euler=xyz.tolist()
bpy.context.view_layer.update()
require({p.name:constraints(p) for p in rig.pose.bones}==seal,'Guard limits changed')
require({b.name:matrix_values(b.matrix_local) for b in rig.data.bones}==rest,'Rest changed')
for n,v0 in fists.items():require(matrix_values(rig.pose.bones[n].matrix_basis)==v0,'Fist changed')
for n,v0 in transforms.items():require((tuple(rig.pose.bones[n].location),tuple(rig.pose.bones[n].scale),rig.pose.bones[n].rotation_mode)==v0,'Control stretch/mode changed')
# Freeze this pose for preliminary equipped review only. Source action remains archived.
rig.animation_data.action.use_fake_user=True;rig.animation_data.action=None
for tr in rig.animation_data.nla_tracks:tr.mute=True
# Rigidly transport the complete weapon from original grasp; do not reshape it.
mace=bpy.data.objects['Lord_Mace'];world_delta=rig.matrix_world.to_3x3()@Vector(delta)
mace.animation_data_clear();mace.matrix_world=rig.matrix_world@Matrix(T.tolist())@rig.matrix_world.inverted()@source_mace_world
bpy.context.view_layer.update()
for side,model,x in [('r',r,v[:nr]),('l',l,v[nr:-6])]:
 actual=rig.pose.bones['hand_'+side].matrix@Matrix(cal['palm_'+side]);expected=model.fk(x)['hand_'+side]@np.array(cal['palm_'+side])
 require(np.max(np.abs(np.array(actual)-expected))<2e-6,'Actual evaluated grasp differs '+side)
candidate=out/'Lord_Compact_Carry_R22_STATIC.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
report.update(candidate=str(candidate),candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),status='Preliminary static pose; actual equipped review/contact checks and complete walk still required',seal=seal)
(out/'fit.json').write_text(json.dumps(report,indent=2));print('## R22 static fit',json.dumps(report['errors']),flush=True)
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.render.film_transparent=False;s.render.threads=2
for name,d in [('front',Vector((0,-4,.1))),('quarter',Vector((3,-4,.1))),('side',Vector((4,0,.1)))]:
 cam=gk.ensure_camera('R22 compact carry '+name);target=Vector((0,-.03,1.20));cam.location=target+d;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.16;gk.render_png(cam,out/(name+'.png'),(720,720))
print('## R22 static preview complete',flush=True)
