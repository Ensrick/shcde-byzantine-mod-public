"""Full R21 waist-led revision; soft paired grips and time-based recovery."""
from pathlib import Path
P=Path(__file__).parent
exec(compile((P/'author.py').read_text().split('rows=[]\nfor phase')[0],str(P/'author.py'),'exec'))
sys.path.insert(0,'D:/CodexArtDeps/scipy-1.15.3')
from scipy.optimize import least_squares
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import PchipInterpolator
OUT=Path('D:/CodexArtBackups/lord-attack-r21');OUT.mkdir(exist_ok=True)
SRC=Path('D:/CodexArtBackups/lord-attack-r20/Lord_R20_Soft_Crouched_Attack_REVIEW.blend')
bpy.ops.wm.open_mainfile(filepath=str(SRC));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];guard.rig=rig;scene=bpy.context.scene
weapon=bpy.data.objects['Lord_Drawn_Spathion'];skin=bpy.data.objects['Male_Peasant_Arms'];torso=bpy.data.objects['Lord_R14_Lamellar_Torso'];sourceCape=bpy.data.objects['Lord_R43_Settled_Cape']
records=[];nativeRows=[]
for f in range(56):
 scene.frame_set(f);bpy.context.view_layer.update();records.append({p.name:p.matrix_basis.copy() for p in rig.pose.bones});nativeRows.append({n:rig.pose.bones[n].rotation_euler.copy() for n in guard.names})
scene.frame_set(0);bpy.context.view_layer.update()
for o in [rig,weapon,sourceCape]:
 if o.animation_data and o.animation_data.action:o.animation_data.action.use_fake_user=True;o.animation_data.action=None
models={s:coupled.Arm(rig,cal[s]['setup']) for s in 'lr'}
sourceSamples=json.loads(Path('D:/CodexArtBackups/lord-attack-r20/authoring_report.json').read_text())['samples'][:56]
raw=np.array([r['values'] for r in sourceSamples]);sm=gaussian_filter1d(raw,1.5,axis=0,mode='nearest');sm[0]=raw[0];sm[-1]=raw[-1]
trajectory=PchipInterpolator(np.arange(56),sm)
gripShift=originalSockets['l'][2]-(weaponLocal[:,2].min()+.045);originalSockets['l'][2]-=gripShift;originalSockets['r'][2]-=gripShift;sockets['l']=originalSockets['l'].copy()
keys={};weaponKeys={};rows=[];prev=None;checked=[]
def store(table,path,values,f):
 for i,v in enumerate(values):table.setdefault((path,i),[]).extend((float(f),float(v)))
def body(t):
 i=min(int(t),54);a=t-i
 for n in records[0]:
  A=records[i][n];B=records[i+1][n];rig.pose.bones[n].matrix_basis=Matrix.LocRotScale(A.translation.lerp(B.translation,a),A.to_quaternion().slerp(B.to_quaternion(),a),A.to_scale().lerp(B.to_scale(),a))
 for n,(loc,scale) in guard.transforms.items():rig.pose.bones[n].location=loc;rig.pose.bones[n].scale=scale;rig.pose.bones[n].rotation_euler=tuple((1-a)*v+a*w for v,w in zip(nativeRows[i][n],nativeRows[i+1][n]))
 bpy.context.view_layer.update();drive=s5((t-25)/30)
 for n,d in [('spine_01',14),('spine_02',4)]:
  p=rig.pose.bones[n];M=p.matrix.copy();q=Quaternion(Vector((1,0,0)),math.radians(d)*drive);p.matrix=Matrix.LocRotScale(M.translation,q@M.to_quaternion(),M.to_scale());bpy.context.view_layer.update()
 return drive
