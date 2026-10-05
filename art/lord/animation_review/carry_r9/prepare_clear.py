"""Keep the lowered carry while moving the whole grasp 30mm off the chest."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;HERE=ROOT/'forward_clear'
data=json.loads((ROOT/'translation/channel_calibration.json').read_text())
assert sha(bpy.data.filepath)==data['source_sha256']
assert snapshot()==data['protected']
W=Matrix(data['source_weapon_world_matrix']);newW=Matrix(data['weapon_world_matrix'])
newW.translation.y-=.03
delta=newW@W.inverted()
data['weapon_world_matrix']=[list(r) for r in newW]
data['option']['pivot'][1]-=.03
data['option']['note']='same source inclination, lowered 240mm; 30mm farther forward than translation probe for bracer/chest clearance'
for s,c in data['arms'].items():
 point=Vector(c['source_palm_world_m']);newpoint=delta@point
 hand=rig.pose.bones['hand_'+s].matrix
 direction=bindings.height_direction(point,rig.matrix_world.to_3x3()@hand.to_3x3()@Vector(c['palm_axes']['width_hand_local']))
 newdirection=delta.to_3x3()@direction
 c['desired_palm_world']=list(newpoint)
 c['target_palm_rig_preheight']=list(rig.matrix_world.inverted()@bindings.inverse_height(newpoint))
 c['target_shaft_rig_preheight']=list(rig.matrix_world.inverted().to_3x3()@bindings.height_direction(newpoint,newdirection,True))
 c['desired_channel_world']=list(newdirection.normalized())
data['scripts_sha256'][str(F)]=sha(F)
HERE.mkdir(exist_ok=True)
(HERE/'channel_calibration.json').write_text(json.dumps(data,indent=2))
print('## Carry clearance targets',{s:c['desired_palm_world'] for s,c in data['arms'].items()},flush=True)
