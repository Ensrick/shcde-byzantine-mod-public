"""Independent saved-action grip, limb, support, collision and preservation checks."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;sys.path.insert(0,str(ROOT.parent/'fists_r8/aligned'));sys.path.insert(0,str(ROOT))
import left_controls as lc,right_controls as rc,controls
meta=json.loads((ROOT/'manifest.json').read_text());data=json.loads((ROOT/'targets_fitted.json').read_text());assert sha(bpy.data.filepath)==meta['candidate_sha256']
for path,h in meta['scripts_sha256'].items():assert sha(path)==h
ac.play(rig,bpy.data.actions[meta['action']]);protected=meta['protected']
assert all(geo(bpy.data.objects[n])==h for n,h in protected['meshes'].items())
assert all(material_hash(bpy.data.materials[n])==h for n,h in protected['materials'].items())
assert all(acts()[n]==h for n,h in protected['actions'].items())
for s,module in [('l',lc),('r',rc)]:controls.configure(module,rig,data['frames'][0]['arms'][s]['setup'])
finger_names=[n for n in protected['joints'] if any(n.startswith(d+'_') for d in ['thumb','index','middle','ring','pinky'])];assert len(finger_names)==40
weapon=bpy.data.objects['Lord_Drawn_Spathion'];frames=[];previous={};maxstep=0;maxgrip=0;minsole=1;maxwrist=0
maxchannel=0;midpoints=[];upper_directions={s:[] for s in 'lr'};torso_directions=[]
source_channels={};channel_limits={}
sourceW=Matrix(data['frames'][0]['weapon_world_matrix']);source_axis=sourceW.col[2].to_3d().normalized()
for s,c in data['frames'][0]['arms'].items():
 width=Vector(c['desired_channel_world']).normalized();angle=math.degrees(width.angle(source_axis));source_channels[s]=min(angle,180-angle)
 channel_limits[s]=source_channels[s]+2
helmet=[o.name for o in bpy.data.objects if not o.hide_render and o.name.startswith('Lord_Helmet') and o.type=='MESH']
contact_targets=['Lord_R14_Lamellar_Torso','Lord_R12_Articulated_Lamellar_Skirt','Male_Peasant_Body','Male_Peasant_Legs','Lord_R43_Settled_Cape']+helmet
soleids={};footpoints={}
for f in np.arange(0,44.01,.5):
 scene.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update();j=joints();assert all(j[n]==protected['joints'][n] for n in finger_names)
 assert all(j[n]==M for n,M in protected['joints'].items() if n not in meta['allowed_joints'])
 W=weapon.matrix_world;grips={};profiles={};palms={};channel_errors={}
 for s,module in [('l',lc),('r',rc)]:
  c=data['frames'][0]['arms'][s];profiles[s]=module.profile(rig,c['setup']);maxwrist=max(maxwrist,profiles[s]['actual_glove_to_forearm_deg'])
  palm=bindings.forward_height(rig.matrix_world@rig.pose.bones['hand_'+s].matrix@Vector(c['palm_hand_local_m']));target=W@Vector((0,0,c['shaft_grip_local_z']))
  # Register source palm/socket residual, not a guessed wrist origin.
  initial=Matrix(data['frames'][0]['weapon_world_matrix']);offset=initial.inverted()@Vector(c['desired_palm_world'])-Vector((0,0,c['shaft_grip_local_z']))
  target=W@Vector(meta.get('mount_local_palm_points',{}).get(s,list(Vector((0,0,c['shaft_grip_local_z']))+offset)))
  error=(palm-target).length;maxgrip=max(maxgrip,error);grips[s]=error;assert error<.004,('lost grip',f,s,error);palms[s]=palm
  actual_width=bindings.height_direction(palm,rig.matrix_world.to_3x3()@rig.pose.bones['hand_'+s].matrix.to_3x3()@Vector(c['palm_axes']['width_hand_local']))
  shaft=W.col[2].to_3d().normalized();angle=math.degrees(actual_width.normalized().angle(shaft));channel_errors[s]=min(angle,180-angle);maxchannel=max(maxchannel,channel_errors[s])
  assert channel_errors[s]<channel_limits[s],('Grip axis deviates from preserved source',f,s,channel_errors[s],channel_limits[s])
  upper_directions[s].append((rig.pose.bones['lowerarm_'+s].head-rig.pose.bones['upperarm_'+s].head).normalized().copy())
 midpoints.append((palms['l']+palms['r'])*.5)
 torso_directions.append((rig.pose.bones['spine_03'].head-rig.pose.bones['pelvis'].head).normalized().copy())
 soles={}
 for s in 'lr':
  co,_=gk.world_mesh(bpy.data.objects['Lord_Varangian_BootGreave_'+s.upper()]);soles[s]=float(co[:,2].min());minsole=min(minsole,soles[s])
  if s not in soleids:soleids[s]=np.flatnonzero(co[:,2]<soles[s]+.004);assert len(soleids[s])>4
  footpoints.setdefault(s,[]).append(co[soleids[s]].mean(0).tolist())
 for n in ['pelvis','spine_03','Head','upperarm_l','lowerarm_l','upperarm_r','lowerarm_r','thigh_l','calf_l','thigh_r','calf_r']:
  q=rig.pose.bones[n].matrix.to_quaternion()
  if n in previous:
   angle=math.degrees(q.rotation_difference(previous[n]).angle);maxstep=max(maxstep,min(angle,360-angle))
  previous[n]=q
 contacts=None
 if f%1==0:
  tree=gk.world_bvh(weapon);contacts={n:len(tree.overlap(gk.world_bvh(bpy.data.objects[n]))) for n in contact_targets}
  skirtcontacts=len(gk.world_bvh(bpy.data.objects['Lord_R12_Articulated_Lamellar_Skirt']).overlap(gk.world_bvh(bpy.data.objects['Male_Peasant_Legs'])))
 else:skirtcontacts=None
 frames.append({'frame':float(f),'grip_m':grips,'shaft_channel_error_deg':channel_errors,'sole_z_m':soles,'profiles':profiles,'mace_contacts':contacts,'skirt_trouser_contacts':skirtcontacts})
 if f%10==0:print('## Strike sample checked',f,flush=True)
source=np.load(ROOT/'source_surfaces.npz');scene.frame_set(0);bpy.context.view_layer.update()
entry={n:float(np.max(np.abs(gk.world_mesh(bpy.data.objects[n])[0]-source[n]))) for n in ['Male_Peasant_Arms','Male_Peasant_Legs','Lord_R12_Articulated_Lamellar_Skirt','Lord_R14_Lamellar_Torso']}
report={'candidate_sha256':meta['candidate_sha256'],'samples':frames,'max_grip_error_m':maxgrip,'max_wrist_bend_deg':maxwrist,'min_boot_sole_z_m':minsole,'max_bone_rotation_half_frame_deg':maxstep,
 'max_shaft_channel_error_deg':maxchannel,'hand_midpoint_drop_m':midpoints[0].z-midpoints[-1].z,'hand_midpoint_forward_travel_m':midpoints[0].y-midpoints[-1].y,
 'source_channel_error_deg':source_channels,'source_relative_channel_limits_deg':channel_limits,
 'torso_axis_change_deg':math.degrees(torso_directions[0].angle(torso_directions[-1])),
 'upperarm_direction_change_deg':{s:math.degrees(v[0].angle(v[-1])) for s,v in upper_directions.items()},
 'entry_surface_error_m':entry,'foot_contact_landmarks':footpoints,'protected_meshes':len(protected['meshes']),'protected_materials':len(protected['materials']),'original_actions':len(protected['actions']),
 'original_fingers':len(finger_names),'status':'sampled checks; author motion review pending','cape':'rigid chest following, no cloth rebake; inherited shoulder fitting provisional'}
(ROOT/'verification.json').write_text(json.dumps(report,indent=2));print('## Saved strike checks',json.dumps({k:v for k,v in report.items() if k not in ['samples','foot_contact_landmarks']}),flush=True)
assert max(entry.values())<.0001,('approved entry changed',entry)
assert minsole>-.006,('boot penetrates ground',minsole)
assert maxstep<15,('animation joint discontinuity',maxstep)
# The preserved source itself has unequal calibrated channel angles. Compare
# against that authority per hand; an arbitrary six-degree absolute cutoff
# rejected the accepted source before any new motion occurred.
assert report['hand_midpoint_drop_m']>.45 and report['hand_midpoint_forward_travel_m']>.20,('Incomplete downward hand travel',report)
assert report['torso_axis_change_deg']>12 and min(report['upperarm_direction_change_deg'].values())>35,('Strike lacks coordinated body/shoulder drive',report)
assert all(not any((r['mace_contacts'] or {}).values()) for r in frames), 'Mace crosses body/equipment; inspect report'