def projection(t,guide,drive):
 for m in models.values():m.refresh()
 for n in skinFields:staticSkin[n]=np.array(rig.pose.bones[n].matrix)
 sockets['r'][2]=originalSockets['r'][2]-.04*s5(sourceSamples[min(55,round(t))]['phase']/.4)
 # Guide the elbow smoothly toward a soft 35 degree terminal bend. The guard's
 # native constraints stay unchanged; this is a preference, not a widened limit.
 guide=guide.copy()
 for i,s in [(3,'l'),(10,'r')]:guide[i]=(1-drive)*guide[i]+drive*math.radians(36-cal[s]['setup']['neutral_flex_deg'])
 h0,Q0,pos0=current(guide);_,normals,offsets=hull(gk.world_mesh(torso)[0])
 def fun(x):
  hands,Q,pos=current(x);r=[*(640000*(hands['l'][0]-(pos+Q@sockets['l']))),*(20*(x-guide)),*(1500*(hands['r'][0]-h0['r'][0])),*(1500*(Q[:,2]-Q0[:,2]))]
  expected=Q@sourceR.T@sourceHands['l'][1];q=Matrix(expected.T@hands['l'][1]).to_quaternion();roll=2*math.atan2(float(np.array(q)[1:]@(expected.T@Q[:,2])),q.w);roll=(roll+math.pi)%(2*math.pi)-math.pi;r.append(120000*max(0,abs(roll)-math.radians(26)))
  cloth=skin_guide(hands);dist=np.max(cloth@normals.T-offsets,axis=1);r.extend(300000*np.maximum(0,.015-dist))
  for j,s in enumerate('lr'):
   H=hands[s][2];p=np.array(cal[s]['palm_hand_local_m']);a=np.array(cal[s]['palm_axes']['width_hand_local']);point=H[:3,:3]@p+H[:3,3];d=H[:3,:3]@a*.005;width=mapped(point+d)-mapped(point-d);width/=np.linalg.norm(width);angle=math.acos(np.clip(abs(float(width@Q[:,2])),-1,1));r.append(160000*max(0,angle-math.radians(channelLimits[s]-.5)))
   r.append(5000*(x[j*7+3]-guide[j*7+3]))
  return np.array(r)
 def jac(x):return np.column_stack([(fun(x+np.eye(17)[i]*.0002)-fun(x-np.eye(17)[i]*.0002))/.0004 for i in range(17)])
 x=least_squares(fun,np.clip(guide,lo+1e-7,hi-1e-7),bounds=(lo,hi),jac=jac,max_nfev=100,ftol=1e-8,xtol=1e-9,gtol=1e-8).x
 for j,s in enumerate('lr'):models[s].apply(x[7*j:7*j+7])
 bpy.context.view_layer.update();_,Q,pos=current(x);W=Matrix(Q.tolist()).to_4x4();W.translation=Vector(pos);weapon.matrix_world=W;bpy.context.view_layer.update();return x,W
for f in range(161):
 # Entire recovery is a smooth function of elapsed time, with no inverse-phase
 # division at the held strike. Exact paired forward samples are cached below.
 forwardTime=55*s5(f/66) if f<=66 else 55
 if f>74:forwardTime=55*s5(1-s5((f-74)/86))
 t=forwardTime;drive=body(t)
 if f<=66:
  x,W=projection(t,trajectory(t),drive)
 else:
  timeForRecovery=66*(1-s5((f-74)/86)) if f>74 else 66
  # Time-indexed interpolation between checked forward native poses, not the
  # sharply decelerating phase labels used by rejected R20.
  i=min(int(timeForRecovery),65);a=timeForRecovery-i;x=np.array(checked[i]['x'])*(1-a)+np.array(checked[i+1]['x'])*a
  for j,s in enumerate('lr'):models[s].refresh();models[s].apply(x[7*j:7*j+7])
  sockets['r'][2]=originalSockets['r'][2]-.04*s5(sourceSamples[min(55,round(t))]['phase']/.4)
  bpy.context.view_layer.update();_,Q,pos=current(x);W=Matrix(Q.tolist()).to_4x4();W.translation=Vector(pos);weapon.matrix_world=W;bpy.context.view_layer.update()
 try:obs=observe(W);equipped_observation(obs);prev=guard.structural(prev,1 if prev else None)
 except Exception as e:(OUT/'motion_rejected.json').write_text(json.dumps(dict(frame=f,time=t,reason=str(e),arms=locals().get('obs'),samples=rows),indent=2));raise
 if f<=66:checked.append(dict(x=x.tolist()))
 rows.append(dict(frame=f,source_time=t,bend_extra_deg=18*drive,right_socket=sockets['r'].tolist(),values=x.tolist(),arms=obs))
 for pb in rig.pose.bones:
  root=f'pose.bones["{pb.name}"]';store(keys,root+'.location',pb.location,f);store(keys,root+'.scale',pb.scale,f);prop='rotation_quaternion' if pb.rotation_mode=='QUATERNION' else 'rotation_euler';store(keys,root+'.'+prop,getattr(pb,prop),f)
 store(weaponKeys,'location',W.translation,f);store(weaponKeys,'rotation_quaternion',W.to_quaternion(),f);store(weaponKeys,'scale',W.to_scale(),f)
 if f%8==0:print('## R21 waist cycle',f,round(t,2),flush=True)
action=ac.write_keys('Lord_R21_Waist_Led_Complete_Attack',rig,keys);weapon.rotation_mode='QUATERNION';ac.write_keys('Lord_R21_Coupled_Mace',weapon,weaponKeys)
sourceCape.hide_render=True;scene.frame_start=0;scene.frame_end=160;scene.render.fps=30;scene.frame_set(0);bpy.context.preferences.filepaths.save_version=0
candidate=OUT/'Lord_R21_Waist_Attack_PRE_CLOTH.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
(OUT/'authoring_report.json').write_text(json.dumps(dict(source=str(SRC),source_sha256=sha(SRC),candidate=str(candidate),candidate_sha256=sha(candidate),saved_action=action.name,samples=rows,status='Pre-cloth motion candidate; full reopened audit and visual review pending'),indent=2));print('## R21 waist action saved',flush=True)
