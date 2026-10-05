"""Bring the raised guard toward the body without changing limb restrictions."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent
original=json.loads((ROOT/'upright55/channel_calibration.json').read_text());assert sha(bpy.data.filepath)==original['body_sha256']
W=Matrix(original['source_weapon_world_matrix']);axis=W.col[2].to_3d().normalized();az=math.atan2(axis.y,axis.x)+math.radians(-16)
for name,pivot,incl in [('ready55a',(.14,-.30,1.08),55),('ready55b',(.15,-.31,1.08),55),('ready58a',(.135,-.30,1.065),58)]:
 data=json.loads(json.dumps(original));angle=math.radians(incl);d=Vector((math.cos(angle)*math.cos(az),math.cos(angle)*math.sin(az),math.sin(angle)))
 newW=axis.rotation_difference(d).to_matrix().to_4x4()@W;newW.translation=Vector(pivot)-newW.to_3x3()@Vector((0,0,.70));delta=newW@W.inverted()
 data['weapon_world_matrix']=[list(r) for r in newW];data['option']={'pivot':pivot,'inclination_deg':incl,'note':'reduced forward reach after farther-out targets failed within unchanged limits'}
 for s,c in data['arms'].items():
  point=Vector(c['source_palm_world_m']);newpoint=delta@point;hand=Matrix(data['source_hand_matrices'][s])
  direction=bindings.height_direction(point,rig.matrix_world.to_3x3()@hand.to_3x3()@Vector(c['palm_axes']['width_hand_local']))
  newdirection=delta.to_3x3()@direction
  c['desired_palm_world']=list(newpoint);c['target_palm_rig_preheight']=list(rig.matrix_world.inverted()@bindings.inverse_height(newpoint))
  c['target_shaft_rig_preheight']=list(rig.matrix_world.inverted().to_3x3()@bindings.height_direction(newpoint,newdirection,True))
  c['desired_channel_world']=list(newdirection.normalized())
 data['scripts_sha256'][str(F)]=sha(F);folder=ROOT/name;folder.mkdir(exist_ok=True)
 (folder/'channel_calibration.json').write_text(json.dumps(data,indent=2))
 print('## Closer combat targets',name,{s:c['desired_palm_world'] for s,c in data['arms'].items()},flush=True)
