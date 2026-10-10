"""Preserve accepted R46 path, smooth native arms, faster complete loaded motion."""
import sys,json,math
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
from body import Body
from motion_path import DURATION,source_time,params_at_source,cubic
FPS=120;N=round(DURATION*FPS)+1;S=H.parent/'dig_body_stroke_r46'
solver,rig,fingers=init(dt=1/FPS)
bpy.ops.wm.open_mainfile(filepath=str(S/'out/hoplite_tgrip_motion.blend'));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];solver.bind(rig)
scene=bpy.context.scene;pb=rig.pose.bones;W=rig.matrix_world.copy();tool=bpy.data.objects['B3_Shovel'];shield=bpy.data.objects['Byzantine_Left_Forearm_Shield'];soil=bpy.data.objects['B3_Soil_Lump']
level=json.loads((H/'out/level_start.json').read_bytes());base={n:Matrix(M) for n,M in level['basis'].items()};T0=Matrix(level['tool']);G={s:Matrix(level['G'][s]) for s in 'lr'}
source=[]
for f in range(1,290):
 scene.frame_set(f);T=tool.matrix_world.copy();source.append({s:{'q':(T.to_3x3().inverted()@(W@pb['hand_'+s].matrix).to_3x3()).to_quaternion(),'E':(W@pb['lowerarm_'+s].matrix).translation.copy()} for s in 'lr'})
for n,M in base.items():pb[n].matrix_basis=M
bpy.context.view_layer.update();body=Body(rig);mount=(W@pb['spine_02'].matrix).inverted()@shield.matrix_world;cross=T0.to_3x3().col[0].normalized();pivot=(T0@G['l']).translation
obs=json.loads((H.parent/'dig_dgrip_reset_r43/closed_hand_observations.json').read_bytes());cavity={s:Vector([sum(obs[s]['finger_joints'][f+'_0'+str(j)+'_'+s][p][i] for f in ('index','middle','ring','pinky') for j,p in ((1,'head'),(2,'head'),(3,'head'),(3,'tail')))/16 for i in range(3)]) for s in 'lr'}
for o in (rig,tool,soil,shield):o.animation_data_clear()
for b in pb:b.rotation_mode='QUATERNION'
for o in (tool,shield):o.rotation_mode='QUATERNION';o.parent=None
def source_arm(u,s):
 x=max(0,min(288,u*60));i=min(287,int(x));v=x-i;a,b=source[i][s],source[i+1][s]
 return a['q'].slerp(b['q'],v),a['E'].lerp(b['E'],v)
def smooth_arm(u,s):
 q,E=source_arm(u,s);summed=Vector((0,0,0,0));Es=Vector((0,0,0));total=0
 for k in range(-4,5):
  weight=math.exp(-.5*(k/2)**2);r,e=source_arm(max(0,min(4.8,u+k/60)),s)
  if q.dot(r)<0:r.negate()
  summed+=Vector(tuple(r))*weight;Es+=e*weight;total+=weight
 qs=Quaternion(summed/total).normalized();Es/=total
 fade=cubic(max(0,min(1,u/.12)))*cubic(max(0,min(1,(4.8-u)/.12)))
 return q,E,q.slerp(qs,fade),E.lerp(Es,fade)
def tool_pose(t):
 p=params_at_source(source_time(t));slide,lever,lean,shift,forward,lr,lt,rr,rt,dx,drop,pitch,dz=p
 R=Matrix.Rotation(math.radians(lever),4,cross);R.translation=pivot-R.to_3x3()@pivot;T=R@T0;T.translation+=T0.to_3x3().col[2]*slide+Vector((dx,forward,dz));return T,p
