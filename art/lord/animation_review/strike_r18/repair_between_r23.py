"""R23 copy (lord-attack-r23) of the R22 script; R22 header follows.
R22 copy of repair_between_r21.py (Claude 2026-10-05): refit the audited between-frame grip
failures of the R22 strike with the author-approved wrists; right socket from R22 samples."""
from pathlib import Path
P=Path(__file__).parent
exec(compile((P/'author.py').read_text().split('rows=[]\nfor phase')[0],str(P/'author.py'),'exec'))
sys.path.insert(0,'D:/CodexArtDeps/scipy-1.15.3')
from scipy.optimize import least_squares
from approved_r22 import adopt_widened_wrists,equipped_observation_r22
OUT=Path('D:/CodexArtBackups/lord-attack-r23');meta=json.loads((OUT/'authoring_report.json').read_text());checks=json.loads((OUT/'verification_motion.json').read_text());assert checks['candidate_sha256']==meta['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=meta['candidate']);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];guard.rig=rig;adopt_widened_wrists(guard,rig);scene=bpy.context.scene;weapon=bpy.data.objects['Lord_Drawn_Spathion'];skin=bpy.data.objects['Male_Peasant_Arms'];torso=bpy.data.objects['Lord_R14_Lamellar_Torso']
gripShift=originalSockets['l'][2]-(weaponLocal[:,2].min()+.045);originalSockets['l'][2]-=gripShift;originalSockets['r'][2]-=gripShift;sockets['l']=originalSockets['l'].copy()
ss=json.loads(Path('D:/CodexArtBackups/lord-attack-r20/authoring_report.json').read_text())['samples'];rows=[]
for row in checks['failures']:
 f=row['frame'];i=int(f);a=f-i;scene.frame_set(i,subframe=a);bpy.context.view_layer.update();models={s:coupled.Arm(rig,cal[s]['setup']) for s in 'lr'}
 guide=np.r_[models['l'].base,models['r'].base,np.array(meta['samples'][i]['values'][14:])*(1-a)+np.array(meta['samples'][i+1]['values'][14:])*a]
 sockets['r']=np.array(meta['samples'][i]['right_socket'])*(1-a)+np.array(meta['samples'][i+1]['right_socket'])*a
 def fun(v):
  hands,Q,pos=current(v);r=[*(640000*(hands['l'][0]-(pos+Q@sockets['l']))),*(400*(v-guide))]
  for s in 'lr':
   H=hands[s][2];p=np.array(cal[s]['palm_hand_local_m']);d=H[:3,:3]@np.array(cal[s]['palm_axes']['width_hand_local'])*.005;p=H[:3,:3]@p+H[:3,3];width=mapped(p+d)-mapped(p-d);width/=np.linalg.norm(width);angle=math.acos(np.clip(abs(float(width@Q[:,2])),-1,1));r.append(160000*max(0,angle-math.radians(channelLimits[s]-1.2)))
  return np.array(r)
 def jac(v):return np.column_stack([(fun(v+np.eye(17)[j]*.0002)-fun(v-np.eye(17)[j]*.0002))/.0004 for j in range(17)])
 lo22=np.r_[models['l'].lo,models['r'].lo,np.radians([-25,-8,-8])];hi22=np.r_[models['l'].hi,models['r'].hi,np.radians([25,8,8])]  # approved wrists
 x=least_squares(fun,np.clip(guide,lo22+1e-7,hi22-1e-7),bounds=(lo22,hi22),jac=jac,max_nfev=80).x
 for j,s in enumerate('lr'):models[s].apply(x[j*7:j*7+7])
 bpy.context.view_layer.update();_,Q,pos=current(x);W=Matrix(Q.tolist()).to_4x4();W.translation=Vector(pos);weapon.matrix_world=W;bpy.context.view_layer.update();guard.structural();obs=observe(W);equipped_observation_r22(obs)
 for s in 'lr':
  for key,axis in models[s].params:pb=rig.pose.bones[models[s].names[key]];pb.keyframe_insert('rotation_euler',index=axis,frame=f)
 weapon.rotation_mode='QUATERNION';weapon.keyframe_insert('location',frame=f);weapon.keyframe_insert('rotation_quaternion',frame=f);weapon.keyframe_insert('scale',frame=f)
 for ob in [rig,weapon]:
  for fc in ac.channelbag(ob.animation_data.action).fcurves:
   for k in fc.keyframe_points:k.interpolation='LINEAR'
 rows.append(dict(frame=f,max_correction_deg=float(np.degrees(np.abs(x-guide)).max()),arms=obs));print('## R23 between-frame grip repaired',f,flush=True)
scene.frame_set(0);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=meta['candidate'],compress=True);meta['candidate_sha256']=sha(meta['candidate']);meta['between_frame_corrections']=rows;(OUT/'authoring_report.json').write_text(json.dumps(meta,indent=2))
