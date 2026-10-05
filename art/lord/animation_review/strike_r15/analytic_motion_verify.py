"""Reopen the analytic motion; audit actual equipped surfaces and half frames.

This is an independent measurement, not an artistic approval or a full-body
continuous collision certificate. Write all failures before rejecting the scene.
"""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;sys.path.insert(0,str(ROOT.parent/'fists_r8/aligned'))
sys.path.insert(0,str(ROOT));import surface_axes
import left_controls as lc,right_controls as rc
from mathutils.bvhtree import BVHTree
meta=json.loads((ROOT/'analytic_motion_report.json').read_text());data=json.loads((ROOT/'targets_forward.json').read_text())
assert sha(bpy.data.filepath)==meta['candidate_sha256'];ac.play(rig,bpy.data.actions[meta['action']])
protected=data['protected'];finger_names=[n for n in protected['joints'] if any(n.startswith(d+'_') for d in ['thumb','index','middle','ring','pinky'])];assert len(finger_names)==40
assert all(geo(bpy.data.objects[n])==h for n,h in protected['meshes'].items())
assert all(material_hash(bpy.data.materials[n])==h for n,h in protected['materials'].items())
assert all(acts()[n]==h for n,h in protected['actions'].items())
sourceW=Matrix(data['frames'][0]['weapon_world_matrix']);socket={s:sourceW.inverted()@Vector(data['frames'][0]['arms'][s]['desired_palm_world']) for s in 'lr'}
sourceAngles={}
for s,c in data['frames'][0]['arms'].items():
 sourceHand=Matrix(data['source_hand_matrices'][s]);sourcePalm=bindings.forward_height(rig.matrix_world@sourceHand@Vector(c['palm_hand_local_m']))
 sourceWidth=surface_axes.channel(bindings,rig.matrix_world@sourceHand,c['palm_hand_local_m'],c['palm_axes']['width_hand_local'])
 sourceAngles[s]=math.degrees(sourceWidth.angle(sourceW.col[2].to_3d().normalized()))
limits={s:min(v,180-v)+2 for s,v in sourceAngles.items()}
skin=bpy.data.objects['Male_Peasant_Arms'];torso=bpy.data.objects['Lord_R14_Lamellar_Torso'];weapon=bpy.data.objects['Lord_Drawn_Spathion'];regions={}
av,at=gk.world_mesh(skin)
for s in 'lr':
 groups={g.index for g in skin.vertex_groups if g.name in ['lowerarm_'+s,'hand_'+s,'LORD_R7_TwistSkin' if s=='l' else 'LORD_R8_R_TwistSkin']}
 mask=np.array([sum(w.weight for w in v.groups if w.group in groups)>.6 for v in skin.data.vertices]);regions[s]=at[np.all(mask[at],axis=1)]
 assert len(regions[s])>20
