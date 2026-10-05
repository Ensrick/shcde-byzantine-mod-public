"""Freeze actual overhead pose targets and current native-control calibration."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;ROOT.mkdir(exist_ok=True)
SOURCE=ROOT.parent/'skirt_r12/coherent/Lord_R12_Articulated_Skirt.blend';assert sha(bpy.data.filepath)==sha(SOURCE)=='17848cfec1dc9e3b1254adf68ddd049dc021a1aeaf9177195862f239a0b9814e'
data=json.loads((ROOT.parent/'combat_r11/ready58a/channel_calibration.json').read_text());protected=snapshot()
weapon=bpy.data.objects['Lord_Drawn_Spathion'];oldW=weapon.matrix_world.copy();axis=oldW.col[2].to_3d().normalized()
np.savez_compressed(ROOT/'source_surfaces.npz',**{o.name:gk.world_mesh(o)[0] for o in bpy.data.objects if o.type=='MESH' and not o.hide_render})
source_hands={s:rig.pose.bones['hand_'+s].matrix.copy() for s in 'lr'}
head=gk.world_mesh(bpy.data.objects['CC0_Head_Only'])[0];helm=gk.world_mesh(bpy.data.objects['Lord_Helmet_Plane'])[0]
print('## Lord overhead anatomy',json.dumps({'head_bounds':[head.min(0).tolist(),head.max(0).tolist()],'helmet_bounds':[helm.min(0).tolist(),helm.max(0).tolist()],
 'shoulders':{s:list(bindings.forward_height(rig.matrix_world@rig.pose.bones['upperarm_'+s].head)) for s in 'lr'},'weapon_local_bounds':[[min(v.co[i] for v in weapon.data.vertices) for i in range(3)],[max(v.co[i] for v in weapon.data.vertices) for i in range(3)]]}),flush=True)
for name,pivot,direction in [('raised',(0,-.32,1.75),(-.32,.88,.35)),('forward',(.015,-.34,1.73),(-.28,.89,.36))]:
 folder=ROOT/name;folder.mkdir(exist_ok=True);cal=json.loads(json.dumps(data));d=Vector(direction).normalized()
 newW=axis.rotation_difference(d).to_matrix().to_4x4()@oldW
 newW.translation=Vector(pivot)-newW.to_3x3()@Vector((0,0,.70));delta=newW@oldW.inverted()
 cal['source_sha256']=sha(SOURCE);cal['protected']=protected;cal['source_weapon_world_matrix']=[list(r) for r in oldW];cal['source_hand_matrices']={s:[list(r) for r in M] for s,M in source_hands.items()}
 cal['weapon_world_matrix']=[list(r) for r in newW];cal['option']={'pivot':pivot,'direction':list(d),'grip_spacing_m':.23,'right_grip_local_z':.93,'source_right_grip_local_z':1.20,'note':'static overhead preparation; right hand shifted 270mm down the unchanged shaft'}
 for s,c in cal['arms'].items():
  M=source_hands[s];point=bindings.forward_height(rig.matrix_world@M@Vector(c['palm_hand_local_m']));newpoint=delta@point
  if s=='r':newpoint-=d*.27;c['shaft_grip_local_z']=.93
  # Width axes were calibrated inside the original curled fists. Preserve
  # their reviewed shaft-axis signs; do not substitute wrist bone origins.
  width=bindings.height_direction(point,rig.matrix_world.to_3x3()@M.to_3x3()@Vector(c['palm_axes']['width_hand_local']))
  newwidth=delta.to_3x3()@width
  c['source_palm_world_m']=list(point);c['desired_palm_world']=list(newpoint)
  c['target_palm_rig_preheight']=list(rig.matrix_world.inverted()@bindings.inverse_height(newpoint))
  c['target_shaft_rig_preheight']=list(rig.matrix_world.inverted().to_3x3()@bindings.height_direction(newpoint,newwidth,True));c['desired_channel_world']=list(newwidth.normalized())
  c['fixed_parent_pose']={n:[list(r) for r in rig.pose.bones[n].matrix] for n in c['fixed_parent_pose']}
 cal['scripts_sha256']={str(F):sha(F)}
 (folder/'channel_calibration.json').write_text(json.dumps(cal,indent=2))
 print('## Overhead preparation targets',name,{s:c['desired_palm_world'] for s,c in cal['arms'].items()},flush=True)
(ROOT/'source_manifest.json').write_text(json.dumps({'source':str(SOURCE),'source_sha256':sha(SOURCE),'protected':protected,'source_weapon_world_matrix':[list(r) for r in oldW],'script_sha256':sha(F)},indent=2))
