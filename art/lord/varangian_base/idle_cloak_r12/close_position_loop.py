"""Small position-only idle loop closure; source attachment/motion retained.

Do not force equal global finite endpoint velocities on an unchanged animated
attachment. Instead report that discrepancy and gate against native adjacent
velocity changes. This is not a C1 claim or an untouched native physics bake.
"""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import anim_cookbook as ac
source=Path(bpy.data.filepath);folder=source.parent;out=Path(sys.argv[-1]);assert not out.exists()
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((folder/'report.json').read_text());assert sha(source)==r['candidate_sha256']
assert r['source_sha256']=='2fd94bb2515b67b03f05ad78de2809ab3c440d466a1c8ee527f8394b4c0fb3c7'
a=json.loads((folder/'reopened_audit.json').read_text());assert a['all_display_samples_clear'] and a['maximum_body_weapon_error_m']<1e-5
archive=np.load(folder/'raw_cloth.npz');native=archive['positions'];pins=archive['pins'];lo,hi=r['review_frames']
assert native.shape==(840,1089,3) and [lo,hi]==[660,840] and r['fps']==60
delta=native[lo-1]-native[hi-1];assert np.linalg.norm(delta[pins],axis=1).max()<1e-8
native_steps=np.diff(native[lo-1:hi],axis=0);native_dv=np.diff(native_steps,axis=0)
native_boundary=native_steps[0]-native_steps[-1]
assert np.linalg.norm(delta,axis=1).max()<.002,'Not a small quiet-idle position correction; stop.'
samples=native.copy();length=36
for f in range(hi-length,hi+1):
 t=(f-(hi-length))/length;blend=t**3*(10-15*t+6*t*t);samples[f-1]+=blend*delta
assert np.array_equal(samples[:hi-length],native[:hi-length]) and np.array_equal(samples[:,pins],native[:,pins])
endpoint=float(np.linalg.norm(samples[hi-1]-samples[lo-1],axis=1).max())
steps=np.diff(samples[lo-1:hi],axis=0);boundary=steps[0]-steps[-1]
boundary_change=float(np.linalg.norm(boundary,axis=1).max());native_internal_change=float(np.linalg.norm(native_dv,axis=2).max())
assert endpoint<1e-5 and boundary_change<=native_internal_change
assert float(np.linalg.norm(steps,axis=2).max())<=float(np.linalg.norm(native_steps,axis=2).max())*1.02
out.mkdir(parents=True);np.savez_compressed(out/'display_cloth.npz',positions=samples,pins=pins)
cape=bpy.data.objects['Lord_R10_Raw_Cloth_Replay'];cape.shape_key_clear();cape.data.vertices.foreach_set('co',samples[lo-1].ravel());cape.data.update();cape.shape_key_add(name='Basis')
for f in range(lo,hi+1):
 key=cape.shape_key_add(name=f'Quiet idle position loop {f:03d}');key.data.foreach_set('co',samples[f-1].ravel())
 for tick,value in [(f-1,0),(f,1),(f+1,0)]:key.value=value;key.keyframe_insert('value',frame=tick)
for fc in ac.channelbag(cape.data.shape_keys.animation_data.action).fcurves:
 for key in fc.keyframe_points:key.interpolation='LINEAR'
bpy.context.scene.frame_set(lo);bpy.context.preferences.filepaths.save_version=0
candidate=out/source.name;bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
r.update(candidate=str(candidate),candidate_sha256=sha(candidate),native_parent=str(source),native_parent_sha256=sha(source),native_samples=str(folder/'raw_cloth.npz'),display_samples='display_cloth.npz',display_samples_sha256=sha(out/'display_cloth.npz'),
 loop_closure=dict(method='Position-only quintic correction during final0.6s; source pins/body unchanged. NOT exact global finite-velocity or C1 closure.',frames=length,duration_seconds=length/r['fps'],maximum_correction_m=float(np.linalg.norm(samples-native,axis=2).max()),endpoint_max_m=endpoint,
  endpoint_velocity_difference_m_per_frame=boundary_change,native_endpoint_velocity_difference_m_per_frame=float(np.linalg.norm(native_boundary,axis=1).max()),native_pin_endpoint_velocity_difference_m_per_frame=float(np.linalg.norm(native_boundary[pins],axis=1).max()),native_maximum_internal_velocity_change_m_per_frame=native_internal_change,
  maximum_display_step_m=float(np.linalg.norm(steps,axis=2).max()),unchanged_native_prefix_through=hi-length),
 author_approved=False,loop_recipe_sha256=sha(__file__),scope='Quiet idle only, derived position loop from retained native Cloth. Original body/pins/actions unchanged; exact global velocity closure is not claimed. No sprites/install.')
(out/'report.json').write_text(json.dumps(r,indent=2));print('## Idle position closure',json.dumps(r['loop_closure']),flush=True)
