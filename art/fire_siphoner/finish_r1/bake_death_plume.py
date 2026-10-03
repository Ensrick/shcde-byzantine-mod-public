"""Two native cloth bakes; approved body/drop tracks are never simulated again."""
import bpy,sys,json,hashlib,math
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent
sys.path[:0]=[str(UNIT/'transition_cloth_r1'),str(UNIT/'plume_motion_r3')]
from motion_common import Motion,b1,ac
import profiles
pc=profiles.pc;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
# A fourth fully sewn proxy row keeps detailed strand roots inside the same
# 2 mm gate during the corpse fall. Do not relax that gate for the new motion.
profiles.PROFILES['death_sewn']={**profiles.PROFILES['springy_tip_bash'],'quality':90,'weights':[1.,1.,1.,1.,.9,.7,.55,.4,.3,.25,.25],'pin_stiffness':30.}
r=json.loads((HERE/'motion_receipt.json').read_text());assert sha(bpy.data.filepath)==r['candidate_sha256'];m=Motion();jobs={}
for label,spec in r['deaths'].items():
 times=[1.]*45+list(range(1,91))+[90.]*30;poses=[];ac.play(m.rig,bpy.data.actions[spec['body']])
 for t in times:m.scene.frame_set(int(t));poses.append(b1.capture(m.rig))
 action=b1.write_action(m.ctx,'FS_Finish_Death_Physics_Worker_'+label,list(range(1,len(times)+1)),poses);jobs[label]={'action':action.name,'total':len(times),'extract_start':45,'length':90,'source_pair':spec}
keep=set(pc.COLLIDERS)|{pc.PLUME,m.rig.name}
for obj in list(bpy.data.objects):
 if obj.name not in keep:bpy.data.objects.remove(obj,do_unlink=True)
bpy.data.objects[pc.PLUME].shape_key_clear()
# Start deaths from the already approved, settled alert plume, rather than
# cold-starting from the sculpted unsimulated crest. The production base mesh
# stays unchanged: this initialization is only in this disposable worker.
ready=json.loads((UNIT/'plume_motion_r3/cloth_receipt.json').read_text())['clips']['ready'];assert sha(ready['file'])==ready['sha256']
initial=np.load(ready['file'])['display'][0];bpy.data.objects[pc.PLUME].data.vertices.foreach_set('co',initial.astype(np.float32).ravel());bpy.data.objects[pc.PLUME].data.update()
for mesh in bpy.data.meshes:mesh.materials.clear()
for material in list(bpy.data.materials):bpy.data.materials.remove(material,do_unlink=True)
for image in list(bpy.data.images):bpy.data.images.remove(image,do_unlink=True)
for action in list(bpy.data.actions):
 if action.name not in {row['action'] for row in jobs.values()}:bpy.data.actions.remove(action,do_unlink=True)
m.scene.render.fps=30;m.scene.render.fps_base=1.;base=np.array([v.co[:] for v in bpy.data.objects[pc.PLUME].data.vertices]);out=HERE/'native';out.mkdir(exist_ok=True);results={}
for label,spec in jobs.items():
 ac.play(m.rig,bpy.data.actions[spec['action']]);m.scene.frame_set(1);print('DEATH NATIVE PLUME',label,flush=True)
 original,sim,cloth,pins,settings,added,ground,collection=profiles.setup(m.scene,'death_sewn')
 states,world=pc.simulate(m.scene,sim,cloth,original,spec['total']);raw=states[45:135];full=pins['full_pins'];display=raw.copy();display[:,full]=base[full]
 step=float(np.linalg.norm(np.diff(raw,axis=0)*70,axis=2).max()*1000);displacement=float(np.linalg.norm((raw-base)*70,axis=2).max()*1000);root=float(np.linalg.norm((raw[:,full]-base[full])*70,axis=2).max()*1000)
 path=out/(label+'.npz')
 if path.exists():path.rename(out/(label+'_previous_'+sha(path)[:12]+'.npz'))
 np.savez_compressed(path,native=raw,display=display,base=base,proxy_native=pc.last_proxy_native[45:135],terminal_settle_native=states[135:])
 results[label]={'file':str(path),'sha256':sha(path),'settings':settings,'source_pair':spec['source_pair'],'max_step_mm':step,'max_displacement_mm':displacement,'max_root_drift_mm':root,'root_vertices':full,'passes_existing_limits':step<20 and displacement<100 and root<2,'no_wind_or_noise':True}
 (HERE/'death_cloth_receipt.json').write_text(json.dumps({'source':r['candidate'],'source_sha256':r['candidate_sha256'],'clips':results,'complete':len(results)==2,'native_hz':30,'profile':'death_sewn','initial_equilibrium':{'file':ready['file'],'sha256':ready['sha256'],'sample':'display[0], approved R3 alert crest'}},indent=2));pc.clear(sim,added,ground,collection)
 assert results[label]['passes_existing_limits'],('Unsafe death plume',label,step,displacement,root)
 print('DEATH PLUME COMPLETE',label,step,displacement,root,flush=True)
assert sha(r['candidate'])==r['candidate_sha256']
