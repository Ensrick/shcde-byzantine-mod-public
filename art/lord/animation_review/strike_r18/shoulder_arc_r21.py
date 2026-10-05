"""Private R21 shoulder-arc feasibility check, sealed R13 control authority."""
from pathlib import Path
P=Path(__file__).parent
exec(compile((P/'author.py').read_text().split('rows=[]\nfor phase')[0],str(P/'author.py'),'exec'))
sys.path.insert(0,'D:/CodexArtDeps/scipy-1.15.3')
from scipy.optimize import least_squares
OUT=Path('D:/CodexArtBackups/lord-attack-r21');OUT.mkdir(exist_ok=True)
SRC=Path('D:/CodexArtBackups/lord-attack-r20/Lord_R20_Soft_Crouched_Attack_REVIEW.blend')
bpy.ops.wm.open_mainfile(filepath=str(SRC))
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];guard.rig=rig;scene=bpy.context.scene
weapon=bpy.data.objects['Lord_Drawn_Spathion'];skin=bpy.data.objects['Male_Peasant_Arms'];torso=bpy.data.objects['Lord_R14_Lamellar_Torso'];sourceCape=bpy.data.objects['Lord_R43_Settled_Cape']
scene.frame_set(30);bpy.context.view_layer.update()
startBasis={p.name:p.matrix_basis.copy() for p in rig.pose.bones}
for o in [rig,weapon,sourceCape]:
 if o.animation_data and o.animation_data.action:o.animation_data.action.use_fake_user=True;o.animation_data.action=None
models={s:coupled.Arm(rig,cal[s]['setup']) for s in 'lr'}
v0=np.r_[models['l'].base,models['r'].base,json.loads(Path('D:/CodexArtBackups/lord-attack-r20/authoring_report.json').read_text())['samples'][30]['values'][14:]]
gripShift=originalSockets['l'][2]-(weaponLocal[:,2].min()+.045)
originalSockets['l'][2]-=gripShift;originalSockets['r'][2]-=gripShift
sockets['l']=originalSockets['l'].copy();sockets['r'][2]=originalSockets['r'][2]-.04*s5(.5/.4)

def pose_arc(angle,bend):
 for name,M in startBasis.items():rig.pose.bones[name].matrix_basis=M
 bpy.context.view_layer.update()
 for n,degrees in [('spine_01',bend*.8),('spine_02',bend*.2)]:
  pb=rig.pose.bones[n];M=pb.matrix.copy();q=Quaternion(Vector((1,0,0)),math.radians(degrees));pb.matrix=Matrix.LocRotScale(M.translation,q@M.to_quaternion(),M.to_scale());bpy.context.view_layer.update()
 A=rig.pose.bones[models['l'].names['Shoulder']].head.copy();B=rig.pose.bones[models['r'].names['Shoulder']].head.copy();axis=(A-B).normalized();q=Quaternion(axis,math.radians(angle))
 for s in 'lr':
  pb=rig.pose.bones[models[s].names['Shoulder']];M=pb.matrix.copy();desired=Matrix.LocRotScale(M.translation,q@M.to_quaternion(),M.to_scale())
  parent=pb.parent;local=(parent.matrix@parent.bone.matrix_local.inverted()@pb.bone.matrix_local).inverted()@desired
  pb.rotation_euler=local.to_euler('XYZ',pb.rotation_euler);bpy.context.view_layer.update()
 models.update({s:coupled.Arm(rig,cal[s]['setup']) for s in 'lr'})
 guide=np.r_[models['l'].base,models['r'].base,v0[14:]]
 for n in skinFields:staticSkin[n]=np.array(rig.pose.bones[n].matrix)
 _,normals,offsets=hull(gk.world_mesh(torso)[0])
 h0,Q0,pos0=current(guide)
 low,high=lo.copy(),hi.copy()
 for i,s in [(3,'l'),(10,'r')]:low[i]=max(low[i],guide[i]-math.radians(16),math.radians(20-cal[s]['setup']['neutral_flex_deg']));high[i]=min(high[i],guide[i]+math.radians(16))
 def residual(v):
  hands,Q,pos=current(v);r=[*(640000*(hands['l'][0]-(pos+Q@sockets['l']))),*(15*(v-guide)),*(500*(hands['r'][0]-h0['r'][0])),*(500*(Q[:,2]-Q0[:,2]))]
  relative=Matrix((Q@sourceR.T@sourceHands['l'][1]).T@hands['l'][1]).to_quaternion();localaxis=(Q@sourceR.T@sourceHands['l'][1]).T@Q[:,2];roll=2*math.atan2(float(np.array(relative)[1:]@localaxis),relative.w);roll=(roll+math.pi)%(2*math.pi)-math.pi;r.append(120000*max(0,abs(roll)-math.radians(26)))
  cloth=skin_guide(hands);distance=np.max(cloth@normals.T-offsets,axis=1);r.extend(200000*np.maximum(0,.012-distance))
  for s in 'lr':
   H=hands[s][2];p=np.array(cal[s]['palm_hand_local_m']);a=np.array(cal[s]['palm_axes']['width_hand_local']);point=H[:3,:3]@p+H[:3,3]
   width=mapped(point+H[:3,:3]@a*.005)-mapped(point-H[:3,:3]@a*.005);width/=np.linalg.norm(width)
   angle=math.acos(np.clip(abs(float(width@Q[:,2])),-1,1));r.append(350000*max(0,angle-math.radians(channelLimits[s]-1)))
   M=hands[s][3];E=M['Elbow'][:3,3];F=M['HandDriver'][:3,3]
   for t in [.25,.5,.75]:
    point=mapped(RW[:3,:3]@(E+(F-E)*t)+RW[:3,3]);r.append(50000*max(0,.055-float(np.max(normals@point-offsets))))
  return np.array(r)
 def jac(v):return np.column_stack([(residual(v+np.eye(len(v))[i]*.0002)-residual(v-np.eye(len(v))[i]*.0002))/.0004 for i in range(len(v))])
 x=least_squares(residual,np.clip(guide,low+1e-7,high-1e-7),bounds=(low,high),jac=jac,max_nfev=200,ftol=1e-9,gtol=1e-8,xtol=1e-9).x
 for i,s in enumerate('lr'):models[s].apply(x[7*i:7*i+7])
 bpy.context.view_layer.update();_,Q,pos=current(x);W=Matrix(Q.tolist()).to_4x4();W.translation=Vector(pos);weapon.matrix_world=W;bpy.context.view_layer.update()
 return x,W

if __name__=='__main__':
 rows=[]
 for angle,bend in [(0,0),(20,26),(25,26),(30,26),(35,26),(40,26)]:
  status='PASS';obs={}
  try:x,W=pose_arc(angle,bend);guard.structural();obs=observe(W);equipped_observation(obs)
  except Exception as e:status=str(e)
  rows.append(dict(angle=angle,bend=bend,status=status,arms=obs,values=x.tolist(),weapon=[list(r) for r in W]));print('## R21 arc',angle,bend,status,flush=True)
  if status=='PASS':bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(OUT/f'arc_{angle}.blend'),compress=True)
 (OUT/'arc_probe.json').write_text(json.dumps(rows,indent=2))
