"""Reopen saved native action: original caps, contact centers and full/half poses.

Same-agent technical pass, not independent QA or artistic/equipment acceptance.
"""
import sys,json,math,importlib.util
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
def module(name,p):
 spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
helpers=module('_r47_saved_geometry',A/'dig_natural_arms_r38/inspect_motion_stow_reference.py');c=helpers.c
solver,rig,fingers=init();source_assets=c.capture_assets()
# Capture immutable source asset data on original source, not reopened AJ.
bpy.ops.wm.open_mainfile(filepath=str(A/'dig_r20/out/key/p14.blend'));bpy.context.scene.frame_set(16);source_assets=c.capture_assets();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
source_skin={s:helpers.crossed(c.evaluated_triangles(['Male_Peasant_Arms'],rig,s,distal=True),c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig)) for s in 'lr'}
record=json.loads((H/'out/motion_native.json').read_bytes());scene_path=ROOT/record['scene'];assert sha(scene_path)==record['sha256']
bpy.ops.wm.open_mainfile(filepath=str(scene_path));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];solver.bind(rig);pb=rig.pose.bones;W=rig.matrix_world.copy();tool=bpy.data.objects['B3_Shovel'];shield=bpy.data.objects['Byzantine_Left_Forearm_Shield']
level=json.loads((H/'out/level_start.json').read_bytes());G={s:Matrix(level['G'][s]) for s in 'lr'};mount=Matrix(record['shield_mount']);scene=bpy.context.scene
obs=json.loads((A/'dig_dgrip_reset_r43/closed_hand_observations.json').read_bytes());cavity={s:Vector([sum(obs[s]['finger_joints'][f+'_0'+str(j)+'_'+s][p][i] for f in ('index','middle','ring','pinky') for j,p in ((1,'head'),(2,'head'),(3,'head'),(3,'tail')))/16 for i in range(3)]) for s in 'lr'}
def err(M,N):return max(abs(M[i][j]-N[i][j]) for i in range(4) for j in range(4))
def pose():return {'basis':{b.name:mat(b.matrix_basis) for b in pb},'tool':mat(tool.matrix_world),'shield':mat(shield.matrix_world)}
scene.frame_set(1);start=pose();feet={s:(W@pb['foot_'+s].matrix).copy() for s in 'lr'};pelvis=(W@pb['pelvis'].matrix).copy();fail=[];rows=[];previous=None;geometry=[]
for q in range((scene.frame_end-1)*2+1):
 frame=1+q/2;scene.frame_set(math.floor(frame),subframe=frame%1);bpy.context.view_layer.update();T=tool.matrix_world.copy();audit=solver.guard.audit(rig);viol=[]
 if not audit['passed']:viol.append({'original_native_guard':audit['failures']})
 arms={};legs={}
 for s in 'lr':
  S,E,M=[W@pb[n+'_'+s].matrix for n in ('upperarm','lowerarm','hand')];Sc,Ec,Wr=S.translation,E.translation,M.translation
  f=(M.to_3x3()@solver.axes[s][0]).normalized();palm=(M.to_3x3()@solver.axes[s][2]).z;dot=f.dot((Wr-Ec).normalized())
  actual_center=T.inverted()@(M@cavity[s]);nominal_center=G[s]@cavity[s];lateral=Vector((actual_center.x-nominal_center.x,actual_center.y-nominal_center.y,0)).length;station=actual_center.z-nominal_center.z
  if dot<math.cos(math.radians(30)):viol.append('wrist_direction_'+s)
  if (s=='l' and palm<.05) or (s=='r' and palm>-.05):viol.append('grip_role_'+s)
  if lateral>2e-4 or (s=='l' and not -.0802<=station<=.0002) or (s=='r' and abs(station)>.0002):viol.append('grip_center_'+s)
  arms[s]={'S':list(Sc),'E':list(Ec),'W':list(Wr),'positive_wrist_dot':dot,'palm_z':palm,'contact_lateral_error_m':lateral,'axial_station_delta_m':station,'elbow_flex_deg':math.degrees((Ec-Sc).angle(Wr-Ec))}
  hip,knee,foot=[(W@pb[n+'_'+s].matrix).translation for n in ('thigh','calf','foot')];flex=math.degrees((knee-hip).angle(foot-knee));sole_error=err(W@pb['foot_'+s].matrix,feet[s]);axis=(foot-hip).normalized();pole=knee-hip-axis*(knee-hip).dot(axis);forward=pole.dot(Vector((0,-1,0)));legs[s]={'flex':flex,'sole_error':sole_error,'forward_dot':forward}
  if not 4<flex<75 or sole_error>2e-5 or forward<=0:viol.append('planted_native_forward_knee_'+s)
 hip_displacement=(W@pb['pelvis'].matrix).translation-pelvis.translation
 if 193<=frame<=225 and T.to_3x3().col[1].z<.5:viol.append('corrected_scoop_not_up_during_lift')
 if max(err(pb[n].matrix_basis,M) for n,M in fingers.items())>2e-5:viol.append('closed_fingers')
 if err((W@pb['spine_02'].matrix).inverted()@shield.matrix_world,mount)>2e-4:viol.append('back_shield_mount')
 bar=abs(T.to_3x3().col[0].z)
 if bar>1e-5:viol.append('crossbar_not_horizontal')
 if previous:
  for n in ('upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r'):
   step=math.degrees((W@pb[n].matrix).to_quaternion().rotation_difference(previous[n]).angle)
   if min(step,360-step)>1.025:viol.append('rotation_half_step_'+n)
 previous={n:(W@pb[n].matrix).to_quaternion().copy() for n in ('upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r')}
 rows.append({'frame':frame,'passed':not viol,'failures':viol,'arms':arms,'legs':legs,'hip_displacement':list(hip_displacement),'cup_up_dot':T.to_3x3().col[1].z,'crossbar_tilt_deg':math.degrees(math.asin(bar)),'blade_bottom':min((T@v.co).z for v in tool.data.vertices)})
 if viol:fail.append(rows[-1])
 # Actual equipped surface checks at all named phases plus between neighborhoods,
 # recorded separately, never folded into the upper-body numerical pass.
 if q%48==0 or q==2*(scene.frame_end-1):
  geometry.append({'frame':frame,'actual_geometry':helpers.geometry(rig,source_skin)})
