"""Complete checked diagonal overhead action, planted feet and backward step."""
from pathlib import Path
p=Path(__file__).with_name('fixed_girdle.py');exec(compile(p.read_text(),str(p),'exec'))
OUT=Path('D:/CodexArtBackups/lord-attack-r18/complete_diagonal');OUT.mkdir(exist_ok=True)
baseBody=body_at;rootSource=sourceBasis['root'].copy();baseBody(0.);rootPoseSource=rig.pose.bones['root'].matrix.copy()
feet={s:rig.pose.bones['foot_'+s].matrix.copy() for s in 'lr'};legs={}
for s in 'lr':
 U,E,W=[rig.data.bones[n+'_'+s].head_local for n in ['thigh','calf','foot']];a=(E-U).normalized();b=(W-E).normalized();H=a.cross(b).normalized()
 legs[s]=dict(upper_rest=rig.data.bones['thigh_'+s].matrix_local.to_quaternion(),lower_rest=rig.data.bones['calf_'+s].matrix_local.to_quaternion(),upper_direction=a,hinge=H,rest_flex=a.angle(b),upper_length=(E-U).length,lower_length=(W-E).length)
def axes(primary,lateral):
 d=Vector(primary).normalized();w=Vector(lateral)-d*Vector(lateral).dot(d);w.normalize();return Matrix((w,d.cross(w),d)).transposed()
def knee_point(S,W,c):
 d=W-S;D=d.length;a=c['upper_length'];b=c['lower_length'];assert abs(a-b)+.003<D<a+b-.003,('Unreachable foot',D,a,b)
 u=d.normalized();x=(a*a-b*b+D*D)/(2*D);v=Vector((0,-1,0))-u*Vector((0,-1,0)).dot(u);v.normalize();return S+u*x+v*math.sqrt(max(0,a*a-x*x))
def whole_body(u):
 rig.pose.bones['root'].matrix_basis=rootSource;baseBody(.35*s5(u/.5))
 step=s5((u-.5)/.5);turn=math.radians(10)*step;R=Quaternion(Vector((0,0,1)),turn).to_matrix().to_4x4()
 # Pose matrices are rig-space; matrix_basis uses the bone's rest axes.
 # Rotate about actual rig up, and lower hips slightly for the planted backstep.
 rig.pose.bones['root'].matrix=Matrix.Translation(Vector((0,0,-.04*step)))@R@rootPoseSource;bpy.context.view_layer.update()
 lift=.045*math.sin(math.pi*step);angles={}
 for s in 'lr':
  c=legs[s];up=rig.pose.bones['thigh_'+s];lower=rig.pose.bones['calf_'+s];foot=rig.pose.bones['foot_'+s];S=up.head.copy();W=feet[s].translation.copy()
  if s=='r':W+=Vector((0,.12*step,lift/bindings.FACTOR))
  E=knee_point(S,W,c);U=(E-S).normalized();L=(W-E).normalized();H=U.cross(L).normalized();flex=U.angle(L);assert 0<math.degrees(flex)<100
  q=(axes(U,H)@axes(c['upper_direction'],c['hinge']).inverted()).to_quaternion()@c['upper_rest'];up.matrix=Matrix.LocRotScale(S,q,up.matrix.to_scale());bpy.context.view_layer.update()
  lq=Quaternion(H,flex-c['rest_flex'])@q@c['upper_rest'].inverted()@c['lower_rest'];lower.matrix=Matrix.LocRotScale(lower.head,lq,lower.matrix.to_scale());bpy.context.view_layer.update();foot.matrix=Matrix.LocRotScale(foot.head,feet[s].to_quaternion(),foot.matrix.to_scale());bpy.context.view_layer.update();angles[s]=math.degrees(flex)
 shoulder_pose(u);return angles
def phase_at(f):
 if f<=24:return .5*s5(f/24)
 if f<=44:return .5+.5*s5((f-24)/20)
 if f<=52:return 1.
 return 1-s5((f-52)/56)
