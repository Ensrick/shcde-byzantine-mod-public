"""Native parameter probes; never save a stripped physics worker as art."""
import bpy,sys,json,hashlib,math
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'transition_cloth_r1'
sys.path[:0]=[str(HERE),str(OLD)]
import profiles
from motion_common import Motion,ac,b1
pc=profiles.pc
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((OLD/'motion_receipt.json').read_text())
assert sha(bpy.data.filepath)==r['candidate_sha256']
m=Motion();pair=r['cores']['inspection'];hz=30;warmup=45;length=180
times=[1.]*warmup+[1.+120*i/length for cycle in range(2) for i in range(length)]+[121.]
ac.play(m.rig,bpy.data.actions[pair['body']]);poses=[]
for t in times:
 m.scene.frame_set(math.floor(t),subframe=t%1);poses.append(b1.capture(m.rig))
timeline=b1.write_action(m.ctx,'FS_Plume_R3_Physics_Probe',list(range(1,len(times)+1)),poses)
keep=set(pc.COLLIDERS)|{pc.PLUME,m.rig.name}
for obj in list(bpy.data.objects):
 if obj.name not in keep:bpy.data.objects.remove(obj,do_unlink=True)
for me in bpy.data.meshes:me.materials.clear()
for mat in list(bpy.data.materials):bpy.data.materials.remove(mat,do_unlink=True)
for im in list(bpy.data.images):bpy.data.images.remove(im,do_unlink=True)
for action in list(bpy.data.actions):
 if action!=timeline:bpy.data.actions.remove(action,do_unlink=True)
m.scene.render.fps=hz;m.scene.render.fps_base=1.
base=np.array([v.co[:] for v in bpy.data.objects[pc.PLUME].data.vertices])
metrics=json.loads((HERE/'probe_metrics.json').read_text()) if (HERE/'probe_metrics.json').exists() else {}; (HERE/'probes').mkdir(exist_ok=True)
requested=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else list(profiles.PROFILES)
assert requested and all(profile in profiles.PROFILES for profile in requested)
for profile in requested:
 ac.play(m.rig,timeline);m.scene.frame_set(1)
 original,sim,cloth,pins,settings,added,ground,collection=profiles.setup(m.scene,profile)
 native,world=pc.simulate(m.scene,sim,cloth,original,len(times));raw=native[warmup+length:]
 assert len(raw)==181
 span=np.linalg.norm(np.ptp(raw,axis=0)*70,axis=1)*1000
 steps=np.linalg.norm(np.diff(raw,axis=0)*70,axis=2)*1000
 displacement=np.linalg.norm((raw-base)*70,axis=2)*1000
 roots=np.linalg.norm((raw[:,pins['full_pins']]-base[pins['full_pins']])*70,axis=2)*1000
 path=HERE/'probes'/(profile+'.npz')
 np.savez_compressed(path,native=raw,base=base,proxy_native=pc.last_proxy_native[warmup+length:])
 metrics[profile]={'settings':settings,'file':str(path),'sha256':sha(path),'span_helmet_local_mm':float(span.max()),'max_from_mean_mm':float(np.linalg.norm((raw-raw.mean(0))*70,axis=2).max()*1000),'max_step_mm':float(steps.max()),'max_settled_displacement_mm':float(displacement.max()),'max_root_drift_mm':float(roots.max()),'loop_gap_mm':float(np.linalg.norm((raw[-1]-raw[0])*70,axis=1).max()*1000),'root_vertices':pins['full_pins']}
 (HERE/'probe_metrics.json').write_text(json.dumps(metrics,indent=2))
 print('PROFILE RESULT',profile,json.dumps({k:v for k,v in metrics[profile].items() if isinstance(v,float)}),flush=True)
 pc.clear(sim,added,ground,collection)
assert sha(bpy.data.filepath)==r['candidate_sha256']
print('ALL PLUME PARAMETER PROBES FINISHED',flush=True)
