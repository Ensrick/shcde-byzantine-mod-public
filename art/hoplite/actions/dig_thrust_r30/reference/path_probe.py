"""Bounded read-only native p14→surface→buried-shove path diagnostics."""
from pathlib import Path
import argparse,json,time,math,hashlib,sys
ACTION=Path(__file__).resolve().parent.parent
exec((ACTION.parent/'dig_end_pose_r28/reference/lockout_probe.py').read_text().split('# The initial exact-span seed')[0],globals())
from mathutils import Matrix
parser=argparse.ArgumentParser();parser.add_argument('--variant',default='shared');parser.add_argument('--out',default='out/probe_path_shared.json');args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
OUT=ACTION/args.out
if not OUT.resolve().is_relative_to((ACTION/'out').resolve()):raise ValueError('Only own R30 out is writable')
old=json.loads((ACTION.parent/'dig_end_pose_r28/out/probe_clear_sleeve_C.json').read_text());C=old['params'];F=json.loads((ACTION.parent/'dig_end_pose_r29/end_pose.json').read_text());FINAL=F['params'];SOURCE_M={s:{n:W@pb[n+'_'+s].matrix for n in ('upperarm','lowerarm','hand')} for s in 'lr'};zero={n:0.0 for n in ('lean','drop','forward','shift','turn','shoulder_l','shoulder_drop_l','shoulder_r','shoulder_drop_r')};zero.update(pitch=math.degrees(d.pitch0),yaw=0,roll=0,tip=d.TIP0.copy(),slide_l=0)
def qerr(a,b):return math.degrees(a.to_quaternion().rotation_difference(b.to_quaternion()).angle)
def meshes():
 torso=checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],d.rig);sh=checks.evaluated_triangles(['Byzantine_Left_Forearm_Shield'],d.rig);mesh={};skin={}
 for s in 'lr':
  ar=checks.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+s.upper()],d.rig,s,distal=True);sk=checks.evaluated_triangles(['Male_Peasant_Arms'],d.rig,s,distal=True);mesh[s]={n:checks.overlap_report(ar,o)['narrow_phase'] for n,o in [('cuirass',torso),('shield',sh)]};skin[s]={n:skin_ids(s,sk,o) for n,o in [('cuirass',torso),('shield',sh)]}
 return mesh,skin
source_mesh,source_skin=meshes();allowL=set(source_skin['l']['cuirass']['loop_triangle_ids']);source_fingers={n:pb[n].matrix_basis.copy() for n in d.BASE if any(n.startswith(k) for k in ('thumb_','index_','middle_','ring_','pinky_'))};source_constructor={}
# Measure native source reconstruction separately; never replace the protected endpoint.
d.body(zero,legs=False);solver.previous_applied_twist={}
for s in 'lr':
 solver.apply(s,d.T0@d.G[s],SOURCE[s]['lowerarm']);source_constructor[s]={n:checks.matrix_error(W@pb[n+'_'+s].matrix,SOURCE_M[s][n]) for n in ('upperarm','lowerarm','hand')}
