"""R27 static carry correction; source-neutral wrists and original arm skin.

Reuses the tested R26 coupled FK implementation, not its rejected fitted pose.
Waist pad/belt return to the donor's rigid lumbar binding, without thigh skin.
"""
import bpy,json,sys,math
from pathlib import Path
import numpy as np
from mathutils import Vector,Matrix
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
own=Path(__file__).parent
source=Path(bpy.data.filepath)
assert __import__('hashlib').sha256(source.read_bytes()).hexdigest()=='9bd055efbb5cd8a95fe2385a18448a763bb57b1cf90ea504046f8a0050fcb3c6'
# Import the source palm calibration and guarded original-arm FK verbatim.
prefix=(repo/'art/lord/varangian_base/arm_reset_r26/fit.py').read_text().split('count=len(lo)')[0]
prefix=prefix.replace("assert cp.sha_file(bpy.data.filepath)==reset['candidate_sha256'];",'')
exec(compile(prefix,str(repo/'art/lord/varangian_base/arm_reset_r26/fit.py'),'exec'),globals())
old_hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix
old_mace=mace.matrix_world.copy()
baseline_waist={}
for name in ['Lord_R14_Waist_Cushion','Lord_R14_Belt']:
 ob=bpy.data.objects[name];baseline_waist[name]=dict(raw=cp.digest([list(v.co) for v in ob.data.vertices]),uv=cp.digest([[list(x.uv) for x in u.data] for u in ob.data.uv_layers]),weights={g.name:sum(x.weight for v in ob.data.vertices for x in v.groups if x.group==g.index) for g in ob.vertex_groups})
 # Old hidden cloth colliders share these mesh datablocks. Make the visible
 # accessory single-user before changing skin; never corrupt their weights.
 ob.data=ob.data.copy()
 # These separate donor pieces were originally fixed to spine_01 in R14.
 # A nearest-body transfer later picked up thigh weights and crumpled them.
 for group in list(ob.vertex_groups):ob.vertex_groups.remove(group)
 ob.vertex_groups.new(name='spine_01').add(list(range(len(ob.data.vertices))),1,'REPLACE')
 for mod in ob.modifiers:
  if mod.type=='ARMATURE':mod.use_deform_preserve_volume=True
count=len(lo);lo=np.array(lo+[-.09,-.38,.91,-3,-1,.25]);hi=np.array(hi+[.09,-.26,1.15,-.4,1,.37])
def goals(v):
 axis=np.array([v[-3],v[-2],1.]);axis/=np.linalg.norm(axis);mid=v[-6:-3];return mid+axis*v[-1]/2,mid-axis*v[-1]/2,axis
target=np.array([0,-.34,.985]);axisgoal=np.array([-2.3,0,1.]);axisgoal/=np.linalg.norm(axisgoal)
def residual(v):
 tr=fk(v);a=world@tr['hand_r']@palms['r'];b=world@tr['hand_l']@palms['l'];r,l,z=goals(v)
 er=(world@tr['lowerarm_r'])[:3,3];el=(world@tr['lowerarm_l'])[:3,3]
 sr=(world@tr['upperarm_r'])[:3,3];sl=(world@tr['upperarm_l'])[:3,3]
 clearance=[]
 for E,W in [(er,(world@tr['hand_r'])[:3,3]),(el,(world@tr['hand_l'])[:3,3])]:
  for t in np.linspace(.15,.9,8):
   p=E*(1-t)+W*t;q=math.sqrt((p[0]/.248)**2+((p[1]-.025)/.235)**2)
   clearance.append(250*max(0,1-q) if 1.00<p[2]<1.30 else 0)
 return np.r_[30000*(a[:3,3]-r),30000*(b[:3,3]-l),3000*(a[:3,2]/np.linalg.norm(a[:3,2])-z),3000*(b[:3,2]/np.linalg.norm(b[:3,2])-z),
  140*(v[-6:-3]-target),25*(z-axisgoal),20*(v[-1]-.30),
  110*(er-(sr+np.array([-.11,-.055,-.19]))),110*(el-(sl+np.array([.11,-.055,-.19]))),
  3000*max(0,er[2]-sr[2]+.16),3000*max(0,el[2]-sl[2]+.16),3500*max(0,er[0]-sr[0]+.09),2500*max(0,sl[0]+.025-el[0]),.15*v[:count],clearance]
