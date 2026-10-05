"""Plant a modest combat stance and measure full-chain mace targets."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);HERE=F.parent;R9=HERE.parent/'carry_r9/translation';R8=HERE.parent/'fists_r8/aligned'
source_sha=json.loads((R9/'manifest.json').read_text())['candidate_sha256'];assert sha(bpy.data.filepath)==source_sha
protected=snapshot();source_hands={s:rig.pose.bones['hand_'+s].matrix.copy() for s in 'lr'}
np.savez_compressed(HERE/'source_surfaces.npz',**{n:gk.world_mesh(bpy.data.objects[n])[0] for n in ['Male_Peasant_Arms','Male_Peasant_Legs','Lord_Varangian_BootGreave_L','Lord_Varangian_BootGreave_R']})
oldW=bpy.data.objects['Lord_Drawn_Spathion'].matrix_world.copy();before_head=rig.pose.bones['Head'].head.copy()
previous=HERE.parent/'combat_r10/close40/Lord_R10_Combat_Stance.blend';previous_sha='d2977404fe8567c18100c1bd88c9725fa4e87506e1285def56a9a918f2334fef';assert sha(previous)==previous_sha
original=rig.animation_data.action;draft=original.copy();draft.name='Lord_R11_Combat_Stance_Body';draft.use_fake_user=True;ac.play(rig,draft)
leg_names=['pelvis','spine_01','spine_02','Head']+[n+'_'+s for s in 'lr' for n in ['thigh','calf','foot']]
for fc in list(ac.channelbag(draft).fcurves):
 if any(fc.data_path.startswith(f'pose.bones["{n}"]') for n in leg_names):ac.channelbag(draft).fcurves.remove(fc)
foot_matrices={s:rig.pose.bones['foot_'+s].matrix.copy() for s in 'lr'}
leg_cal={}
for s in 'lr':
 U,E,W=[rig.data.bones[n+'_'+s].head_local for n in ['thigh','calf','foot']]
 upper=(E-U).normalized();lower=(W-E).normalized();hinge=upper.cross(lower);assert hinge.length>.01
 leg_cal[s]={'upper_rest':rig.data.bones['thigh_'+s].matrix_local.to_quaternion(),
  'lower_rest':rig.data.bones['calf_'+s].matrix_local.to_quaternion(),
  'upper_direction':upper,'hinge':hinge.normalized(),'rest_flex':upper.angle(lower),
  'upper_length':(E-U).length,'lower_length':(W-E).length}
old_pelvis=rig.pose.bones['pelvis'].matrix.copy();old_chest=rig.pose.bones['spine_03'].matrix.copy();old_head=rig.pose.bones['Head'].matrix.copy()
def yaw_joint(n,degrees,drop=0):
 pb=rig.pose.bones[n];M=pb.matrix.copy();q=Quaternion(Vector((0,0,1)),math.radians(degrees))@M.to_quaternion()
 position=M.translation.copy();position.z-=drop;pb.matrix=Matrix.LocRotScale(position,q,M.to_scale());bpy.context.view_layer.update()
yaw_joint('pelvis',-8,.040);yaw_joint('spine_01',-4);yaw_joint('spine_02',-4)
head=rig.pose.bones['Head'];head.matrix=Matrix.LocRotScale(head.head,old_head.to_quaternion(),head.matrix.to_scale());bpy.context.view_layer.update()
new_pelvis=rig.pose.bones['pelvis'].matrix.copy();new_chest=rig.pose.bones['spine_03'].matrix.copy()
body_turn={'pelvis_yaw_change_deg':-8,'additional_spine_yaw_deg':[-4,-4],'head_world_rotation_preserved':True,
 'pelvis_before':[list(r) for r in old_pelvis],'pelvis_after':[list(r) for r in new_pelvis],
 'chest_before':[list(r) for r in old_chest],'chest_after':[list(r) for r in new_chest]}

ankles={s:foot_matrices[s].translation.copy() for s in 'lr'}
ankles['l'].x=.225;ankles['l'].y=-.035;ankles['r'].x=-.225;ankles['r'].y=.170
def solve_leg(s):
 c=leg_cal[s];up=rig.pose.bones['thigh_'+s];low=rig.pose.bones['calf_'+s];foot=rig.pose.bones['foot_'+s]
 S=up.head.copy();W=ankles[s];E=choose_elbow(S,W,c['upper_length'],c['lower_length'],(0,-1,0))
 U=(E-S).normalized();L=(W-E).normalized();H=U.cross(L).normalized();flex=U.angle(L)
 assert math.radians(5)<flex<math.radians(40),('combat knee flex',s,math.degrees(flex))
 q=(axes(U,H)@axes(c['upper_direction'],c['hinge']).inverted()).to_quaternion()@c['upper_rest']
 up.matrix=Matrix.LocRotScale(S,q,up.matrix.to_scale());bpy.context.view_layer.update()
 lq=Quaternion(H,flex-c['rest_flex'])@q@c['upper_rest'].inverted()@c['lower_rest']
 low.matrix=Matrix.LocRotScale(low.head,lq,low.matrix.to_scale());bpy.context.view_layer.update()
 foot.matrix=Matrix.LocRotScale(foot.head,foot_matrices[s].to_quaternion(),foot.matrix.to_scale());bpy.context.view_layer.update()
 assert (foot.head-W).length<2e-6
 return {'flex_deg':math.degrees(flex),'hip':list(S),'knee':list(E),'ankle':list(W),'hinge':list(H),
  'upper_length_m':c['upper_length'],'lower_length_m':c['lower_length']}
for _ in range(3):
 legs={s:solve_leg(s) for s in 'lr'}
 for s in 'lr':
  co,_=gk.world_mesh(bpy.data.objects['Lord_Varangian_BootGreave_'+s.upper()]);error=float(co[:,2].min())-bindings.FLOOR
  ankles[s].z-=error/bindings.FACTOR
legs={s:solve_leg(s) for s in 'lr'}
for s in 'lr':
 co,_=gk.world_mesh(bpy.data.objects['Lord_Varangian_BootGreave_'+s.upper()]);legs[s]['sole_min_z_m']=float(co[:,2].min())
 assert abs(legs[s]['sole_min_z_m']-bindings.FLOOR)<.001
# Frozen skirt and settled mantle have no skinning. Carry them with the body's
# vertical shift for this one static pose; this is not a new cloth simulation.
object_transforms={}
for n,oldM,newM in [('Lord_R25_AsImported_Donor_Skirt',old_pelvis,new_pelvis),('Lord_R43_Settled_Cape',old_chest,new_chest)]:
 o=bpy.data.objects[n];source=[list(r) for r in o.matrix_world]
 old_anchor=bindings.forward_height(rig.matrix_world@oldM.translation);new_anchor=bindings.forward_height(rig.matrix_world@newM.translation)
 rotation=newM.to_quaternion()@oldM.to_quaternion().inverted()
 delta=Matrix.Translation(new_anchor)@rotation.to_matrix().to_4x4()@Matrix.Translation(-old_anchor)
 o.matrix_world=delta@o.matrix_world
 object_transforms[n]={'source_world':source,'candidate_world':[list(r) for r in o.matrix_world],
 'follow_joint':'pelvis' if 'Skirt' in n else 'spine_03','static_rigid_follow_only':True}
for n in leg_names:
 pb=rig.pose.bones[n]
 for prop in ['location','rotation_quaternion','scale']:pb.keyframe_insert(prop,frame=96)
bpy.context.view_layer.update()
assert all(geo(bpy.data.objects[n])==h for n,h in protected['meshes'].items())
assert all(material_hash(bpy.data.materials[n])==h for n,h in protected['materials'].items())
assert all(acts()[n]==h for n,h in protected['actions'].items())
assert all(joints()[n]==M for n,M in protected['joints'].items() if n not in leg_names)
body=HERE/'Lord_R11_Combat_Body.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(body),compress=True)
body_meta={'source_sha256':source_sha,'body_sha256':sha(body),'protected':protected,'allowed_body_joints':leg_names,
 'source_hands':{s:[list(r) for r in M] for s,M in source_hands.items()},'legs':legs,'body_turn':body_turn,'previous_r10_sha256':previous_sha,'dependent_static_objects':object_transforms,
 'posture_reference':'CC0 Quaternius UAL1 Sword_Idle frame 16: inspected full-body reference; targets adapted to a shallower upright mace guard, not a copied/baked motion clip',
 'script_sha256':sha(F),'author_review':'pending','game_installation':'none'}
(HERE/'body_manifest.json').write_text(json.dumps(body_meta,indent=2))
data=json.loads((R9/'channel_calibration.json').read_text());axis=oldW.col[2].to_3d().normalized();az=math.atan2(axis.y,axis.x)+math.radians(-16)
cases={'upright55':{'pivot':(.21,-.32,1.10),'inclination_deg':55},
 'upright60':{'pivot':(.19,-.32,1.08),'inclination_deg':60},
 'upright58':{'pivot':(.21,-.30,1.09),'inclination_deg':58}}
for name,option in cases.items():
 folder=HERE/name;folder.mkdir(exist_ok=True);cal=json.loads(json.dumps(data));angle=math.radians(option['inclination_deg'])
 direction=Vector((math.cos(angle)*math.cos(az),math.cos(angle)*math.sin(az),math.sin(angle)))
 newW=axis.rotation_difference(direction).to_matrix().to_4x4()@oldW
 newW.translation=Vector(option['pivot'])-newW.to_3x3()@Vector((0,0,.70));delta=newW@oldW.inverted()
 cal['source_sha256']=source_sha;cal['body_sha256']=sha(body);cal['protected']=protected;cal['source_weapon_world_matrix']=[list(r) for r in oldW]
 cal['source_hand_matrices']=body_meta['source_hands'];cal['weapon_world_matrix']=[list(r) for r in newW];cal['option']=option
 for s,c in cal['arms'].items():
  M=source_hands[s];point=bindings.forward_height(rig.matrix_world@M@Vector(c['palm_hand_local_m']));newpoint=delta@point
  direction=bindings.height_direction(point,rig.matrix_world.to_3x3()@M.to_3x3()@Vector(c['palm_axes']['width_hand_local']))
  newdirection=delta.to_3x3()@direction;c['source_palm_world_m']=list(point);c['desired_palm_world']=list(newpoint)
  c['target_palm_rig_preheight']=list(rig.matrix_world.inverted()@bindings.inverse_height(newpoint))
  c['target_shaft_rig_preheight']=list(rig.matrix_world.inverted().to_3x3()@bindings.height_direction(newpoint,newdirection,True))
  c['desired_channel_world']=list(newdirection.normalized())
  left=(rig.pose.bones['upperarm_l'].head-rig.pose.bones['upperarm_r'].head).normalized();up=(rig.pose.bones['Head'].head-rig.pose.bones['pelvis'].head).normalized();forward=left.cross(up).normalized()
  c['body_frame']={'out':list(left if s=='l' else -left),'up':list(up),'forward':list(forward)}
  c['fixed_parent_pose']={n:[list(r) for r in rig.pose.bones[n].matrix] for n in c['fixed_parent_pose']}
 cal['scripts_sha256']={str(p):sha(p) for p in [F,R8/'left_controls.py',R8/'right_controls.py',HERE.parent/'fists_r8/fit_alignment.py']}
 (folder/'channel_calibration.json').write_text(json.dumps(cal,indent=2))
print('## Combat stance body and targets',json.dumps({'body_sha256':sha(body),'legs':legs,'cases':cases}),flush=True)
