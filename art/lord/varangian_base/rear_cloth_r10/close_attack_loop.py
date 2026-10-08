"""Explicit derived display loop. Healthy native source retained unmodified.

Close position and discrete endpoint velocity during last36 native frames.
No pins/body/assets corrected; no collision projection or rendered-frame blends.
"""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
P=Path(__file__).parent.parent;sys.path[:0]=[str(P.parents[1]/'tools')]
import anim_cookbook as ac
source=Path(bpy.data.filepath);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((source.parent/'report.json').read_text());assert sha(source)==r['candidate_sha256']
audit=json.loads((source.parent/'reopened_audit.json').read_text());assert audit['all_display_samples_clear'] and audit['maximum_body_weapon_error_m']<1e-5
out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)
archive=np.load(source.parent/'raw_cloth.npz');native=archive['positions'];pins=archive['pins'];assert native.shape==(840,1089,3) and np.array_equal(pins,np.arange(33))
lo,hi=r['review_frames'];assert [lo,hi]==[660,840]
samples=native.copy();delta=native[lo-1]-native[hi-1];velocity=(native[lo]-native[lo-1])-(native[hi-1]-native[hi-2])
column=np.arange(1089)%33;delta-=delta[pins][column];velocity-=velocity[pins][column]
assert np.max(np.abs(delta[pins]))==np.max(np.abs(velocity[pins]))==0
length=36;tp=(length-1)/length
def h(t):return t**3*(10-15*t+6*t*t)
def k(t):return t**3*(-4+7*t-3*t*t)
B=((1-h(tp))*delta-velocity)/k(tp)
for f in range(hi-length,hi+1):
 t=(f-(hi-length))/length;samples[f-1]+=h(t)*delta+k(t)*B
assert np.array_equal(samples[:hi-length],native[:hi-length])
assert np.array_equal(samples[:,pins],native[:,pins])
endpoint=float(np.linalg.norm(samples[hi-1]-samples[lo-1],axis=1).max())
velocity_error=float(np.linalg.norm((samples[hi-1]-samples[hi-2])-(samples[lo]-samples[lo-1]),axis=1).max())
assert endpoint<1e-5 and velocity_error<1e-5,(endpoint,velocity_error)
np.savez_compressed(out/'display_cloth.npz',positions=samples,pins=pins)
cape=bpy.data.objects['Lord_R10_Raw_Cloth_Replay'];cape.shape_key_clear();cape.data.vertices.foreach_set('co',samples[lo-1].ravel());cape.data.update();cape.shape_key_add(name='Basis')
for f in range(lo,hi+1):
 key=cape.shape_key_add(name=f'Derived loop display {f:03d}');key.data.foreach_set('co',samples[f-1].ravel())
 for frame,value in [(f-1,0),(f,1),(f+1,0)]:key.value=value;key.keyframe_insert('value',frame=frame)
for fc in ac.channelbag(cape.data.shape_keys.animation_data.action).fcurves:
 for key in fc.keyframe_points:key.interpolation='LINEAR'
bpy.context.scene.frame_set(lo);bpy.context.preferences.filepaths.save_version=0
candidate=out/source.name;bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
r.update(candidate=str(candidate),candidate_sha256=sha(candidate),native_parent=str(source),native_parent_sha256=sha(source),native_samples=str(source.parent/'raw_cloth.npz'),display_samples='display_cloth.npz',display_samples_sha256=sha(out/'display_cloth.npz'),
 loop_closure=dict(frames=length,duration_seconds=length/r['fps'],method='Quintic endpoint position and discrete-velocity correction, free cape only, no pins/body/frame-image blending',maximum_correction_m=float(np.linalg.norm(samples-native,axis=2).max()),endpoint_max_m=endpoint,endpoint_velocity_difference_m_per_frame=velocity_error,unchanged_native_prefix_through=hi-length),
 author_approved=False,loop_recipe_sha256=sha(__file__),scope='Derived3D display loop from preserved native cloth bake; NOT exact native solver output. Original mantle/body/equipment/assets/actions preserved. No sprites/install.')
(out/'report.json').write_text(json.dumps(r,indent=2));print('## Derived loop',endpoint,velocity_error,'max correction',r['loop_closure']['maximum_correction_m'],flush=True)
