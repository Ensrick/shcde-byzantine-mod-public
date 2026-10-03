"""Bake the selected native plume for unchanged living clips; resumable, scoped."""
import bpy,sys,json,hashlib,math
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'transition_cloth_r1';sys.path[:0]=[str(HERE),str(OLD)]
import profiles
from motion_common import Motion,ac,b1
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((OLD/'motion_receipt.json').read_text());assert sha(bpy.data.filepath)==r['candidate_sha256']
profile='springy_tip';profile_sha=hashlib.sha256(json.dumps(profiles.PROFILES[profile],sort_keys=True).encode()).hexdigest()
allclips={**r['cores'],**r['transitions']};requested=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else list(allclips)
assert all(name in allclips for name in requested)
report=HERE/'cloth_receipt.json';previous=json.loads(report.read_text()) if report.exists() else None
if previous:
 assert previous['source_sha256']==r['candidate_sha256'] and previous['profile_sha256']==profile_sha
results=previous['clips'] if previous else {}
for label,clip in results.items():
 assert sha(clip['file'])==clip['sha256']
 effective=profiles.CLIP_PROFILES.get(label,profile)
 assert clip['settings']['profile']==effective,('changed native clip profile',label)
 if 'clip_profile_sha256' in clip:
  assert clip['clip_profile_sha256']==hashlib.sha256(json.dumps(profiles.PROFILES[effective],sort_keys=True).encode()).hexdigest()
todo={label:allclips[label] for label in requested if label not in results};m=Motion();pc=profiles.pc;hz=30;timelines={};loops={'rest','ready','inspection','walk','run'}
for label,pair in todo.items():
 end=pair['range'][1];length=max(1,round((end-1)/pair['fps']*hz));loop=label in loops;repeat=3 if loop else 1;warmup=45
 times=[1.]*warmup+[1.+(end-1)*i/length for cycle in range(repeat) for i in range(length)]+[float(end)];poses=[]
 ac.play(m.rig,bpy.data.actions[pair['body']])
 for t in times:m.scene.frame_set(math.floor(t),subframe=t%1);poses.append(b1.capture(m.rig))
 action=b1.write_action(m.ctx,'FS_R3_Native_Worker_'+label,list(range(1,len(times)+1)),poses)
 timelines[label]={'action':action.name,'total':len(times),'extract_start':warmup+(repeat-1)*length,'length':length+1,'loop':loop,'source_pair':pair,'hz':hz}
keep=set(pc.COLLIDERS)|{pc.PLUME,m.rig.name}
for obj in list(bpy.data.objects):
 if obj.name not in keep:bpy.data.objects.remove(obj,do_unlink=True)
for mesh in bpy.data.meshes:mesh.materials.clear()
for material in list(bpy.data.materials):bpy.data.materials.remove(material,do_unlink=True)
for image in list(bpy.data.images):bpy.data.images.remove(image,do_unlink=True)
action_names={row['action'] for row in timelines.values()}
for action in list(bpy.data.actions):
 if action.name not in action_names:bpy.data.actions.remove(action,do_unlink=True)
m.scene.render.fps=hz;m.scene.render.fps_base=1.;base=np.array([v.co[:] for v in bpy.data.objects[pc.PLUME].data.vertices]);out=HERE/'native';out.mkdir(exist_ok=True)
for label,spec in timelines.items():
 ac.play(m.rig,bpy.data.actions[spec['action']]);m.scene.frame_set(1);print('R3 NATIVE CLIP',label,flush=True)
 clip_profile=profiles.CLIP_PROFILES.get(label,profile)
 original,sim,cloth,pins,settings,added,ground,collection=profiles.setup(m.scene,clip_profile)
 states,world=pc.simulate(m.scene,sim,cloth,original,spec['total']);raw=states[spec['extract_start']:];assert len(raw)==spec['length'];full=pins['full_pins'];display=raw.copy();display[:,full]=base[full];seam=0.
 if spec['loop'] and len(raw)>8:
  difference=(display[-1]-display[0])*.5;seam=float(np.linalg.norm(difference*70,axis=1).max()*1000);window=min(12,(len(raw)-1)//3)
  for i in range(window+1):
   u=i/window;fade=1-u*u*u*(u*(u*6-15)+10);display[i]+=difference*fade;display[-1-i]-=difference*fade
 span=float(np.linalg.norm(np.ptp(raw,axis=0)*70,axis=1).max()*1000)
 step=float(np.linalg.norm(np.diff(raw,axis=0)*70,axis=2).max()*1000) if len(raw)>1 else 0.
 displacement=float(np.linalg.norm((raw-base)*70,axis=2).max()*1000);root=float(np.linalg.norm((raw[:,full]-base[full])*70,axis=2).max()*1000)
 if not (step<20. and displacement<100. and root<2. and seam<6.):
  rejected=HERE/'rejected_native';rejected.mkdir(exist_ok=True);path=rejected/(label+'_'+clip_profile+'.npz')
  np.savez_compressed(path,native=raw,display=display,base=base,proxy_native=pc.last_proxy_native[spec['extract_start']:])
  (rejected/(label+'_'+clip_profile+'.json')).write_text(json.dumps({'clip':label,'file':str(path),'sha256':sha(path),'settings':settings,'span_mm':span,'step_mm':step,'displacement_mm':displacement,'root_mm':root,'seam_mm':seam,'rejected':True},indent=2))
  raise AssertionError(('unsafe native plume',label,span,step,displacement,root,seam))
 path=out/(label+'.npz');np.savez_compressed(path,native=raw,display=display,base=base,proxy_native=pc.last_proxy_native[spec['extract_start']:])
 results[label]={**spec,'file':str(path),'sha256':sha(path),'settings':settings,'clip_profile_sha256':hashlib.sha256(json.dumps(profiles.PROFILES[clip_profile],sort_keys=True).encode()).hexdigest(),'root_vertices':full,'span_helmet_local_mm':span,'max_step_mm':step,'max_displacement_mm':displacement,'max_root_drift_mm':root,'max_seam_adjustment_mm':seam,'attachment_method':pins['method']}
 row={'source':r['candidate'],'source_sha256':r['candidate_sha256'],'profile':profile,'profile_sha256':profile_sha,'clips':results,'complete':set(results)==set(allclips),'author_review':'Pending','provenance':'Untouched native Blender Cloth proxy and mapped detailed samples retained separately from measured sewn-root/loop treatment. Worker never saves its stripped scene.'}
 report.write_text(json.dumps(row,indent=2));pc.clear(sim,added,ground,collection)
 print('R3 CLIP COMPLETE',label,json.dumps({'span_mm':span,'step_mm':step,'settled_mm':displacement}),flush=True)
assert sha(r['candidate'])==r['candidate_sha256']
print('R3 REQUESTED PHYSICS CLIPS FINISHED',flush=True)