def target_at(u):
 a,b=landmarks[:2] if u<=.5 else landmarks[1:];t=(u-a['phase']/100)/.5;A=target_for_landmark(a);B=target_for_landmark(b)
 return Matrix.LocRotScale(A.translation.lerp(B.translation,t),A.to_quaternion().slerp(B.to_quaternion(),t),Vector((1,1,1))),np.array(a['values'][:17])*(1-t)+np.array(b['values'][:17])*t
CADENCE=None;MAX_NFEV=8;fullSolve=armSolve
def bounded_fit(fun,seed,low,high,iterations=140):
 if CADENCE is not None:low=np.maximum(low,CADENCE-math.radians(5));high=np.minimum(high,CADENCE+math.radians(5))
 def jac(x):return np.column_stack([(fun(x+np.eye(len(x))[i]*.0002)-fun(x-np.eye(len(x))[i]*.0002))/.0004 for i in range(len(x))])
 r=least_squares(fun,np.clip(seed,low+1e-8,high-1e-8),bounds=(low,high),jac=jac,method='trf',x_scale='jac',max_nfev=MAX_NFEV,ftol=1e-7,xtol=1e-8,gtol=1e-7);return r.x,float(r.fun@r.fun)
# Reuse the measured contact projection, with the fixed absolute shoulder poses.
fast=Path(__file__).with_name('build_steady.py').read_text().split('def fastArmSolve(')[1].split('\n# Private checked-data')[0]
exec(compile('def fastArmSolve('+fast,str(Path(__file__)),'exec'))
keys={};weaponKeys={};capeKeys={};samples=[];previous=None;last=None;start=0
def store(table,path,values,f):
 for i,value in enumerate(values):table.setdefault((path,i),[]).extend((float(f),float(value)))
checkpoint=OUT/'checked_checkpoint.json';scriptSha=sha(Path(__file__));inputSha=sha(endPath)
if checkpoint.exists():
 saved=json.loads(checkpoint.read_text());assert saved['source_sha256']==SOURCE and saved['script_sha256']==scriptSha and saved['endpoint_sha256']==inputSha
 start=saved['next_frame'];samples=saved['samples'];last=np.array(saved['last_values']);previous={n:Quaternion(q) for n,q in saved['native_previous'].items()}
 for name,table in [('keys',keys),('weapon_keys',weaponKeys),('cape_keys',capeKeys)]:table.update({(p,i):co for p,i,co in saved[name]})
 print('## resume diagonal checked keys',start,flush=True)
def checkpoint_write(nextFrame):
 saved=dict(source_sha256=SOURCE,script_sha256=scriptSha,endpoint_sha256=inputSha,next_frame=nextFrame,samples=samples,last_values=last.tolist(),native_previous={n:list(q) for n,q in previous.items()},keys=[[p,i,co] for (p,i),co in keys.items()],weapon_keys=[[p,i,co] for (p,i),co in weaponKeys.items()],cape_keys=[[p,i,co] for (p,i),co in capeKeys.items()]);temp=OUT/'checkpoint.tmp.json';temp.write_text(json.dumps(saved));temp.replace(checkpoint)