cached=json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/fit_clear_v10/numerical_fit.json').read_text())
base=np.r_[cached['parameters'][:count],[0,-.275,1.06,-1,0,.30]];best=None
if out.name=='candidate_v5':
 replay=json.loads(Path('C:/CodexArtBackups/lord-varangian/carry_waist_r27/candidate_v4/candidate.json').read_text());v=np.array(replay['parameters']);assert len(v)==len(lo) and (v>=lo).all() and (v<=hi).all();best=v,float(residual(v)@residual(v));print('## R27 replay reviewed v4 fit with single-user garment data',flush=True)
else:
 for attempt in range(5):
  start=base.copy()
  if attempt:start[:count]+=np.random.default_rng(927+attempt).normal(0,.5,count)
  v,c=fit(residual,start,lo,hi,260)
  if best is None or c<best[1]:best=v,c
  print('## R27 compact carry fit',attempt,c,flush=True)
v,c=best
for side,d in setup.items():
 for role,n in d['controls'].items():
  xyz=np.zeros(3)
  for a,i in idx[side][role]:xyz[a]=v[i]
  rig.pose.bones[n].rotation_euler=xyz
bpy.context.view_layer.update()
new_hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix
mace.matrix_world=new_hand@old_hand.inverted()@old_mace
bpy.context.view_layer.update()
sys.path.insert(0,str(repo/'art/lord/varangian_base/arm_reset_r26'))
from guard import source_guard
guard_report=source_guard(rig,arm,reset)
r,l,z=goals(v);actual={side:np.array(rig.matrix_world@rig.pose.bones['hand_'+side].matrix)@palms[side] for side in ['r','l']}
errors={side:dict(mm=float(np.linalg.norm(actual[side][:3,3]-goal)*1000),axis_deg=float(np.degrees(np.arccos(np.clip((actual[side][:3,2]/np.linalg.norm(actual[side][:3,2]))@z,-1,1))))) for side,goal in [('r',r),('l',l)]}
assert max(e['mm'] for e in errors.values())<2 and max(e['axis_deg'] for e in errors.values())<2,errors
for n,d in baseline_waist.items():
 ob=bpy.data.objects[n];assert cp.digest([list(v.co) for v in ob.data.vertices])==d['raw'];assert cp.digest([[list(x.uv) for x in u.data] for u in ob.data.uv_layers])==d['uv']
candidate=out/'Lord_R27_Carry_Waist.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
receipt=dict(source=str(source),source_sha256=cp.sha_file(source),candidate=str(candidate),candidate_sha256=cp.sha_file(candidate),parameters=v.tolist(),controls={n:list(rig.pose.bones[n].rotation_euler) for d in setup.values() for n in d['controls'].values()},palms={k:x.tolist() for k,x in palms.items()},hands_world={k:x.tolist() for k,x in actual.items()},errors=errors,guard=guard_report,waist_baseline=baseline_waist,status='PROPOSED static carry and waist; visual review pending')
(out/'candidate.json').write_text(json.dumps(receipt,indent=2))
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.render.film_transparent=False;s.render.threads=2
for name,d in [('front',(0,-4,.1)),('quarter',(3,-4,.1)),('left_side',(4,0,.1))]:
 cam=gk.ensure_camera('R27 carry '+name);target=Vector((0,-.05,1.12));cam.location=target+Vector(d);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.23;gk.render_png(cam,out/(name+'.png'),(800,800));print('## R27 view',name,flush=True)
cam=gk.ensure_camera('R27 waist');target=Vector((0,-.06,.98));cam.location=target+Vector((0,-4,.35));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.65;gk.render_png(cam,out/'waist.png',(800,800))
