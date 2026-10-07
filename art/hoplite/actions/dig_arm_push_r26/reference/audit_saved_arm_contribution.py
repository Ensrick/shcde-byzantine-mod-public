"""Read-only R26 reopened arm contribution and dynamic grasp audit."""
import bpy,json,math,hashlib,sys
from pathlib import Path
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;ACTION=HERE.parent;REPO=HERE.parents[4]
sys.path.insert(0,str(ACTION))
from arm_solver import _key_pose_matrices,hand_axes,wrist_decomp
from contact_path import scalar_at,contact_matrix
def cli_path(flag,default):
 value=Path(sys.argv[sys.argv.index(flag)+1]) if flag in sys.argv else default
 return (REPO/value).resolve() if not value.is_absolute() else value.resolve()
recipe_path=cli_path('--recipe',ACTION/'cycle.json');checks_path=cli_path('--checks',ACTION/'out/reopened_checks_c.json');output_path=cli_path('--out',HERE/'r26_arm_contribution_audit.json')
if not output_path.is_relative_to(ACTION.resolve()) or output_path.suffix!='.json':raise ValueError('Audit output must remain a JSON file in R26')
P=json.loads(recipe_path.read_text());K=json.loads((ACTION.parent/'dig_r20'/'out/key/p14_key.json').read_text())
SAVED=Path(bpy.data.filepath).resolve()
if '--expected-sha' in sys.argv:
 expected=sys.argv[sys.argv.index('--expected-sha')+1]
 if hashlib.sha256(SAVED.read_bytes()).hexdigest()!=expected:raise ValueError('Explicit saved candidate SHA mismatch')
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];W=rig.matrix_world.copy();pb=rig.pose.bones
FK=_key_pose_matrices(rig,K['basis']);SOURCE={n:W@M for n,M in FK.items()};G={s:Matrix(K['hand_rel'][s]) for s in 'lr'}
TM0=SOURCE['spine_02'];scene=bpy.context.scene;FPS=scene.render.fps/scene.render.fps_base
BODY=('pelvis','spine_01','spine_02','spine_03')
FINGERS=[n for n in K['basis'] if n.startswith(('thumb','index','middle','ring','pinky'))]
BOUNDS={'l':{'supination':(30,95),'extension':(0,55),'deviation_radial':(-35,20),'elbow_flexion':(3,150)},'r':{'supination':(-80,95),'extension':(-55,65),'deviation_radial':(-35,20),'elbow_flexion':(3,150)}}
AXES={s:hand_axes(rig,s) for s in 'lr'};SIDE=Vector((math.cos(math.radians(-20)),math.sin(math.radians(-20)),0));FRONT=Vector((math.sin(math.radians(-20)),-math.cos(math.radians(-20)),0))
def v(x):return [float(q) for q in x]
def angle(a,b):
 q=a.to_quaternion().rotation_difference(b.to_quaternion()).normalized()
 return math.degrees(2*math.atan2(Vector((q.x,q.y,q.z)).length,abs(q.w)))
def delta(a,b):return {'position_m':(a.translation-b.translation).length,'rotation_deg':angle(a,b),'matrix_element':max(abs(a[i][j]-b[i][j]) for i in range(4) for j in range(4))}
def set_t(t):
 frame=scene.frame_start+t*FPS;scene.frame_set(math.floor(frame),subframe=frame-math.floor(frame));bpy.context.view_layer.update()
