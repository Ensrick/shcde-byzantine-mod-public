"""Bounded R31 native static finish study; run on immutable p14 only."""
import bpy,json,math,sys,time,hashlib,itertools,argparse
from pathlib import Path
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent;ACTION=HERE.parent;REPO=HERE.parents[4]
sys.path.insert(0,str(ACTION.parent/'dig_arm_push_r26'))
import build_cycle as d
import validate_cycle as checks
from arm_solver import wrist_decomp
W,pb,solver=d.W,d.pb,d.solver
SOURCE=(ACTION.parent/'dig_r20/out/key/p14.blend').resolve()
SOURCE_SHA='98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4'
if Path(bpy.data.filepath).resolve()!=SOURCE or hashlib.sha256(SOURCE.read_bytes()).hexdigest()!=SOURCE_SHA:raise ValueError('Run on unchanged p14')
ACTION.joinpath('out').mkdir(exist_ok=True)
START=time.monotonic();counts={};best=[];passrow=None;mesh_tests=0
SIDE=Vector((math.cos(math.radians(-20)),math.sin(math.radians(-20)),0));FRONT=Vector((math.sin(math.radians(-20)),-math.cos(math.radians(-20)),0));DOWN=Vector((0,0,-1))
INITIAL_OFFSET=.255
ap=argparse.ArgumentParser();ap.add_argument('--constant',action='store_true');ap.add_argument('--basename',default='probe_finish')
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
SLIDES=(.255,) if args.constant else (.255,.275,.295,.315)
if not args.basename.startswith('probe_') or '/' in args.basename or '\\' in args.basename:raise ValueError('Only probe_ output names allowed')
def vec(v):return [float(x) for x in v]
def count(k):counts[k]=counts.get(k,0)+1
def circle(s,S,H,T):
 try:C,r,u=solver._circle(s,S,H.translation)
 except ValueError:return []
 g=DOWN-u*DOWN.dot(u)
 if g.length<1e-8:return []
 g.normalize();w=u.cross(g).normalized();out=[]
 for phi in range(-180,180,3):
  E=C+r*(g*math.cos(math.radians(phi))+w*math.sin(math.radians(phi)));q=E-S;dp=(E-C).dot(g)
  if s=='r' and (dp<.003 or q.dot(FRONT)<.045 or -q.z<.07):continue
  a=wrist_decomp(s,S,E,H.translation,H.to_3x3(),solver.axes[s],T.to_3x3().col[2])
  if a is None:continue
  a['elbow_flexion']=180-math.degrees((S-E).angle(H.translation-E))
  margin=min(min(a[n]-solver.bounds[s][n][0],solver.bounds[s][n][1]-a[n]) for n in ('supination','extension','deviation_radial'))
  if margin<.05 or not solver.bounds[s]['elbow_flexion'][0]<=a['elbow_flexion']<=solver.bounds[s]['elbow_flexion'][1]:continue
  if s=='r' and not 8<=a['elbow_flexion']<=35.001:continue
  score=-(dp+margin*.001) if s=='r' else (E-d.base_E[s]).length-margin*.002
  out.append((score,E,a,margin,dp))
 return sorted(out,key=lambda a:a[0])
def meshes():
 torso=checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],d.rig);sh=checks.evaluated_triangles(['Byzantine_Left_Forearm_Shield'],d.rig)
 return {s:{n:checks.overlap_report(checks.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+s.upper()],d.rig,s,distal=True),o)['narrow_phase'] for n,o in [('cuirass',torso),('shield',sh)]} for s in 'lr'}