source=np.load(ROOT/'source_surfaces.npz');scene.frame_set(0);bpy.context.view_layer.update()
entry={n:float(np.max(np.abs(gk.world_mesh(bpy.data.objects[n])[0]-source[n]))) for n in ['Male_Peasant_Arms','Male_Peasant_Legs','Lord_R12_Articulated_Lamellar_Skirt','Lord_R14_Lamellar_Torso']}
rows=[];failures=[];previous={};midpoints=[];torsoAxes=[];upper={s:[] for s in 'lr'};baselineBracer={};maxStep=0
if not meta['downstroke_samples_complete']:failures.append('Authoring loop did not complete the downstroke')
if max(entry.values())>=.0001:failures.append('Protected overhead entry surfaces changed')
for f in np.arange(0,44.01,.5):
 scene.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update();j=joints()
 assert all(j[n]==protected['joints'][n] for n in finger_names)
 tv,tt=gk.world_mesh(torso);tree=BVHTree.FromPolygons(tv.tolist(),tt.tolist(),all_triangles=True);av,_=gk.world_mesh(skin);W=weapon.matrix_world
 row={'frame':float(f),'arms':{},'soles':{},'weapon_torso_pairs':len(gk.world_bvh(weapon).overlap(tree))};palms={}
 phase0=meta['samples'][int(f)]['phase'];phase1=meta['samples'][min(44,int(f)+1)]['phase'];phase=phase0+(phase1-phase0)*(f%1)
 for s,module in [('l',lc),('r',rc)]:
  c=data['frames'][0]['arms'][s];m=module.measure(rig,c['setup']);palm=bindings.forward_height(rig.matrix_world@rig.pose.bones['hand_'+s].matrix@Vector(c['palm_hand_local_m']));palms[s]=palm
  expectedSocket=socket[s]-Vector((0,0,.10*phase)) if s=='r' else socket[s]
  error=(palm-W@expectedSocket).length*1000;width=surface_axes.channel(bindings,rig.matrix_world@rig.pose.bones['hand_'+s].matrix,c['palm_hand_local_m'],c['palm_axes']['width_hand_local'])
  angle=math.degrees(width.angle(W.col[2].to_3d().normalized()));angle=min(angle,180-angle)
  pairs=len(BVHTree.FromPolygons(av.tolist(),regions[s].tolist(),all_triangles=True).overlap(tree))
  bracer=bpy.data.objects['Lord_Varangian_Bracer_'+s.upper()];bracerPairs=len(gk.world_bvh(bracer).overlap(tree));baselineBracer.setdefault(s,bracerPairs)
  row['arms'][s]={'palm_error_mm':error,'shaft_channel_deg':angle,'forearm_triangles':len(regions[s]),'forearm_torso_pairs':pairs,'bracer_torso_pairs':bracerPairs,'profiles':m}
  if error>=4:failures.append(f'{f} {s}: palm gap {error:.3f} mm')
  if angle>=limits[s]:failures.append(f'{f} {s}: shaft/channel angle {angle:.3f}')
  if pairs:failures.append(f'{f} {s}: forearm/torso {pairs} pairs')
  if bracerPairs>baselineBracer[s]:failures.append(f'{f} {s}: new bracer/torso {bracerPairs} pairs')
  if not 9.9<=m['signed_elbow_flex_deg']<=140.1 or m['elbow_plane_residual']>=1e-4:failures.append(f'{f} {s}: positive calibrated hinge failed')
  if m['actual_glove_to_forearm_deg']>=40.1:failures.append(f'{f} {s}: actual wrist bend {m["actual_glove_to_forearm_deg"]:.3f}')
  upper[s].append((rig.pose.bones['lowerarm_'+s].head-rig.pose.bones['upperarm_'+s].head).normalized().copy())
  co,_=gk.world_mesh(bpy.data.objects['Lord_Varangian_BootGreave_'+s.upper()]);row['soles'][s]=float(co[:,2].min())
  if row['soles'][s]<-.006:failures.append(f'{f} {s}: boot below ground')
 for n in ['pelvis','spine_03','Head','upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r','thigh_l','calf_l','thigh_r','calf_r']:
  q=rig.pose.bones[n].matrix.to_quaternion()
  if n in previous:
   delta=math.degrees(q.rotation_difference(previous[n]).angle);delta=min(delta,360-delta);maxStep=max(maxStep,delta)
   if delta>=15:failures.append(f'{f} {n}: half-frame jump {delta:.3f} degrees')
  previous[n]=q
 midpoints.append((palms['l']+palms['r'])*.5);torsoAxes.append((rig.pose.bones['spine_03'].head-rig.pose.bones['pelvis'].head).normalized().copy());rows.append(row)
 if row['weapon_torso_pairs']:failures.append(f'{f}: mace intersects torso')
 if f%10==0:print('## Analytic saved-motion audit',f,flush=True)
report={'scene_sha256':meta['candidate_sha256'],'action':meta['action'],'script_sha256':sha(F),'passed_measured_subset':not failures,'failures':failures,'samples':rows,'entry_surface_error_m':entry,'protected_meshes':len(protected['meshes']),'protected_materials':len(protected['materials']),'protected_actions':len(protected['actions']),'original_finger_locals':len(finger_names),'shaft_channel_limits_deg':limits,'hand_midpoint_drop_m':midpoints[0].z-midpoints[-1].z,'hand_midpoint_forward_m':midpoints[0].y-midpoints[-1].y,'torso_axis_change_deg':math.degrees(torsoAxes[0].angle(torsoAxes[-1])),'upperarm_direction_change_deg':{s:math.degrees(v[0].angle(v[-1])) for s,v in upper.items()},'max_half_frame_joint_step_deg':maxStep,'coverage':'89 reopened half-frame poses: palms/channel, forearm skin and bracers vs equipped chest, positive hinges, wrist bend, soles, original mesh/material/action/finger preservation. Surface overlap does not detect complete containment. Full cloak/outfit contact and continuous collision not certified.','author_review':'pending','scope':'downstroke segment only; recovery not authored'}
(ROOT/'analytic_motion_verification.json').write_text(json.dumps(report,indent=2));print('## Analytic motion verification',report['passed_measured_subset'],'failures',len(failures),flush=True)
assert not failures,failures[:12]
