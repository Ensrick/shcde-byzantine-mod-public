"""Full native arm-led shovel stroke, original guard and fixed closed grips."""
import sys,json,math,os
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
from body import Body
from connected_contact import fit
FPS=60;DURATION=4.8;N=round(DURATION*FPS)+1
solver,rig,fingers=init();W=rig.matrix_world.copy();pb=rig.pose.bones
level=json.loads((H/'out/level_start.json').read_bytes());base={n:Matrix(M) for n,M in level['basis'].items()}
for n,M in base.items():pb[n].matrix_basis=M
bpy.context.view_layer.update();T0=Matrix(level['tool']);G={s:Matrix(level['G'][s]) for s in 'lr'};guides={s:Vector(level['elbows'][s]) for s in 'lr'};chest=W@pb['spine_01'].matrix
body=Body(rig)
shield=bpy.data.objects['Byzantine_Left_Forearm_Shield'];mount=(W@pb['spine_02'].matrix).inverted()@shield.matrix_world
tool=bpy.data.objects['B3_Shovel'];soil=bpy.data.objects['B3_Soil_Lump'];cross=T0.to_3x3().col[0].normalized();pivot=(T0@G['l']).translation
obs=json.loads((A/'dig_dgrip_reset_r43/closed_hand_observations.json').read_bytes())
cavity={s:Vector([sum(obs[s]['finger_joints'][f+'_0'+str(j)+'_'+s][p][i] for f in ('index','middle','ring','pinky') for j,p in ((1,'head'),(2,'head'),(3,'head'),(3,'tail')))/16 for i in range(3)]) for s in 'lr'}
tool.data.transform(Matrix.Rotation(math.pi,4,'Z'));tool.data.update()
scene=bpy.context.scene;scene.frame_start=1;scene.frame_end=N;scene.render.fps=FPS;scene.render.fps_base=1
for o in (rig,tool,soil,shield):o.animation_data_clear()
for b in pb:b.rotation_mode='QUATERNION'
for o in (tool,shield,soil):o.rotation_mode='QUATERNION';o.parent=None
# Each knot: t, shaft slide (positive into soil), lever around lower hand,
# chest accommodation, then hip drop/pitch and tool Z offset; planted feet.
KNOTS=json.loads((H/'knots.json').read_bytes())
def smooth(u):return u*u*u*(10+u*(-15+6*u))
def params(t):
 for a,b in zip(KNOTS,KNOTS[1:]):
  if t<=b[0]+1e-9:
   u=smooth(max(0,min(1,(t-a[0])/(b[0]-a[0]))));return [a[k]+(b[k]-a[k])*u for k in range(1,len(a))]
 return KNOTS[-1][1:]