def row(t):
 T=bpy.data.objects['B3_Shovel'].matrix_world;TM=W@pb['spine_02'].matrix;carry=TM@TM0.inverted()
 r={'t':t,'tip':v(T@Vector((0,0,1.3))),'slide_l_m':scalar_at(P['knots'],t,'slide_l'),'arms':{}}
 for s in 'lr':
  S,E,H=[(W@pb[n+'_'+s].matrix).translation.copy() for n in ('upperarm','lowerarm','hand')]
  BS,BE,BH=[SOURCE[n+'_'+s].translation for n in ('upperarm','lowerarm','hand')]
  shoulder_delta=S-carry@BS;ecarry=carry@BE;hcarry=carry@BH
  erel=E-S;out={'S':v(S),'E':v(E),'W':v(H),'flex_deg':180-math.degrees((S-E).angle(H-E)),
    'elbow_relative_S':v(erel),'body_side_m':erel.dot(SIDE),'body_front_m':erel.dot(FRONT),'below_own_shoulder_m':-erel.z,
    'world_elbow_delta':v(E-BE),'world_wrist_delta':v(H-BH),'source_elbow_drop_m':BE.z-E.z,'source_wrist_drop_m':BH.z-H.z,
    'torso_carried_elbow_delta':v(ecarry-BE),'torso_carried_wrist_delta':v(hcarry-BH),
    'shoulder_delta_after_torso_carry':v(shoulder_delta),'humerus_relative_elbow_delta':v(E-ecarry-shoulder_delta),
    'wrist_delta_after_torso_and_shoulder_carry':v(H-hcarry-shoulder_delta),
    'torso_carried_wrist_displacement_m':(hcarry-BH).length,'wrist_arm_residual_m':(H-hcarry).length,
    'shoulder_displacement_m':shoulder_delta.length,'humerus_relative_elbow_displacement_m':(E-ecarry-shoulder_delta).length,
    'humerus_direction_change_source_deg':math.degrees((BE-BS).angle(E-S)),
    'upperarm_full_world_rotation_source_deg':angle(W@pb['upperarm_'+s].matrix,SOURCE['upperarm_'+s]),
    'clavicle_world_rotation_source_deg':angle(W@pb['clavicle_'+s].matrix,SOURCE['clavicle_'+s])}
  geom=wrist_decomp(s,S,E,H,(W@pb['hand_'+s].matrix).to_3x3(),AXES[s],T.to_3x3().col[2]);geom['elbow_flexion']=out['flex_deg'];out['anatomy']=geom
  r['arms'][s]=out
 return r