d.body(zero,legs=False);d.shovel.matrix_world=d.T0;solver.previous_applied_twist={};prev={s:{**solver.baseline[s],'shoulder':vec(SOURCE[s]['upperarm']),'elbow':vec(SOURCE[s]['lowerarm']),'wrist':vec(SOURCE[s]['hand']),'upperarm_quaternion':list(solver.upper_quaternion(s,SOURCE[s]['upperarm'],SOURCE[s]['lowerarm'],SOURCE[s]['hand']))} for s in 'lr'}
rows=[];failure=None;start=time.monotonic();last_m={s:{n:SOURCE_M[s][n].copy() for n in ('upperarm','lowerarm','hand')} for s in 'lr'}
samples=[('approach',i/16) for i in range(17)]+[('insert',i/4) for i in range(1,5)]
for phase,u in samples:
 if time.monotonic()-start>58:failure={'gate':'bounded_timeout','phase':phase,'u':u};break
 w=u*u*(3-2*u)
 if phase=='approach':
  p={n:float(zero[n])*(1-w)+float(C[n])*w for n in zero if n!='tip'};p['tip']=d.TIP0.lerp(Vector(C['tip']),w);guide={s:SOURCE[s]['lowerarm'].lerp(Vector(old['arms'][s]['elbow']),w) for s in 'lr'}
  if args.variant=='early_clav':
   cw=min(1,w*1.3);p['shoulder_l']=C['shoulder_l']*cw;p['shoulder_drop_l']=C['shoulder_drop_l']*w
  elif args.variant=='soft_dep':p['shoulder_drop_l']=max(0,C['shoulder_drop_l']*w-2*math.sin(math.pi*w))
 else:
  p={n:float(C[n])*(1-w)+float(FINAL[n])*w for n in zero if n!='tip'};p['tip']=Vector(C['tip']).lerp(Vector(FINAL['tip']),w);delta=p['tip']-Vector(C['tip']);guide={s:Vector(old['arms'][s]['elbow'])+delta for s in 'lr'}
 row={'phase':phase,'u':u,'progress':w,'params':{n:vec(v) if isinstance(v,Vector) else v for n,v in p.items()},'arms':{}}
 if phase=='approach' and u==0:
  for n,M in d.BASE.items():pb[n].matrix_basis=M
  d.shovel.matrix_world=d.T0;bpy.context.view_layer.update();row['exact_source']=True;row['mesh']=source_mesh;row['skin']=source_skin;rows.append(row);continue
 try:
  d.body(p,legs=True);T=d.tool_from_tip(p);d.shovel.matrix_world=T;solver.clearance=d.clearance_factory();solver.minimum_clearance={'torso':.02,'shield':.05};solver.preferred_clearance={'torso':.035,'shield':.075};solver.guide_weight=100
  carried={s:{n:W@pb[n+'_'+s].matrix for n in ('upperarm','lowerarm','hand')} for s in 'lr'}
  for s in 'lr':
   G=d.G[s].copy()
   if s=='l':G.translation.z-=p['slide_l']
   H=T@G;E,a=solver.solve(s,H,guide[s],previous=prev[s]);solver.apply(s,H,E);prev[s]=a;native={n:W@pb[n+'_'+s].matrix for n in ('upperarm','lowerarm','hand')};a.update({'full_contact_error':checks.matrix_error(native['hand'],H),'world_rotation_step_deg':{n:qerr(native[n],last_m[s][n]) for n in native},'rotation_from_source_carried_deg':{n:qerr(native[n],carried[s][n]) for n in native}});row['arms'][s]=a;last_m[s]=native
 except ValueError as ex:failure={'gate':'native_arm_or_leg_or_point_guard','phase':phase,'u':u,'progress':w,'error':str(ex),'params':row['params'],'arms_already_solved':list(row['arms'])};rows.append(row);print('R30_FIRST_FAILURE',json.dumps(failure),flush=True);break
 mesh,skin=meshes();row['mesh']=mesh;row['skin']=skin;flags=[]
 newL=set(skin['l']['cuirass']['loop_triangle_ids'])-allowL
 if newL:flags.append({'gate':'new_left_skin_vs_p14','triangle_ids':sorted(newL)})
 for s,n in [('r','cuirass'),('r','shield'),('l','shield')]:
  if mesh[s][n]['crossing']:flags.append({'gate':'combined_skin_sleeve_crossing','side':s,'equipment':n,'pairs':mesh[s][n]['crossing']})
 if any(row['arms'][s]['full_contact_error'][0]>.0015 or row['arms'][s]['full_contact_error'][1]>.15 for s in 'lr'):flags.append({'gate':'full_grasp_contact'})
 rows.append(row)
 if flags:failure={'phase':phase,'u':u,'progress':w,'flags':flags,'params':row['params']};print('R30_FIRST_FAILURE',json.dumps(failure),flush=True);break
out={'scope':'Native sparse diagnostic path, not animation or approval. Source endpoint is exact p14; source constructor recomposition is recorded separately. Original physical bounds and full RH contact frozen; LH axial source-orientation slide only. Left source inherited seam triangles permitted, all right/shield skin+sleeves strict.','variant':args.variant,'seconds':time.monotonic()-start,'sample_count':len(rows),'pass':failure is None,'failure':failure,'source_constructor_matrix_errors':source_constructor,'original_bounds':solver.bounds,'source_left_skin_allow_ids':sorted(allowL),'source_endpoint_world':{s:{n:vec(SOURCE[s][n]) for n in SOURCE[s]} for s in 'lr'},'rows':rows}
OUT.write_text(json.dumps(out,indent=2));print('R30_PATH_DONE',json.dumps({'variant':args.variant,'samples':len(rows),'seconds':out['seconds'],'pass':out['pass'],'source_constructor':source_constructor}),flush=True)
