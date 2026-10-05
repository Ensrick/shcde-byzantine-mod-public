"""Rigid two-palm attachment at quarter frames; never scale the weapon or alter hands."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;meta=json.loads((ROOT/'manifest.json').read_text());data=json.loads((ROOT/'targets_fitted.json').read_text());assert sha(bpy.data.filepath)==meta['candidate_sha256']
ac.play(rig,bpy.data.actions[meta['action']]);weapon=bpy.data.objects['Lord_Drawn_Spathion'];source_action=weapon.animation_data.action;source_action.use_fake_user=True
visibility={o.name:o.hide_viewport for o in bpy.data.objects if o.type=='MESH'}
for n in visibility:bpy.data.objects[n].hide_viewport=True
def palms():return {s:bindings.forward_height(rig.matrix_world@rig.pose.bones['hand_'+s].matrix@Vector(data['frames'][0]['arms'][s]['palm_hand_local_m'])) for s in 'lr'}
scene.frame_set(0);bpy.context.view_layer.update();first=weapon.matrix_world.copy();local={s:first.inverted()@p for s,p in palms().items()}
samples=[];maximum=0
for f in np.arange(0,44.01,.25):
 scene.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update();W=weapon.matrix_world.copy();actual=palms();predicted={s:W@p for s,p in local.items()}
 pivot=(predicted['l']+predicted['r'])*.5;target=(actual['l']+actual['r'])*.5
 q=(predicted['r']-predicted['l']).normalized().rotation_difference((actual['r']-actual['l']).normalized())
 corrected=Matrix.Translation(target)@q.to_matrix().to_4x4()@Matrix.Translation(-pivot)@W
 errors={s:(corrected@local[s]-actual[s]).length for s in 'lr'};maximum=max(maximum,max(errors.values()))
 samples.append({'frame':float(f),'world_matrix':[list(r) for r in corrected],'grip_residual_m':errors,'mount_rotation_correction_deg':math.degrees(q.angle)})
assert maximum<.004,('Two rigid sockets cannot close without changing source shape',maximum)
draft=source_action.copy();draft.name='Lord_R14_Two_Palm_Rigid_Mount';draft.use_fake_user=True;ac.play(weapon,draft)
for fc in list(ac.channelbag(draft).fcurves):ac.channelbag(draft).fcurves.remove(fc)
previous=None
for row in samples:
 weapon.matrix_world=Matrix(row['world_matrix']);q=weapon.rotation_quaternion.copy()
 if previous and q.dot(previous)<0:q.negate();weapon.rotation_quaternion=q
 previous=q.copy()
 for prop in ['location','rotation_quaternion','scale']:weapon.keyframe_insert(prop,frame=row['frame'])
for fc in ac.channelbag(draft).fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
for n,h in visibility.items():bpy.data.objects[n].hide_viewport=h
scene.frame_set(0);bpy.context.view_layer.update();target=ROOT/'Lord_R14_Descending_Strike_Backstep.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
meta['pre_mount_scene_sha256']=meta['candidate_sha256'];meta['candidate_sha256']=sha(target);meta['mount_local_palm_points']={s:list(p) for s,p in local.items()};meta['mount_samples']=samples;meta['mount_max_residual_m']=maximum;meta['scripts_sha256'][str(F)]=sha(F)
(ROOT/'manifest.json').write_text(json.dumps(meta,indent=2));print('## Rigid palm mount corrected',maximum,'scene',meta['candidate_sha256'],flush=True)
