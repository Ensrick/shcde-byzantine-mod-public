"""Complete guarded cycle from three equipped downstroke landmarks.

Actual quarter-frame complete-pose checks precede every key. No game export.
"""
from pathlib import Path
setup=Path(__file__).with_name('shoulder_girdle.py')
exec(compile(setup.read_text().split('\nrecords=[];seed=')[0],str(setup),'exec'))
coarsePath=Path('D:/CodexArtBackups/lord-attack-r18/girdle_repair/probe.json')
coarse=json.loads(coarsePath.read_text());assert [r['phase'] for r in coarse]==[0,50,100];assert all(r['status']=='PASS' for r in coarse)
method=Path(__file__).with_name('author.py').read_text().split('def solve18(')[1].split('\nentry=')[0];method='def solve18('+method
method=method.replace('15000*max(0,abs(roll)','120000*max(0,abs(roll)').replace('3500*s5((PHASE-.25)/.75)','800*s5((PHASE-.25)/.75)')
exec(compile(method,str(Path(__file__)),'exec'));armSolve=solve18
CADENCE=None;MAX_NFEV=6

def bounded_fit(fun,seed,low,high,iterations=140):
 if CADENCE is not None:
  low=np.maximum(low,CADENCE-math.radians(1.6));high=np.minimum(high,CADENCE+math.radians(1.6))
 def jac(x):return np.column_stack([(fun(x+np.eye(len(x))[i]*.0002)-fun(x-np.eye(len(x))[i]*.0002))/.0004 for i in range(len(x))])
 r=least_squares(fun,np.clip(seed,low+1e-8,high-1e-8),bounds=(low,high),jac=jac,method='trf',x_scale='jac',max_nfev=MAX_NFEV,ftol=1e-7,xtol=1e-8,gtol=1e-7)
 return r.x,float(r.fun@r.fun)

def phase_at(f):
 f/=1.5
 if f<=24:return .5*s5(f/24)
 if f<=44:return .5+.5*s5((f-24)/20)
 if f<=52:return 1.
 return 1-s5((f-52)/56)

def target_at(u):
 a,b=coarse[:2] if u<=.5 else coarse[1:];t=(u-a['phase']/100)/.5
 A=Matrix(a['weapon_world']);B=Matrix(b['weapon_world']);W=Matrix.LocRotScale(A.translation.lerp(B.translation,t),A.to_quaternion().slerp(B.to_quaternion(),t),Vector((1,1,1)))
 values=np.array(a['values'])*(1-t)+np.array(b['values'])*t
 return W,values

keys={};weaponKeys={};capeKeys={};samples=[];previous=None;lastValues=None
local=np.array([v.co[:] for v in weapon.data.vertices]);headLocal=Vector(local[local[:,2]>np.quantile(local[:,2],.9)].mean(axis=0))

def store(table,path,values,f):
 for i,value in enumerate(values):table.setdefault((path,i),[]).extend((float(f),float(value)))

# Fast contact projection first; expensive geometry-aware fit only if the
# actual complete-pose guard rejects it. Acceptance checks are unchanged.
fullArmSolve=armSolve

def fastArmSolve(goal,axis,previous):
 for m in models.values():m.refresh()
 for n in skinFields:staticSkin[n]=np.array(rig.pose.bones[n].matrix)
 def residual(v):
  hands,Q,pos=current(v);targetLeft=Q@sourceR.T@sourceHands['l'][1]
  relative=Matrix((targetLeft.T@hands['l'][1]).tolist()).to_quaternion();component=float(np.array(relative)[1:]@(targetLeft.T@Q[:,2]));roll=2*math.atan2(component,relative.w);roll=(roll+math.pi)%(2*math.pi)-math.pi
  channels=[]
  for s in 'lr':
   H=hands[s][2];p=np.array(cal[s]['palm_hand_local_m']);a=np.array(cal[s]['palm_axes']['width_hand_local']);point=H[:3,:3]@p+H[:3,3]
   width=mapped(point+H[:3,:3]@a*.005)-mapped(point-H[:3,:3]@a*.005);width/=np.linalg.norm(width)
   angle=math.acos(np.clip(abs(float(width@Q[:,2])),-1,1));channels.append(80000*max(0,angle-math.radians(channelLimits[s]-1)))
  return np.r_[640000*(hands['l'][0]-(pos+Q@sockets['l'])),8000*(hands['r'][0]-goal),8000*(Q[:,2]-axis),120000*max(0,abs(roll)-math.radians(25)),channels,8*(v-previous)]
 x,c=bounded_fit(residual,previous,lo.copy(),hi.copy())
 for i,s in enumerate('lr'):models[s].apply(x[i*7:i*7+7])
 bpy.context.view_layer.update();_,Q,pos=current(x);W=Matrix(Q.tolist()).to_4x4();W.translation=Vector(pos);return x,W,c

# Private checked-data checkpoints let a bounded headless worker resume without
# publishing a partial animation. JSON contains only our own measured data.
checkpoint=OUT/'checked_checkpoint.json';startSample=0
scriptSha=sha(Path(__file__))
if checkpoint.exists():
 saved=json.loads(checkpoint.read_text());assert saved['source_sha256']==SOURCE and saved['script_sha256']==scriptSha and saved['coarse_sha256']==sha(coarsePath)
 startSample=saved['next_sample'];samples=saved['samples'];lastValues=np.array(saved['last_values']);previous={n:Quaternion(q) for n,q in saved['native_previous'].items()}
 def table(name):return {(path,index):co for path,index,co in saved[name]}
 keys=table('keys');weaponKeys=table('weapon_keys');capeKeys=table('cape_keys')
 print('## resume checked data',startSample,'quarter-frame samples',flush=True)
