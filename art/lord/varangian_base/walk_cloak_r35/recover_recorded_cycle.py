"""Recover an intact earlier full native cycle; no invented missing samples."""
import bpy,sys,json,hashlib,shutil
from pathlib import Path
import numpy as np
REPO=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
OWN=Path(__file__).resolve().parent
sys.path.insert(0,str(REPO/'art/reference_workflow/checks'))
import compare_preservation as cp
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=Path(bpy.data.filepath);assert sha(source)=='5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'
root=Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r35/native_v6')
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
checkpoint=root/'checkpoint.npz';checkpoint_hash=sha(checkpoint);data=np.load(checkpoint);raw=data['positions'].copy();assert int(data['frame'])==300 and raw.shape==(301,1073,3) and np.isfinite(raw).all() and sha(checkpoint)==checkpoint_hash
initial=np.load(root/'initial.npz');faces=initial['faces'];pins=initial['pins'];uv_data=initial['uv'];assert np.array_equal(pins,np.arange(37))
first,last=120,240;review=raw[first:last+1];assert review.shape==(121,1073,3)
for name in ['initial.npz','INPUT_FIT.npz','INPUT_FIT.json','INITIAL_CONTACTS.json','CLOCK_QA.json','pin_targets.npz','SOURCE_CLOTH_SHADER.json']:shutil.copyfile(root/name,out/name)
setup=json.loads((root/'SETUP.json').read_text());setup.update(recorded_frames=[0,300],native_review_frames=[first,last],display_frames=[240,360],actual_warmup_frames=first,original_setup_sha256=sha(root/'SETUP.json'),interrupted_before_original_endpoint=True)
(out/'SETUP.json').write_text(json.dumps(setup,indent=2)+'\n')
np.savez_compressed(out/'native_samples.npz',positions=raw,review_positions=review,faces=faces,pins=pins,frames=np.arange(301))
scene=bpy.context.scene;old=bpy.data.objects['Lord_R25_Native_Cape_Replay']
dm=bpy.data.meshes.new('R35 verified native cape replay');dm.from_pydata(review[0].tolist(),[],faces.tolist());dm.update();dm.materials.append(old.data.materials[0]);uv=dm.uv_layers.new(name=old.data.uv_layers.active.name)
for p in dm.polygons:p.use_smooth=True
for d,q in zip(uv.data,uv_data):d.uv=q
display=bpy.data.objects.new('Lord_R35_Native_Cape_Replay',dm);scene.collection.objects.link(display);display['r35_raw_native_replay']=True;display['team_colour_primary']=True;display.shape_key_add(name='Basis')
for i,v in enumerate(review):
    key=display.shape_key_add(name=f'Native frame {first+i}');key.data.foreach_set('co',v.ravel())
    for f,val in [(239+i,0),(240+i,1),(241+i,0)]:key.value=val;key.keyframe_insert('value',frame=f)
for fc in cp.action_curves(dm.shape_keys.animation_data.action):
    for k in fc.keyframe_points:k.interpolation='LINEAR'
solid=display.modifiers.new('R35 two millimetre wool thickness','SOLIDIFY');solid.thickness=.002;solid.offset=0
scene.frame_set(240);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
candidate=out/'Lord_R35_Cloaked_Walk.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
report={'status':'RECOVERED COMPLETE NATIVE CYCLE; SAVED/VISUAL REVIEW PENDING; LOOP SEAM UNFINISHED','source':str(source),'source_sha256':sha(source),'candidate':str(candidate),'candidate_sha256':sha(candidate),'candidate_bytes':candidate.stat().st_size,'native_steps':301,'warmup_frames':120,'native_review_frames':[120,240],'review_frames':[240,360],'fps':60,'replay_object':display.name,'replay_mesh':dm.name,'replay_shape_keys':dm.shape_keys.name,'replay_action':dm.shape_keys.animation_data.action.name,'colliders':setup['colliders'],'observations':json.loads((root/'progress.json').read_text()),'native_samples_sha256':sha(out/'native_samples.npz'),'setup_sha256':sha(out/'SETUP.json'),'initial_sha256':sha(out/'initial.npz'),'wind':setup['wind'],'raw_maximum_step_m':float(np.linalg.norm(np.diff(raw,axis=0),axis=2).max()),'review_wrap_gap_m':float(np.linalg.norm(review[-1]-review[0],axis=1).max()),'new_actor_keys':False,'checkpoint_sha256':checkpoint_hash,'recovery_recipe_sha256':sha(OWN/'recover_recorded_cycle.py'),'scope':'301 genuine native Cloth steps preserved; exact complete120..240 cycle maps to original periodic actor240..360. No missing samples fabricated, projection/smoothing/loop closure, actor changes, sprite export or install. Loop seam visibly unfinished.'}
(out/'build.json').write_text(json.dumps(report,indent=2)+'\n')
print('## R35 exact recorded full cycle saved',candidate,report['candidate_sha256'],flush=True)