scene.frame_set(scene.frame_end);end=pose();loop=max(err(Matrix(start['basis'][n]),Matrix(end['basis'][n])) for n in start['basis']);loop=max(loop,err(Matrix(start['tool']),Matrix(end['tool'])),err(Matrix(start['shield']),Matrix(end['shield'])))
if loop>2e-5:fail.append({'check':'exact_loop_recovery','error':loop})
assets=c.capture_assets();character_pass=assets['rest']==source_assets['rest'] and all(assets['meshes'].get(n)==v for n,v in source_assets['meshes'].items() if n!='B3_Shovel')
if not character_pass:fail.append({'check':'source_assets'})
report={'schema':'hoplite_r47_saved_full_half_check/1','passed':not fail,'source_scene':record['scene'],'sha256':sha(scene_path),'rows':rows,'failures':fail,'loop_error':loop,'source_assets_passed':character_pass,'mesh_sample_count':len(geometry),'mesh_samples':geometry,'equipped_geometry_passed':False,'actual_grasp_surface_verified':False,'author_approved':False,'installed':False,'scope':'Same-agent saved-scene second pass. 769 full/half native pose checks; grasp centers/stations/roles, forward wrists, planted feet/forward knees/fingers/moving pelvis/shield, corrected cup during lift and recovery. Surface crossing samples reported separately; not complete grasp or equipment clearance.'}
(H/'out/saved_motion_checks.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print('SAVED_MOTION_CHECK',report['passed'],len(rows),len(fail),loop,len(geometry),flush=True)
if fail:raise RuntimeError('Saved motion check refusal')
