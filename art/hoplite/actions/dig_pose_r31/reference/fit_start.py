"""Bounded native lowered working-start fitting; p14 is read-only calibration."""
import bpy,json,sys,time,math,hashlib,itertools
from pathlib import Path
from mathutils import Vector,Matrix
H=Path(__file__).resolve().parent.parent;REPO=H.parents[3]
sys.path.insert(0,str(H.parent/'dig_arm_push_r26'))
import build_cycle as d
import validate_cycle as checks
sys.path.insert(0,str(H.parent/'dig_end_pose_r28/reference'))
# Reuse only read-only native skin identities, not the historical target search.
namespace={'__file__':str(H.parent/'dig_end_pose_r28/reference/lockout_probe.py')}
exec((H.parent/'dig_end_pose_r28/reference/lockout_probe.py').read_text(encoding='utf-8').split('# The initial exact-span seed')[0],namespace)
skin_ids=namespace['skin_ids']
pb,W,solver=d.pb,d.W,d.solver
SOURCE=(H.parent/'dig_r20/out/key/p14.blend').resolve()
if Path(bpy.data.filepath).resolve()!=SOURCE:raise ValueError('Load protected p14')
SOURCE_SHA=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
if SOURCE_SHA!='98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4':raise ValueError('Changed protected p14')
def vec(v):return [float(x) for x in v]
def meshes():
 torso=checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],d.rig)
 sh=checks.evaluated_triangles(['Byzantine_Left_Forearm_Shield'],d.rig)
 out={}
 for s in 'lr':
  arms=checks.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+s.upper()],d.rig,s,distal=True)
  skin=checks.evaluated_triangles(['Male_Peasant_Arms'],d.rig,s,distal=True)
  out[s]={n:{'combined':checks.overlap_report(arms,o)['narrow_phase'],'skin':skin_ids(s,skin,o)} for n,o in [('cuirass',torso),('shield',sh)]}
 return out
source_mesh=meshes();allow=set(source_mesh['l']['cuirass']['skin']['loop_triangle_ids'])
start=time.monotonic();counts={};trials=[];best=None
def reject(k):counts[k]=counts.get(k,0)+1
def attempt(p):
 global best
 try:
  knees=d.body(p,legs=True);T=d.tool_from_tip(p);d.shovel.matrix_world=T
  guide={s:(W@pb['lowerarm_'+s].matrix).translation.copy() for s in 'lr'}
  solver.clearance=d.clearance_factory();solver.minimum_clearance={'torso':.02,'shield':.05};solver.preferred_clearance={'torso':.035,'shield':.075};solver.guide_weight=100;solver.previous_applied_twist={};solver.selection_interior_margin_deg=.05
  arms={}
  for s in 'lr':
   G=d.G[s].copy()
   if s=='l':G.translation.z-=p['slide_l']
   Mh=T@G
   E,a=solver.solve(s,Mh,guide[s],previous=None);solver.apply(s,Mh,E)
   a['full_contact_error']=checks.matrix_error(W@pb['hand_'+s].matrix,Mh);arms[s]=a
  gaze=d.look_at({'tip':Vector(p['tip'])},T)
  mesh=meshes()
  if set(mesh['l']['cuirass']['skin']['loop_triangle_ids'])-allow:reject('new_left_skin');return False
  if any(mesh[s][n]['combined']['crossing'] for s,n in [('r','cuirass'),('r','shield'),('l','shield')]):reject('other_skin_sleeve_crossings');return False
  row={'params':p,'arms':arms,'knees_deg':knees,'mesh':mesh,'gaze_error_deg':gaze,'source_left_skin_ids':sorted(allow)}
  best=row
  for o in (d.rig,d.shovel,d.soil,d.shield):o.animation_data_clear()
  d.soil.hide_render=True;d.soil.matrix_world=Matrix(d.K['soil'])
  bpy.context.scene.frame_start=bpy.context.scene.frame_end=1
  bpy.context.preferences.filepaths.save_version=0
  path=H/'out/start_probe.blend';bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
  row.update(scene=path.relative_to(REPO).as_posix(),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
   basis={n:[vec(q) for q in pb[n].matrix_basis] for n in d.BASE},shovel_world=[vec(q) for q in T],
   shield_world=[vec(q) for q in d.shield.matrix_world])
  (H/'out/start_probe.json').write_text(json.dumps(row,indent=2)+'\n',encoding='utf-8')
  print('R31_START_PASS',json.dumps({k:row[k] for k in ('params','scene','sha256','knees_deg')}),flush=True)
  return True
 except ValueError as ex:
  reject(str(ex).split(':')[0])
  if len(trials)<6:trials.append({'params':p,'error':str(ex)})
  return False

# Deterministic small candidates: lower tool, steady mid-shaft left socket,
# preloaded legs and less forward trunk lean than p14; no arm-length changes.
for lean,drop,tipz,dx,dy,yaw,roll in itertools.product((0,-8),(.12,.16),(.18,),(.10,.16),(-.05,-.12),(-15,0,15),(0,10)):
 if time.monotonic()-start>58:reject('bounded_timeout');break
 p={'lean':lean,'drop':drop,'forward':0,'shift':0,'turn':0,'shoulder_l':15,'shoulder_drop_l':15,'shoulder_r':0,'shoulder_drop_r':0,'pitch':math.degrees(d.pitch0),'yaw':yaw,'roll':roll,'tip':[float(d.TIP0.x)+dx,float(d.TIP0.y)+dy,tipz],'slide_l':.255}
 if attempt(p):break
if hashlib.sha256(SOURCE.read_bytes()).hexdigest()!=SOURCE_SHA:raise RuntimeError('Source changed')
summary={'pass':best is not None,'counts':counts,'first_native_failures':trials,'seconds':time.monotonic()-start,'scope':'One static lowered working-start fit; original RH grasp and LH source orientation/radial/fingers. LH station is set from start; no motion/travel is authored.'}
(H/'out/start_probe_summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
print('R31_START_DONE',json.dumps(summary),flush=True)