maxima={'body_basis_matrix_element':0,'body_world_matrix_element':0,'body_world_position_m':0,'body_world_rotation_deg':0,'finger_basis_matrix_element':0,'segment_length_error_m':0,'hand_scale_error':0,'torso_carried_right_wrist_m':0}
contacts={s:{'position_m':0,'rotation_deg':0,'matrix_element':0} for s in 'lr'};native_contacts={s:dict(contacts[s]) for s in 'lr'}
overrun={s:{n:0 for n in BOUNDS[s]} for s in 'lr'};ranges={s:{n:[1e9,-1e9] for n in BOUNDS[s]} for s in 'lr'}
rotation_bones=[n+'_'+s for s in 'lr' for n in ('clavicle','upperarm','lowerarm','hand')]
steps={n:{'maximum_native_basis_rotation_step_deg':0,'frame':None,'minimum_half_raw_quaternion_length':1} for n in rotation_bones};previous={}
first={};compact=[];fails=[]
for q in range(2*(scene.frame_end-scene.frame_start)+1):
 frame=scene.frame_start+q/2;t=(frame-scene.frame_start)/FPS;set_t(t);T=bpy.data.objects['B3_Shovel'].matrix_world;r=row(t)
 for n in BODY:
  maxima['body_basis_matrix_element']=max(maxima['body_basis_matrix_element'],max(abs(pb[n].matrix_basis[i][j]-K['basis'][n][i][j]) for i in range(4) for j in range(4)))
  z=delta(W@pb[n].matrix,SOURCE[n]);maxima['body_world_matrix_element']=max(maxima['body_world_matrix_element'],z['matrix_element']);maxima['body_world_position_m']=max(maxima['body_world_position_m'],z['position_m']);maxima['body_world_rotation_deg']=max(maxima['body_world_rotation_deg'],z['rotation_deg'])
 for n in FINGERS:maxima['finger_basis_matrix_element']=max(maxima['finger_basis_matrix_element'],max(abs(pb[n].matrix_basis[i][j]-K['basis'][n][i][j]) for i in range(4) for j in range(4)))
 for s in 'lr':
  target=T@contact_matrix(G[s],s,r['slide_l_m']);z=delta(W@pb['hand_'+s].matrix,target)
  for n in z:
   contacts[s][n]=max(contacts[s][n],z[n])
   if q%2==0:native_contacts[s][n]=max(native_contacts[s][n],z[n])
  a=r['arms'][s];pts=[Vector(a[n]) for n in ('S','E','W')];base_pts=[SOURCE[n+'_'+s].translation for n in ('upperarm','lowerarm','hand')]
  for i in (0,1):maxima['segment_length_error_m']=max(maxima['segment_length_error_m'],abs((pts[i+1]-pts[i]).length-(base_pts[i+1]-base_pts[i]).length))
  maxima['hand_scale_error']=max(maxima['hand_scale_error'],max(abs(pb['hand_'+s].scale[i]-1) for i in range(3)))
  for n,(lo,hi) in BOUNDS[s].items():
   value=a['anatomy'][n];ranges[s][n][0]=min(ranges[s][n][0],value);ranges[s][n][1]=max(ranges[s][n][1],value);overrun[s][n]=max(overrun[s][n],lo-value,value-hi)
 maxima['torso_carried_right_wrist_m']=max(maxima['torso_carried_right_wrist_m'],r['arms']['r']['torso_carried_wrist_displacement_m'])
 for n in rotation_bones:
  raw=pb[n].rotation_quaternion;length=math.sqrt(sum(x*x for x in raw))
  if q%2:steps[n]['minimum_half_raw_quaternion_length']=min(steps[n]['minimum_half_raw_quaternion_length'],length)
  else:
   now=pb[n].matrix_basis.copy()
   if n in previous:
    deg=angle(now,previous[n])
    if deg>steps[n]['maximum_native_basis_rotation_step_deg']:steps[n]['maximum_native_basis_rotation_step_deg']=deg;steps[n]['frame']=frame
   previous[n]=now
 a=r['arms']['r']
 if t<=P['drive_time']+1e-7:
  for name,cond in [('elbow_front_of_own_shoulder',a['body_front_m']>0),('elbow_below_own_shoulder',a['below_own_shoulder_m']>0),('elbow_front14cm_down10cm_side12cm',a['body_front_m']>=.14 and a['below_own_shoulder_m']>=.1 and abs(a['body_side_m'])<=.12)]:
   if cond and name not in first:first[name]={'t':t,'frame':frame,'front_m':a['body_front_m'],'down_m':a['below_own_shoulder_m'],'side_m':a['body_side_m']}
 if q%2==0:compact.append({'t':t,'frame':frame,'Rfront':a['body_front_m'],'Rdown':a['below_own_shoulder_m'],'Rside':a['body_side_m'],'Rflex':a['flex_deg'],'Rupper_swing':a['humerus_direction_change_source_deg'],'Rarm_residual':a['wrist_arm_residual_m'],'Lslide':r['slide_l_m'],'tip_z':r['tip'][2]})
events=[]
for name,t in [('source',0),('entry_quarter',P['drive_time']*.25),('entry_half',P['drive_time']*.5),('entry_three_quarters',P['drive_time']*.75),('shove',P['drive_time']),('recovery_half',(P['drive_time']+P['duration'])/2),('end',P['duration'])]:
 set_t(t);rr=row(t);rr['event']=name;events.append(rr)
 if name=='shove':
  o=bpy.data.objects['B3_Shovel'];eo=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=eo.to_mesh()
  try:
   ids={i for poly in me.polygons if o.data.materials[poly.material_index] and 'iron' in o.data.materials[poly.material_index].name.lower() for i in poly.vertices}
   verts=[eo.matrix_world@me.vertices[i].co for i in ids]
   rr['blade_evaluated_bounds']={'vertex_count':len(verts),'minimum_xyz':[min(v[i] for v in verts) for i in range(3)],'maximum_xyz':[max(v[i] for v in verts) for i in range(3)],'vertices_below_ground':sum(v.z<0 for v in verts)}
  finally:eo.to_mesh_clear()