for f in range(start,109):
 u=phase_at(f);PHASE=u;knees=whole_body(u);desired,anchor=target_at(u);sockets['r'][2]=originalSockets['r'][2]-.04*s5(u/.4);CADENCE=last;seed=anchor if last is None else .65*last+.35*anchor;result={}
 def apply():
  x,W,c=armSolve(np.array(desired@Vector(sockets['r'])),np.array(desired.col[2].to_3d()),seed);weapon.matrix_world=W
  chest=rig.pose.bones['spine_03'].matrix;delta=chest.to_quaternion()@sourceChest.to_quaternion().inverted();center=bindings.forward_height(rig.matrix_world@chest.translation);sourceCape.matrix_world=Matrix.Translation(center)@delta.to_matrix().to_4x4()@Matrix.Translation(-anchor0)@capeW;bpy.context.view_layer.update();result.update(x=x,W=W,cost=c)
 def actual():result['observation']=observe(weapon.matrix_world.copy());return result['observation']
 try:
  armSolve=fastArmSolve;MAX_NFEV=10
  try:accepted=guard.attempt_pose(apply,actual,previous,1. if previous is not None else None)
  except MotionRejected as first:
   print('## diagonal surface correction',f,str(first),flush=True);armSolve=fullSolve;MAX_NFEV=25;seed=result['x'].copy()
   try:accepted=guard.attempt_pose(apply,actual,previous,1. if previous is not None else None)
   except MotionRejected:MAX_NFEV=70;seed=result['x'].copy();accepted=guard.attempt_pose(apply,actual,previous,1. if previous is not None else None)
  previous=accepted
 except Exception as e:(OUT/'rejected_bake.json').write_text(json.dumps(dict(frame=f,phase=u,checked=len(samples),failure=str(e)),indent=2));raise
 last=result['x'].copy();boots={s:float(gk.world_mesh(bpy.data.objects['Lord_Varangian_BootGreave_'+s.upper()])[0][:,2].min()) for s in 'lr'};assert min(boots.values())>=-.006,('Ground penetration',f,boots)
 samples.append(dict(frame=f,phase=u,values=last.tolist(),weapon_world=[list(r) for r in result['W']],arms=result['observation'],knees_deg=knees,boots_min_z=boots,clavicle_basis={s:[list(r) for r in rig.pose.bones['clavicle_'+s].matrix_basis] for s in 'lr'}))
 for pb in rig.pose.bones:
  root=f'pose.bones["{pb.name}"]';store(keys,root+'.location',pb.location,f);store(keys,root+'.scale',pb.scale,f);prop='rotation_quaternion' if pb.rotation_mode=='QUATERNION' else 'rotation_euler';store(keys,root+'.'+prop,getattr(pb,prop),f)
 for o,table in [(weapon,weaponKeys),(sourceCape,capeKeys)]:M=o.matrix_world;store(table,'location',M.translation,f);store(table,'rotation_quaternion',M.to_quaternion(),f);store(table,'scale',M.to_scale(),f)
 if f%4==0:print('## diagonal cycle checked',f,'phase',round(u,3),flush=True)
 if f%8==7 or f==108:checkpoint_write(f+1)
for a in bpy.data.actions:a.use_fake_user=True
action=ac.write_keys('Lord_R18_Complete_Overhead_Mace_Attack_and_Recovery',rig,keys);weapon.rotation_mode='QUATERNION';ac.write_keys('Lord_R18_Complete_Mace',weapon,weaponKeys);sourceCape.rotation_mode='QUATERNION';ac.write_keys('Lord_R18_Rigid_Cape_Transport_NOT_Cloth_Sim',sourceCape,capeKeys)
for n,visibility in sourceObjects.items():bpy.data.objects[n].hide_viewport=visibility
scene.frame_start=0;scene.frame_end=108;scene.render.fps=30;scene.frame_set(0);bpy.context.preferences.filepaths.save_version=0;out=OUT/'Lord_R18_Complete_Attack_REVIEW.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
(OUT/'authoring_report.json').write_text(json.dumps(dict(source_sha256=SOURCE,candidate_sha256=sha(out),candidate=str(out),saved_action=action.name,complete_authored_cycle=True,sample_count=len(samples),samples=samples,duration_frames=108,fps=30,author_approval=False,scope='Absolute recorded clavicle poses, fixed original R13 grasp/native limits/fists, integer pre-key actual equipped checks; 12 cm right-foot backward step and 10 degree full-body yaw, complete drive and recovery. Reopened checks/visual review pending. Cape rigid transport, not cloth simulation.'),indent=2));assert sha(sourcePath)==SOURCE;print('## complete diagonal saved',out,flush=True)
