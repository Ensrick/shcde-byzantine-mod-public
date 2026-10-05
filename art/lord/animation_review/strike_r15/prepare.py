"""Whole-body target sequence with inspected authored chop as a torso motion prior."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;ROOT.mkdir(exist_ok=True)
R13=ROOT.parent/'overhead_r13/raised';assert sha(bpy.data.filepath)=='a7f336b6be788820a598e0315931a85527bd49c6645b90b2b79ac5df18dc7511'
protected=snapshot();cal=json.loads((R13/'channel_calibration.json').read_text())
original=rig.animation_data.action;original.use_fake_user=True;source_basis={pb.name:pb.matrix_basis.copy() for pb in rig.pose.bones}
source_pose={pb.name:pb.matrix.copy() for pb in rig.pose.bones};weapon=bpy.data.objects['Lord_Drawn_Spathion'];weaponW=weapon.matrix_world.copy()
np.savez_compressed(ROOT/'source_surfaces.npz',**{o.name:gk.world_mesh(o)[0] for o in bpy.data.objects if o.type=='MESH' and not o.hide_render})
srcpath=ART/'reference_workflow/renderer/output/kaykit_twohand_chop/joints.json';src=json.loads(srcpath.read_text())['samples']
def donorq(name,frame):
 for a,b in zip(src,src[1:]):
  if a['source_frame']<=frame<=b['source_frame']:
   return Matrix(a['bones'][name]['matrix_world']).to_quaternion().slerp(Matrix(b['bones'][name]['matrix_world']).to_quaternion(),(frame-a['source_frame'])/(b['source_frame']-a['source_frame']))
 return Matrix(src[-1]['bones'][name]['matrix_world']).to_quaternion()
def smooth(t):return max(0,min(1,t))**2*(3-2*max(0,min(1,t)))
def seq(f,keys):
 if f<=keys[0][0]:return np.array(keys[0][1],float)
 for (a,A),(b,B) in zip(keys,keys[1:]):
  if f<=b:return np.array(A)+(np.array(B)-np.array(A))*smooth((f-a)/(b-a))
 return np.array(keys[-1][1],float)
body_names=['pelvis','spine_01','spine_02','spine_03','neck_01','Head']+[n+'_'+s for s in 'lr' for n in ['thigh','calf','foot']]
draft=original.copy();draft.name='Lord_R15_Whole_Body_Strike_Base';draft.use_fake_user=True;ac.play(rig,draft)
for fc in list(ac.channelbag(draft).fcurves):
 if any(fc.data_path.startswith(f'pose.bones["{n}"]') for n in body_names):ac.channelbag(draft).fcurves.remove(fc)
legs={}
for s in 'lr':
 U,E,W=[rig.data.bones[n+'_'+s].head_local for n in ['thigh','calf','foot']];upper=(E-U).normalized();lower=(W-E).normalized();H=upper.cross(lower).normalized()
 legs[s]={'upper_rest':rig.data.bones['thigh_'+s].matrix_local.to_quaternion(),'lower_rest':rig.data.bones['calf_'+s].matrix_local.to_quaternion(),
 'upper_direction':upper,'hinge':H,'rest_flex':upper.angle(lower),'upper_length':(E-U).length,'lower_length':(W-E).length}
cape=bpy.data.objects['Lord_R43_Settled_Cape'];capeW=cape.matrix_world.copy();cape.rotation_mode='QUATERNION'
for o in [cape,weapon]:
 if o.animation_data:o.animation_data_clear()
o0=bindings.forward_height(rig.matrix_world@source_pose['spine_03'].translation)
startpoint=weaponW@Vector((0,0,.70));axis=weaponW.col[2].to_3d().normalized()
frames=[]
visibility={o.name:o.hide_viewport for o in bpy.data.objects if o.type=='MESH'}
for name in visibility:
 if name!='Lord_R14_Lamellar_Torso':bpy.data.objects[name].hide_viewport=True
for f in range(45):
 scene.frame_set(f)
 for pb in rig.pose.bones:pb.matrix_basis=source_basis[pb.name]
 bpy.context.view_layer.update()
 step=float(seq(f,[(0,0),(8,0),(34,1),(84,1)]));travel=float(seq(f,[(0,0),(12,0),(40,1),(84,1)]))
 lift=.075*math.sin(math.pi*step)
 df=float(seq(f,[(0,19.6),(8,19.6),(34,29.4),(74,49),(84,49)]));envelope=1-float(seq(f,[(0,0),(44,0),(78,1),(84,1)]))
 def dq(name):
  # Reverse the donor's torso-turn direction for this opposite-side mace arc;
  # retain its authored forward dip and phase relationships as a motion prior.
  v=(donorq(name,df)@donorq(name,19.6).inverted()).to_exponential_map();v.z=-v.z
  return Quaternion().slerp(Quaternion(v),.62*envelope)
 hip=dq('hips');chest=dq('chest');head=dq('head')
 bend=float(seq(f,[(0,0),(8,0),(20,.35),(34,1),(44,1)]))
 hip=Quaternion((1,0,0),math.radians(8*bend))@hip
 chest=Quaternion((1,0,0),math.radians(28*bend))@chest
 head=Quaternion((1,0,0),math.radians(20*bend))@head
 # The upper/right hand advances along the shaft. Turn the shoulder frame
 # with it instead of compensating through a deeply folded left elbow.
 hip=Quaternion((0,0,1),math.radians(12*bend))@hip
 chest=Quaternion((0,0,1),math.radians(25*bend))@chest
 # Authored global rotation deltas are applied at the corresponding complete
 # torso frames. Joint positions/lengths remain inherited, not source cartoon translations.
 pelvis=rig.pose.bones['pelvis'];pos=source_pose['pelvis'].translation+Vector((-.035*travel,.13*travel,-.080*travel-.015*math.sin(math.pi*travel)))
 pelvis.matrix=Matrix.LocRotScale(pos,hip@source_pose['pelvis'].to_quaternion(),source_pose['pelvis'].to_scale());bpy.context.view_layer.update()
 for n,w in [('spine_01',.33),('spine_02',.67),('spine_03',1.0),('neck_01',1.0)]:
  pb=rig.pose.bones[n];q=hip.slerp(chest,w);pb.matrix=Matrix.LocRotScale(pb.head,q@source_pose[n].to_quaternion(),source_pose[n].to_scale());bpy.context.view_layer.update()
 pb=rig.pose.bones['Head'];pb.matrix=Matrix.LocRotScale(pb.head,head@source_pose['Head'].to_quaternion(),source_pose['Head'].to_scale());bpy.context.view_layer.update()
 targets={s:source_pose['foot_'+s].translation.copy() for s in 'lr'};targets['r']+=Vector((-.020*step,.30*step,lift/bindings.FACTOR))
 def solve_leg(s):
  c=legs[s];up=rig.pose.bones['thigh_'+s];lo=rig.pose.bones['calf_'+s];foot=rig.pose.bones['foot_'+s];S=up.head.copy();W=targets[s]
  assert (W-S).length<c['upper_length']+c['lower_length']-.003,('unreachable leg target',f,s,list(S),list(W))
  E=choose_elbow(S,W,c['upper_length'],c['lower_length'],(0,-1,0));U=(E-S).normalized();L=(W-E).normalized();H=U.cross(L).normalized();flex=U.angle(L)
  assert 0<math.degrees(flex)<100,('knee hinge',f,s,math.degrees(flex))
  q=(axes(U,H)@axes(c['upper_direction'],c['hinge']).inverted()).to_quaternion()@c['upper_rest']
  up.matrix=Matrix.LocRotScale(S,q,up.matrix.to_scale());bpy.context.view_layer.update()
  lq=Quaternion(H,flex-c['rest_flex'])@q@c['upper_rest'].inverted()@c['lower_rest'];lo.matrix=Matrix.LocRotScale(lo.head,lq,lo.matrix.to_scale());bpy.context.view_layer.update()
  foot.matrix=Matrix.LocRotScale(foot.head,source_pose['foot_'+s].to_quaternion(),foot.matrix.to_scale());bpy.context.view_layer.update()
  return math.degrees(flex)
 knee={s:solve_leg(s) for s in 'lr'}
 if f<=8:
  for n in body_names:rig.pose.bones[n].matrix_basis=source_basis[n]
  bpy.context.view_layer.update()
 # The approved frozen cape has no cloth or armature. Register its rigid chest
 # follow explicitly; no cloth simulation is claimed in this action draft.
 anchor=bindings.forward_height(rig.matrix_world@rig.pose.bones['spine_03'].head)
 cape.matrix_world=Matrix.Translation(anchor)@chest.to_matrix().to_4x4()@Matrix.Translation(-o0)@capeW
 for prop in ['location','rotation_quaternion','scale']:cape.keyframe_insert(prop,frame=f)
 # Arc travels upward first, then forward/down; never shortest-path backwards through the crown.
 angle=float(seq(f,[(0,0),(8,0),(19,80),(34,183),(43,192),(75,56),(84,56)]))
 pivot=Vector(seq(f,[(0,list(startpoint)),(8,list(startpoint)),(19,(.08,-.32,1.48)),(34,(.10,-.20,1.16)),(43,(.12,-.18,1.11)),(75,(.13,-.20,1.18)),(84,(.13,-.20,1.18))]))
 rotation=Quaternion(Vector((1,0,0)),math.radians(angle));W=rotation.to_matrix().to_4x4()@weaponW;W.translation=pivot-W.to_3x3()@Vector((0,0,.70))
 delta=W@weaponW.inverted();armframes={}
 for s,c0 in cal['arms'].items():
  c=json.loads(json.dumps(c0));point=bindings.forward_height(rig.matrix_world@source_pose['hand_'+s]@Vector(c['palm_hand_local_m']));target=delta@point
  direction=bindings.height_direction(point,rig.matrix_world.to_3x3()@source_pose['hand_'+s].to_3x3()@Vector(c['palm_axes']['width_hand_local']));newdirection=delta.to_3x3()@direction
  c['target_palm_rig_preheight']=list(rig.matrix_world.inverted()@bindings.inverse_height(target));c['target_shaft_rig_preheight']=list(rig.matrix_world.inverted().to_3x3()@bindings.height_direction(target,newdirection,True));c['desired_palm_world']=list(target);c['desired_channel_world']=list(newdirection.normalized())
  left=(rig.pose.bones['upperarm_l'].head-rig.pose.bones['upperarm_r'].head).normalized();up=(rig.pose.bones['Head'].head-rig.pose.bones['pelvis'].head).normalized();forward=left.cross(up).normalized()
  c['body_frame']={'out':list(left if s=='l' else -left),'up':list(up),'forward':list(forward)}
  c['fixed_parent_pose']={n:[list(r) for r in rig.pose.bones[n].matrix] for n in c['fixed_parent_pose']}
  S=rig.pose.bones['upperarm_'+s].head.copy()
  sourceE=source_pose['lowerarm_'+s].translation
  eblend=float(seq(f,[(0,0),(8,0),(28,1),(44,1)]))
  goal=S+(left if s=='l' else -left)*.075+forward*.165-up*.135
  c['elbow_guide_rig']=list(sourceE.lerp(goal,eblend))
  armframes[s]=c
 for n in body_names:
  pb=rig.pose.bones[n]
  for prop in ['location','rotation_quaternion','scale']:pb.keyframe_insert(prop,frame=f)
 armor,_=gk.world_mesh(bpy.data.objects['Lord_R14_Lamellar_Torso'])
 center=armor.mean(0);body_axes=np.column_stack([left,forward,up]);local=(armor-center)@body_axes
 lower=np.min(local,axis=0);upper=np.max(local,axis=0)
 # Conservative rounded body volume, fitted to real equipped armor extents.
 center=center+body_axes@((lower+upper)*.5)
 radii=(upper-lower)*.5
 proxy={'center':center.tolist(),'axes':body_axes.tolist(),'radii':radii.tolist()}
 frames.append({'torso_proxy':proxy,'frame':f,'arms':armframes,'weapon_world_matrix':[list(r) for r in W], 'knees_deg':knee,'right_step_progress':step,'pelvis_travel_progress':travel,'donor_frame':df})
 if f%10==0:print('## Whole body targets',f,knee,flush=True)
for fc in ac.channelbag(draft).fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
for fc in cape.animation_data.action.fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
scene.frame_start=0;scene.frame_end=44;scene.render.fps=30;scene.frame_set(0);bpy.context.view_layer.update()
for name,hidden in visibility.items():bpy.data.objects[name].hide_viewport=hidden
assert all(geo(bpy.data.objects[n])==h for n,h in protected['meshes'].items())
assert all(material_hash(bpy.data.materials[n])==h for n,h in protected['materials'].items())
assert all(acts()[n]==h for n,h in protected['actions'].items())
body=ROOT/'Lord_R15_Strike_Body.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(body),compress=True)
(ROOT/'targets.json').write_text(json.dumps({'frames':frames,'source_sha256':sha(R13/'Lord_R13_Overhead_Preparation.blend'),'body_sha256':sha(body),'protected':protected,'allowed_body_joints':body_names,'reference_joints_sha256':sha(srcpath),'source_hand_matrices':{s:[list(r) for r in source_pose['hand_'+s]] for s in 'lr'}},indent=2))
print('## Full body strike targets',len(frames),'body',sha(body),flush=True)