def checkpoint_write(nextSample):
 saved=dict(source_sha256=SOURCE,script_sha256=scriptSha,coarse_sha256=sha(coarsePath),next_sample=nextSample,samples=samples,last_values=lastValues.tolist(),native_previous={n:list(q) for n,q in previous.items()},keys=[[p,i,co] for (p,i),co in keys.items()],weapon_keys=[[p,i,co] for (p,i),co in weaponKeys.items()],cape_keys=[[p,i,co] for (p,i),co in capeKeys.items()],scope='Checked private data; no completed action or approval until entire cycle is assembled and independently reopened')
 temporary=OUT/'checked_checkpoint.tmp.json';temporary.write_text(json.dumps(saved));temporary.replace(checkpoint)

for k in range(startSample,649):
 f=k/4;u=phase_at(f);PHASE=u;result={}
 body_at(s5((u-.15)/.85));sockets['r'][2]=originalSockets['r'][2]-.04*s5(u/.4)
 desired,anchor=target_at(u);CADENCE=lastValues
 seed=anchor if lastValues is None else lastValues*.7+anchor*.3
 def apply():
  x,W,c=solve_girdle(np.array(desired@Vector(sockets['r'])),np.array(desired.col[2].to_3d()),seed)
  weapon.matrix_world=W
  chest=rig.pose.bones['spine_03'].matrix;delta=chest.to_quaternion()@sourceChest.to_quaternion().inverted();center=bindings.forward_height(rig.matrix_world@chest.translation)
  sourceCape.matrix_world=Matrix.Translation(center)@delta.to_matrix().to_4x4()@Matrix.Translation(-anchor0)@capeW
  bpy.context.view_layer.update();result.update(x=x,W=W,cost=c)
 def actual():
  result['observation']=observe(weapon.matrix_world.copy());return result['observation']
 try:
  armSolve=fastArmSolve;MAX_NFEV=6
  try:accepted=guard.attempt_pose(apply,actual,previous,.25 if previous is not None else None)
  except MotionRejected as first:
   print('## geometry correction',f,str(first),flush=True)
   armSolve=fullArmSolve;MAX_NFEV=12;seed=result['x'].copy()
   try:accepted=guard.attempt_pose(apply,actual,previous,.25 if previous is not None else None)
   except MotionRejected:
    MAX_NFEV=25;seed=result['x'].copy()
    accepted=guard.attempt_pose(apply,actual,previous,.25 if previous is not None else None)
  previous=accepted
 except Exception as e:
  (OUT/'rejected_bake.json').write_text(json.dumps(dict(frame=f,phase=u,checked=len(samples),failure=str(e),source_sha256=SOURCE),indent=2));raise
 x=result['x'];W=result['W'];lastValues=x.copy();obs=result['observation']
 boots={s:float(gk.world_mesh(bpy.data.objects['Lord_Varangian_BootGreave_'+s.upper()])[0][:,2].min()) for s in 'lr'}
 assert min(boots.values())>=-.006,('Boot ground penetration',f,boots)
 samples.append(dict(frame=f,phase=u,values=x.tolist(),weapon_world=[list(r) for r in W],head_world=list(W@headLocal),right_socket=sockets['r'].tolist(),arms=obs,boots_min_z=boots,girdle_matrices={s:C.tolist() for s,C in girdleMatrices.items()}))
 for pb in rig.pose.bones:
  root=f'pose.bones["{pb.name}"]';store(keys,root+'.location',pb.location,f);store(keys,root+'.scale',pb.scale,f)
  prop='rotation_quaternion' if pb.rotation_mode=='QUATERNION' else 'rotation_euler';store(keys,root+'.'+prop,getattr(pb,prop),f)
 for o,table in [(weapon,weaponKeys),(sourceCape,capeKeys)]:
  M=o.matrix_world;assert o.parent is None;store(table,'location',M.translation,f);store(table,'rotation_quaternion',M.to_quaternion(),f);store(table,'scale',M.to_scale(),f)
 if k%16==0:print('## complete cycle checked',f,'phase',round(u,3),'head z',round(samples[-1]['head_world'][2],3),flush=True)
 if k%32==31 or k==648:checkpoint_write(k+1)
head=[r['head_world'][2] for r in samples if r['frame']<=66];assert max(head)-head[-1]>.55,'No actual head downstroke'
for a in bpy.data.actions:a.use_fake_user=True
name='Lord_R18_Complete_Overhead_Mace_Attack_and_Recovery'
action=ac.write_keys(name,rig,keys);weapon.rotation_mode='QUATERNION';ac.write_keys('Lord_R18_Complete_Mace',weapon,weaponKeys);sourceCape.rotation_mode='QUATERNION';ac.write_keys('Lord_R18_Rigid_Cape_Transport_NOT_Cloth_Sim',sourceCape,capeKeys)
for n,visibility in sourceObjects.items():bpy.data.objects[n].hide_viewport=visibility
scene.frame_start=0;scene.frame_end=162;scene.render.fps=30;scene.frame_set(0);bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0;out=OUT/'Lord_R18_Complete_Attack_REVIEW.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
(OUT/'authoring_report.json').write_text(json.dumps(dict(source_sha256=SOURCE,coarse_path_sha256=sha(coarsePath),candidate_sha256=sha(out),candidate=str(out),saved_action=action.name,complete_authored_cycle=True,sample_count=len(samples),samples=samples,author_approval=False,scope='Original R13 grasp/native seal/fists/rest protected; bounded clavicle pose additions; quarter-frame pre-key equipment and ground checks; complete drive/backstep and recovery. Cape rigid transport, not new cloth simulation. Reopened checks and full visual review pending.'),indent=2))
assert sha(sourcePath)==SOURCE;print('## complete candidate saved',out,flush=True)



