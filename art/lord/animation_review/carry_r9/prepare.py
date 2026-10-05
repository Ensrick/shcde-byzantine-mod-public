"""Measure the accepted fists and generate bounded lower-carry target options."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);HERE=F.parent;R8=HERE.parent/'fists_r8/aligned'
meta=json.loads((R8/'manifest.json').read_text());assert sha(bpy.data.filepath)==meta['candidate_sha256']
data=json.loads((R8/'channel_calibration.json').read_text());W=bpy.data.objects['Lord_Drawn_Spathion'].matrix_world.copy()
axis=W.col[2].to_3d().normalized();az=math.atan2(axis.y,axis.x);elev=math.asin(axis.z)
cases={'translation':{'pivot':(.21,-.33,1.04),'inclination_deg':math.degrees(elev)},
       'waist':{'pivot':(.24,-.31,1.10),'inclination_deg':17}}
hands={s:rig.pose.bones['hand_'+s].matrix.copy() for s in 'lr'}
source={n:gk.world_mesh(bpy.data.objects[n])[0] for n in ['Male_Peasant_Arms','Lord_Varangian_Bracer_L','Lord_Varangian_Bracer_R','Lord_Nordwar_Glove_L','Lord_Nordwar_Glove_R']}
np.savez_compressed(HERE/'source_arm_surfaces.npz',**source)
for name,option in cases.items():
 folder=HERE/name;folder.mkdir(exist_ok=True)
 incl=math.radians(option['inclination_deg']);new_axis=Vector((math.cos(incl)*math.cos(az),math.cos(incl)*math.sin(az),math.sin(incl)))
 Q=axis.rotation_difference(new_axis);newW=Q.to_matrix().to_4x4()@W
 newW.translation=Vector(option['pivot'])-newW.to_3x3()@Vector((0,0,.70))
 delta=newW@W.inverted();cal=json.loads(json.dumps(data));cal['source_sha256']=sha(bpy.data.filepath)
 cal['source_weapon_world_matrix']=[list(r) for r in W];cal['weapon_world_matrix']=[list(r) for r in newW]
 cal['source_hand_matrices']={s:[list(r) for r in M] for s,M in hands.items()}
 cal['option']=option;cal['protected']=snapshot();cal['native_hands']=meta['native_hands'];cal['cuff_masks']=meta['cuff_masks']
 for s,c in cal['arms'].items():
  hand=hands[s];point=bindings.forward_height(rig.matrix_world@hand@Vector(c['palm_hand_local_m']))
  newpoint=delta@point
  direction=bindings.height_direction(point,rig.matrix_world.to_3x3()@hand.to_3x3()@Vector(c['palm_axes']['width_hand_local']))
  newdirection=delta.to_3x3()@direction
  c['source_palm_world_m']=list(point);c['desired_palm_world']=list(newpoint)
  c['target_palm_rig_preheight']=list(rig.matrix_world.inverted()@bindings.inverse_height(newpoint))
  c['target_shaft_rig_preheight']=list(rig.matrix_world.inverted().to_3x3()@bindings.height_direction(newpoint,newdirection,True))
  c['desired_channel_world']=list(newdirection.normalized())
 cal['scripts_sha256']={str(p):sha(p) for p in [F,R8/'left_controls.py',R8/'right_controls.py',HERE.parent/'fists_r8/fit_alignment.py']}
 (folder/'channel_calibration.json').write_text(json.dumps(cal,indent=2))
 print('## Lower carry targets',name,{s:c['desired_palm_world'] for s,c in cal['arms'].items()},flush=True)