rows=[];previous={};prior_quats={};refused=[];recovery_anchors={};recovery_angles={}
for i in range(N):
 t=i/FPS;frame=i+1;slide,lever,lean,shift,forward,lr,lt,rr,rt,dx,drop,pitch,dz=params(t)
 for n,M in base.items():pb[n].matrix_basis=M
 bpy.context.view_layer.update()
 body.apply(drop,pitch,lean)
 R=Matrix.Rotation(math.radians(lever),4,cross);R.translation=pivot-R.to_3x3()@pivot
 T=R@T0;T.translation+=T0.to_3x3().col[2]*slide+Vector((dx,forward,dz))
 armrows={}
 try:
  for s in 'lr':
   Gs=G[s].copy()
   if s=='l':Gs.translation.z+=shift
   nominal=T@Gs;center=nominal@cavity[s];axis=T.to_3x3().col[2 if s=='l' else 0];transverse=T.to_3x3().col[0 if s=='l' else 2]
   roll,tilt=(lr,lt) if s=='l' else (rr,rt)
   if t>4.0:
    alpha=1-smooth((t-4.0)/.8);roll,tilt=[v*alpha for v in recovery_angles[s]]
   Rh=Matrix.Rotation(math.radians(tilt),3,transverse)@Matrix.Rotation(math.radians(roll),3,axis)@nominal.to_3x3();M=Rh.to_4x4();M.translation=center-Rh@cavity[s]
   if i==0:
    E=guides[s];solver.apply(s,M,E);previous[s]=solver._committed_rows[s].copy();previous[s]['contact_roll_deg']=0
   else:
    if t>4.0:
     S=solver._shoulder(s);O,radius,ax=solver._circle(s,S,M.translation)
     v0=recovery_anchors[s]-O;v0=(v0-ax*v0.dot(ax)).normalized()
     v1=guides[s]-O;v1=(v1-ax*v1.dot(ax)).normalized()
     direction=v0.lerp(v1,smooth((t-4.0)/.8)).normalized();E=O+radius*direction
     pred=solver._predict(s,S,E,M);why,_=solver._physical(s,S,E,M,pred)
     temporal,_,_=solver._motion(s,S,E,M,pred,solver._physical(s,S,E,M,pred)[1],previous[s])
     if why or temporal:raise ArmFitError('Closed recovery refused '+str(why+temporal))
     row=solver._record(s,M,E,previous[s]);row['elbow_guide']=list(guides[s])
    else:
     M,E,row=fit(solver,s,T,Gs,cavity[s],guides[s],previous[s],preferred=(roll,tilt));roll=row['contact_roll_deg'];tilt=row['contact_tilt_deg']
    solver.apply(s,M,E);row['contact_roll_deg']=roll;row['contact_tilt_deg']=tilt;previous[s]=row
   if abs(t-4.0)<1e-8:recovery_anchors[s]=E.copy();recovery_angles[s]=(roll,tilt)
   S=solver._shoulder(s);p=solver._predict(s,S,E,M);reasons,metrics=solver._physical(s,S,E,M,p)
   if reasons:raise ArmFitError(str(reasons))
   armrows[s]={'S':list(S),'E':list(E),'W':list(M.translation),'flex':math.degrees((E-S).angle(M.translation-E)),'metrics':metrics,'contact_roll_deg':previous[s].get('contact_roll_deg',0)}
  tool.matrix_world=T;shield.matrix_world=W@pb['spine_02'].matrix@mount
  # Head accommodates shoulder movement naturally; actual blade gaze remains
  # visual review, no abrupt look-at constraint or deform-neck translation.
  bpy.context.view_layer.update();audit=solver.guard.audit(rig)
  if not audit['passed']:raise ArmFitError(str(audit['failures']))
  for b in pb:
   q=b.rotation_quaternion.copy()
   if b.name in prior_quats and q.dot(prior_quats[b.name])<0:q.negate();b.rotation_quaternion=q
   prior_quats[b.name]=q
   b.keyframe_insert('location',frame=frame);b.keyframe_insert('rotation_quaternion',frame=frame);b.keyframe_insert('scale',frame=frame)
  for o in (tool,shield):
   q=o.rotation_quaternion.copy()
   if o.name in prior_quats and q.dot(prior_quats[o.name])<0:q.negate();o.rotation_quaternion=q
   prior_quats[o.name]=q;o.keyframe_insert('location',frame=frame);o.keyframe_insert('rotation_quaternion',frame=frame);o.keyframe_insert('scale',frame=frame)
  rows.append({'frame':frame,'t':t,'slide':slide,'lever':lever,'lean':lean,'dx':dx,'shift':shift,'forward':forward,'arms':armrows,'hip_drop':drop,'hip_pitch':pitch,'legs':body.metrics(),'cup_up_dot':T.to_3x3().col[1].z,'crossbar_tilt_deg':math.degrees(math.asin(abs(T.to_3x3().col[0].z))),'blade_bottom':min((T@v.co).z for v in tool.data.vertices)})
 except Exception as e:
  refused.append({'frame':frame,'t':t,'params':params(t),'error':str(e)[:2500]});break
if refused:
 (H/'out/motion_refusal.json').write_text(json.dumps({'knots':KNOTS,'frames_completed':len(rows),'refused':refused},indent=2)+'\n',encoding='utf-8');print('MOTION_REFUSED',json.dumps(refused),flush=True);raise RuntimeError('Motion original guard refusal')
for o in (rig,tool,shield):
 for curve in o.animation_data.action.fcurves:
  for key in curve.keyframe_points:key.interpolation='LINEAR'
rig.animation_data.action.name='Hoplite_R46_Level_T_Knees_Hinge_Arm_Shove_Lever_Recover'
scene['hoplite_motion_status']='PROPOSED_NATIVE_MOTION_AUTHOR_REVIEW_PENDING';scene['hoplite_motion_scope']='R46_NATIVE_KNEES_BODY_ARMS_CORRECTED_CUP_EMPTY_STROKE'
scene.frame_set(1);dest=H/'out/hoplite_tgrip_motion.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest))
report={'schema':'hoplite_r46_complete_motion/1','scene':dest.relative_to(ROOT).as_posix(),'sha256':sha(dest),'passed':True,'rows':rows,'knots':KNOTS,'G':{s:mat(G[s]) for s in 'lr'},'shield_mount':mat(mount),'author_approved':False,'installed':False,'equipped_geometry_passed':False,'actual_grasp_surface_verified':False,'soil_load':'not yet authored','scope':'289 native exact original-cap joint fits, complete empty shovel shove/lever/lift/return. No contact-surface or equipped clearance certification.'}
(H/'out/motion_native.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
cycle={'fps':FPS,'duration':DURATION,'phase_times':{'ready':.8,'shove':1.6,'lever':2.4,'lift':3.2,'return':4.0,'reset':DURATION}}
(H/'cycle.json').write_text(json.dumps(cycle,indent=2)+'\n',encoding='utf-8');print('MOTION_SAVED',len(rows),min(r['blade_bottom'] for r in rows),flush=True)