scene.frame_start=1;scene.frame_end=N;scene.render.fps=FPS;scene.render.fps_base=1;previous={};prior_q={};rows=[];refusals=[];fall_back=[]
for i in range(N):
 t=i/FPS;u=source_time(t);frame=i+1;T,p=tool_pose(t);slide,lever,lean,shift,forward,lr,lt,rr,rt,dx,drop,pitch,dz=p
 for n,M in base.items():pb[n].matrix_basis=M
 bpy.context.view_layer.update();body.apply(drop,pitch,lean);armrows={}
 try:
  for s in 'lr':
   q0,E0,qs,Es=smooth_arm(u,s);Gs=G[s].copy()
   if s=='l':Gs.translation.z+=shift
   center=T@(Gs@cavity[s]);chosen=None;errors=[]
   for gain in (1,.75,.5,.25,0):
    Rh=T.to_3x3()@q0.slerp(qs,gain).to_matrix();M=Rh.to_4x4();M.translation=center-Rh@cavity[s];guide=E0.lerp(Es,gain);shoulder=solver._shoulder(s)
    try:
     O,radius,axis=solver._circle(s,shoulder,M.translation);direction=guide-O;direction=(direction-axis*direction.dot(axis)).normalized();E=O+radius*direction
     pred=solver._predict(s,shoulder,E,M);why,metrics=solver._physical(s,shoulder,E,M,pred)
     temporal,_,_=solver._motion(s,shoulder,E,M,pred,metrics,previous.get(s))
     if why or temporal:E,row=solver.solve(s,M,guide,previous.get(s))
     else:row=solver._record(s,M,E,previous.get(s));row['elbow_guide']=list(guide)
     solver.apply(s,M,E);chosen=(M,E,row,gain);break
    except ArmFitError as e:errors.append(str(e)[:260])
   if chosen is None:raise ArmFitError(s+str(errors))
   M,E,row,gain=chosen;previous[s]=row;S0=solver._shoulder(s);arms_metrics=solver._physical(s,S0,E,M,solver._predict(s,S0,E,M))[1]
   armrows[s]={'S':list(S0),'E':list(E),'W':list(M.translation),'flex':math.degrees((E-S0).angle(M.translation-E)),'smoothing_gain':gain,'metrics':arms_metrics}
   if gain<1:fall_back.append({'frame':frame,'side':s,'gain':gain})
  tool.matrix_world=T;shield.matrix_world=W@pb['spine_02'].matrix@mount;bpy.context.view_layer.update();audit=solver.guard.audit(rig)
  if not audit['passed']:raise ArmFitError(str(audit['failures']))
  for b in pb:
   q=b.rotation_quaternion.copy()
   if b.name in prior_q and q.dot(prior_q[b.name])<0:q.negate();b.rotation_quaternion=q
   prior_q[b.name]=q;b.keyframe_insert('location',frame=frame);b.keyframe_insert('rotation_quaternion',frame=frame);b.keyframe_insert('scale',frame=frame)
  for o in (tool,shield):
   q=o.rotation_quaternion.copy()
   if o.name in prior_q and q.dot(prior_q[o.name])<0:q.negate();o.rotation_quaternion=q
   prior_q[o.name]=q;o.keyframe_insert('location',frame=frame);o.keyframe_insert('rotation_quaternion',frame=frame);o.keyframe_insert('scale',frame=frame)
  rows.append({'frame':frame,'t':t,'source_time':u,'arms':armrows,'legs':body.metrics(),'parameters':p,'cup_up_dot':T.to_3x3().col[1].z,'crossbar_tilt_deg':math.degrees(math.asin(abs(T.to_3x3().col[0].z))),'blade_bottom':min((T@v.co).z for v in tool.data.vertices)})
 except Exception as e:refusals.append({'frame':frame,'t':t,'source_time':u,'error':str(e)});break
if refusals:
 (H/'out/refusal_a.json').write_text(json.dumps({'frames_completed':len(rows),'refusals':refusals},indent=2)+'\n',encoding='utf-8');print('REFUSED',refusals,flush=True);raise RuntimeError('Native motion refused')
for o in (rig,tool,shield):
 for fc in o.animation_data.action.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
from dirt import add_dirt
dirt_report=add_dirt(scene,tool_pose,N,FPS)
rig.animation_data.action.name='Hoplite_R47_Smooth_Faster_Loaded_Dig_Dump_Recover'
scene['hoplite_motion_status']='PROPOSED_NATIVE_MOTION_AUTHOR_REVIEW_PENDING';scene['hoplite_motion_scope']='R47_APPROVED_R46_PATH_SMOOTH_FAST_DIRT_DUMP';scene.frame_set(1);dest=H/'out/hoplite_tgrip_motion.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest))
report={'schema':'hoplite_r47_complete_motion/1','scene':dest.relative_to(ROOT).as_posix(),'sha256':sha(dest),'passed':True,'rows':rows,'G':{s:mat(G[s]) for s in 'lr'},'shield_mount':mat(mount),'smoothing_fallbacks':fall_back,'dirt':dirt_report,'author_approved':False,'installed':False,'equipped_geometry_passed':False,'actual_grasp_surface_verified':False,'scope':'Approved R46 coupled path retained with faster cubic phase timing and smoothed native hand/elbow guides; original native caps before each key. Added carried/released dirt with native ballistic gravity.'}
(H/'out/motion_native.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');cycle={'fps':FPS,'duration':DURATION,'phase_times':{'ready':.8/1.5,'shove':1.6/1.5,'lever':2.4/1.5,'lift':1.9,'toss':2.35,'return':4/1.5,'reset':DURATION}}
(H/'cycle.json').write_text(json.dumps(cycle,indent=2)+'\n',encoding='utf-8');print('MOTION_SAVED',len(rows),'fallbacks',len(fall_back),flush=True)
