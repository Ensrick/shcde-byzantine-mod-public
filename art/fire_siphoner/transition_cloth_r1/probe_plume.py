"""Native cloth proof on the original fidget, without changing its body/prop."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from motion_common import Motion,ac,b1
import plume_common as pc
source=Path(bpy.data.filepath);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();assert sha(source)=='d58ef56f4eb9e9987cbab7a957690706a298e1986794433a1ae28a5ac0353732'
m=Motion();name='FS_Weapon_Inspection_Idle_R1';samples=[];mounts=[]
# 2 seconds static settling, then one six-second original inspection at 30 Hz.
for f in range(1,242):
 t=1. if f<=60 else min(121.,1.+(f-61)*(20./30.))
 p=m.sample(name,name+'_Prop',t);samples.append(p['pose']);mounts.append(p['basis'])
pair=m.write('FS_Plume_Physics_Probe_Timeline_R1',samples,mounts,30)
ac.play(m.rig,bpy.data.actions[pair['body']]);ac.play(m.prop,bpy.data.actions[pair['prop']]);m.scene.render.fps=30;m.scene.render.fps_base=1.;m.scene.frame_set(1)
original,sim,cloth,pins,settings,added,ground,collection=pc.setup(m.scene)
states,world=pc.simulate(m.scene,sim,cloth,original,241)
base=np.array([v.co[:] for v in original.data.vertices]);pinids=pins['full_pins'];drift=float(np.max(np.linalg.norm((states[:,pinids]-base[pinids])*70,axis=2)))
travel=float(np.max(np.linalg.norm((states-base)*70,axis=2)));steps=float(np.max(np.linalg.norm(np.diff(states,axis=0)*70,axis=2)))
np.savez_compressed(HERE/'plume_probe_native.npz',local=states,world=world)
(HERE/'plume_metrics.json').write_text(json.dumps({'settings':settings,'pin_count':len(pinids),'root_drift_mm':drift*1000,'displacement_mm':travel*1000,'step_mm':steps*1000},indent=2))
assert drift<.002,('pinned root drift',drift);assert travel<.08 and steps<.04,(travel,steps)
pc.clear(sim,added,ground,collection)
original.shape_key_add(name='Basis');original.data.shape_keys.use_relative=False
for i,co in enumerate(states):
 original.data.shape_keys.eval_time=(i+1)*10.;key=original.shape_key_add(name=f'Native plume {i+1:04d}',from_mix=False);key.data.foreach_set('co',co.astype(np.float32).ravel());key.interpolation='KEY_LINEAR'
for f in (1,241):original.data.shape_keys.eval_time=f*10.;original.data.shape_keys.keyframe_insert('eval_time',frame=f)
for fc in ac.channelbag(original.data.shape_keys.animation_data.action).fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
m.scene.frame_set(135);m.scene.frame_start=1;m.scene.frame_end=241;bpy.context.preferences.filepaths.save_version=0;dest=HERE/'plume_probe.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
r={'source':str(source),'source_sha256':sha(source),'candidate':str(dest),'candidate_sha256':sha(dest),'pair':pair,'frames':[1,241],'review_frames':[61,241],'fps':30,'settings':settings,'pins':pins,'max_root_drift_mm':drift*1000,'max_displacement_mm':travel*1000,'max_integer_step_mm':steps*1000,'provenance':'Native Blender 4.4 Cloth; stored samples are unmodified native output.','status':'Physics prototype pending saved-file checks and appearance review; not installed.'}
(HERE/'probe_plume.json').write_text(json.dumps(r,indent=2));assert sha(source)==r['source_sha256'];print('PLUME PROBE SAVED',json.dumps({k:r[k] for k in ('max_root_drift_mm','max_displacement_mm','max_integer_step_mm')}),flush=True)