for name,limit in [('body_basis_matrix_element',1e-5),('body_world_position_m',1e-5),('body_world_rotation_deg',.001),('finger_basis_matrix_element',1e-5),('segment_length_error_m',1e-5)]:
 if maxima[name]>limit:fails.append({'check':name,'value':maxima[name],'limit':limit})
for s in 'lr':
 if contacts[s]['position_m']>.001 or contacts[s]['rotation_deg']>.1:fails.append({'check':s+'_full_dynamic_contact','errors':contacts[s]})
 for n,value in overrun[s].items():
  if value>1e-4:fails.append({'check':s+'_'+n+'_original_range_overrun','deg':value})
out={'scope':'Read-only reopened native+half-frame R26 contribution audit. Root/pelvis/spines and fingers are compared with p14; complete right contact stays fixed and complete left contact differs only by authored axial translation. Geometric torso/shoulder/arm contribution decomposition, not an independent mesh/pixel quality certification.',
 'scene':SAVED.relative_to(REPO).as_posix(),'sha256':hashlib.sha256(SAVED.read_bytes()).hexdigest(),'recipe':recipe_path.relative_to(REPO).as_posix(),'source':'art/hoplite/actions/dig_r20/out/key/p14.blend',
 'native_frames':len(compact),'native_plus_half_samples':2*(scene.frame_end-scene.frame_start)+1,'fps':FPS,'maxima':maxima,'complete_dynamic_contact_max_errors':contacts,'native_complete_dynamic_contact_max_errors':native_contacts,
 'original_bounds':BOUNDS,'anatomy_ranges':ranges,'anatomy_overrun_deg':overrun,'native_local_rotation_steps':steps,'first_entry_crossings':first,'events':events,'native_compact_progression':compact,'failures':fails,
 'soil_enabled':P.get('soil_enabled',True),'status':'MEASURED_NO_LISTED_FAILURE' if not fails else 'DIAGNOSTIC_FAILURE'}
def file_receipt(path):return {'path':path.relative_to(REPO).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
out['pinned_inputs']={name:file_receipt(path) for name,path in [('source_scene',ACTION.parent/'dig_r20/out/key/p14.blend'),('source_key',ACTION.parent/'dig_r20/out/key/p14_key.json'),('recipe',recipe_path),('builder',ACTION/'build_cycle.py'),('arm_solver',ACTION/'arm_solver.py'),('contact_path',ACTION/'contact_path.py'),('validator',ACTION/'validate_cycle.py'),('audit_script',Path(__file__).resolve())]}
if checks_path.exists():
 check=json.loads(checks_path.read_text())
 if check['candidate_sha256']!=out['sha256']:raise ValueError('Reopened checks do not match audited saved candidate')
 out['pinned_reopened_checks']={**file_receipt(checks_path),'candidate_sha256':check['candidate_sha256'],'mechanical_checks_passed':check['mechanical_checks_passed'],'sample_count':check['sample_count'],'native_count':check['full_frame_samples'],'failure_count':len(check['failures']),'mesh_review_status':check['mesh_review_status']}
output_path.write_text(json.dumps(out,indent=2));print('R26_ARM_CONTRIBUTION',json.dumps({k:out[k] for k in ('scene','sha256','native_frames','native_plus_half_samples','maxima','complete_dynamic_contact_max_errors','first_entry_crossings','failures')}),flush=True)
print('R26_SHOVE_EVENT',json.dumps(next(r for r in events if r['event']=='shove')),flush=True)