def native(b,p,T,H,cs):
 global passrow,mesh_tests
 try:knees=d.body(b,legs=True)
 except ValueError as ex:count('leg:'+str(ex));return False
 solver.clearance=d.clearance_factory();safe={}
 for s in 'lr':
  S=(W@pb['upperarm_'+s].matrix).translation
  safe[s]=[c for c in cs[s] if all(solver.clearance(s,S,c[1],H[s].translation)[n]>=v for n,v in [('torso',.02),('shield',.05)])]
 if not all(safe.values()):count('point_clearance');return False
 for rc,lc in itertools.product(safe['r'][:2],safe['l'][:2]):
  if time.monotonic()-START>57:return False
  d.body(b,legs=True);solver.previous_applied_twist={};chosen={'r':rc,'l':lc}
  try:
   for s in 'lr':solver.apply(s,H[s],chosen[s][1])
  except ValueError as ex:count('native_apply:'+str(ex));continue
  d.shovel.matrix_world=T;d.soil.hide_render=True;bpy.context.view_layer.update();mesh=meshes();mesh_tests+=1
  arms={}
  for s in 'lr':
   S=(W@pb['upperarm_'+s].matrix).translation;E=(W@pb['lowerarm_'+s].matrix).translation;Ha=W@pb['hand_'+s].matrix
   a=wrist_decomp(s,S,E,Ha.translation,Ha.to_3x3(),solver.axes[s],T.to_3x3().col[2]);a['elbow_flexion']=180-math.degrees((S-E).angle(Ha.translation-E))
   a.update(shoulder=vec(S),elbow=vec(E),wrist=vec(Ha.translation),wrist_margin_deg=chosen[s][3],elbow_down_pole_m=chosen[s][4],full_contact_error=checks.matrix_error(Ha,H[s]));arms[s]=a
  row={'params':{**b,**p},'initial_lh_offset_m':INITIAL_OFFSET,'lh_travel_from_revised_start_m':p['slide_l']-INITIAL_OFFSET,'nominal_calibrated_lh_station_m':.78-p['slide_l'],'arms':arms,'knees_deg':knees,'combined_skin_sleeve_pairs':mesh,'original_arm_bounds':solver.bounds}
  crosses=sum(mesh[s][n]['crossing'] for s in 'lr' for n in ('cuirass','shield'))
  if crosses:
   count('actual_combined_mesh');best.append(row);best.sort(key=lambda q:sum(q['combined_skin_sleeve_pairs'][s][n]['crossing'] for s in 'lr' for n in ('cuirass','shield')));best[:]=best[:4];continue
  # Freeze this disposable one-pose scene only, never the protected source.
  pose={n:pb[n].matrix_basis.copy() for n in d.BASE}
  for o in (d.rig,d.shovel,d.soil,d.shield):o.animation_data_clear()
  for n,M in pose.items():pb[n].matrix_basis=M
  d.shovel.matrix_world=T;d.soil.hide_render=True;bpy.context.scene.frame_start=bpy.context.scene.frame_end=1
  bpy.context.preferences.filepaths.save_version=0;path=ACTION/'out'/f'{args.basename}.blend';bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
  row.update(scene=path.relative_to(REPO).as_posix(),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),basis={n:[vec(r) for r in pb[n].matrix_basis] for n in d.BASE},shovel_world=[vec(r) for r in T],shield_world=[vec(r) for r in d.shield.matrix_world])
  (ACTION/'out'/f'{args.basename}.json').write_text(json.dumps(row,indent=2)+'\n');passrow=row
  print('R31_FINISH_PASS',json.dumps({n:row[n] for n in ('params','arms','knees_deg','combined_skin_sleeve_pairs','scene','sha256')}),flush=True);return True
 return False
# Place fixed RH wrist on a nearstraight sphere, derive rigid shovel tip XY,
# then test complete LH contact at the authorized revised station.
for lean,drop,lp,ld,rp,rd in itertools.product((0,-6,-12),(.22,.20,.18),(30,20),(25,35),(15,0,30),(0,15,-15)):
 if time.monotonic()-START>58 or passrow:break
 b={'lean':lean,'drop':drop,'forward':0,'shift':0,'turn':0,'shoulder_l':lp,'shoulder_drop_l':ld,'shoulder_r':rp,'shoulder_drop_r':rd};d.body(b,legs=False);S={s:(W@pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'}
 for pitch,yaw,roll in itertools.product((48,45,40),(15,30,0,-15),(10,0,20,-10)):
  if time.monotonic()-START>58 or passrow:break
  p={'pitch':pitch,'yaw':yaw,'roll':roll,'tip':[0,0,-.06]};T0=d.tool_from_tip(p);offset=(T0@d.G['r']).translation;vertical=offset.z-S['r'].z
  for flex,az in itertools.product((30,20,35,12),range(-60,31,10)):
   la,lb=solver.lengths['r'];span=math.sqrt(la*la+lb*lb+2*la*lb*math.cos(math.radians(flex)));r2=span*span-vertical*vertical
   if r2<=0:count('right_vertical');continue
   rr=math.sqrt(r2);Wr=S['r']+Vector((math.sin(math.radians(az))*rr,-math.cos(math.radians(az))*rr,vertical));tip=Vector((Wr.x-offset.x,Wr.y-offset.y,-.06))
   if not(-.15<=tip.x<=.65 and -1.25<=tip.y<=-.45):count('placement');continue
   p['tip']=vec(tip);T=d.tool_from_tip(p);H={'r':T@d.G['r']};count('targets')
   for slide in SLIDES:
    if slide-INITIAL_OFFSET>.060001:continue
    G=d.G['l'].copy();G.translation.z-=slide;H['l']=T@G
    if (H['l'].translation-S['l']).length>sum(solver.lengths['l'])-.0002:count('left_reach');continue
    cs={'r':circle('r',S['r'],H['r'],T)}
    if not cs['r']:count('right_original_wrist_downpole');continue
    cs['l']=circle('l',S['l'],H['l'],T)
    if not cs['l']:count('left_original_wrist');continue
    count('both_wrist');p['slide_l']=slide
    if native(b,p,T,H,cs):break
   if passrow or time.monotonic()-START>58:break
summary={'scope':'Bounded native static finish only. Revised constant starting LH midpoint offset .255 m; up to .06 m subsequent axial travel. Original palm/radial/fingers and RH contact, original caps/native lengths/assets/source feet/shield preserved. No animation or acceptance claim.','pass':bool(passrow),'elapsed_s':time.monotonic()-START,'counts':counts,'native_mesh_tests':mesh_tests,'target':None if passrow is None else {k:v for k,v in passrow.items() if k not in ('basis','shovel_world','shield_world')},'closest_actual_mesh_rejections':best}
(ACTION/'out'/f'{args.basename}_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
if hashlib.sha256(SOURCE.read_bytes()).hexdigest()!=SOURCE_SHA:raise RuntimeError('Source changed')
print('R31_FINISH_DONE',json.dumps({k:summary[k] for k in ('pass','elapsed_s','counts','native_mesh_tests')}),flush=True)
