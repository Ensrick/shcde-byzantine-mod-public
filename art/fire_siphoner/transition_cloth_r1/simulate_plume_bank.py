"""Physics-only worker; never saves its stripped working scene as an art asset."""
import bpy,sys,json,hashlib,math
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from motion_common import Motion,ac,b1
import plume_proxy_common as pc
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();r=json.loads((HERE/'motion_receipt.json').read_text());source=Path(bpy.data.filepath)
assert sha(source)==r['candidate_sha256'];m=Motion();clips={**r['cores'],**r['transitions']};timelines={};loop_roles={'rest','ready','inspection','walk','run'};hz=30;reuse='--refresh' in sys.argv;previous=None
if reuse:
 previous=json.loads((HERE/'cloth_receipt.json').read_text());assert previous['complete'];parent=r['physics_cache_reuse_parent'];assert sha(parent['source'])==parent['source_sha256'];assert previous['source_sha256']==parent['source_sha256']
 changed=set(parent['changed_clips']);assert all(previous['clips'][k]['source_pair']==v for k,v in clips.items() if k not in changed)
 clips={k:v for k,v in clips.items() if k in changed}
for label,pair in clips.items():
 end=pair['range'][1];duration=(end-1)/pair['fps'];length=max(1,round(duration*hz));loop=label in loop_roles;repeat=3 if loop else 1;warmup=45;times=[1.]*warmup
 for cycle in range(repeat):times += [1.+(end-1)*i/length for i in range(length)]
 times.append(float(end));poses=[];ac.play(m.rig,bpy.data.actions[pair['body']]);m.prop.animation_data_clear()
 for f in times:m.scene.frame_set(math.floor(f),subframe=f%1);poses.append(b1.capture(m.rig))
 name='FS_Physics_Worker_'+label;action=b1.write_action(m.ctx,name,list(range(1,len(poses)+1)),poses);action.use_fake_user=True
 timelines[label]={'action':action.name,'total':len(times),'extract_start':warmup+(repeat-1)*length,'length':length+1,'loop':loop,'source_pair':pair,'hz':hz}
 print('PHYSICS TIMELINE',label,len(times),flush=True)
# The live art master is untouched. Drop render-only assets from this worker to
# keep native simulation memory small while other chats use Blender.
keep=set(pc.COLLIDERS)|{pc.PLUME,m.rig.name}
for obj in list(bpy.data.objects):
 if obj.name not in keep:bpy.data.objects.remove(obj,do_unlink=True)
for me in bpy.data.meshes:me.materials.clear()
for mat in list(bpy.data.materials):bpy.data.materials.remove(mat,do_unlink=True)
for im in list(bpy.data.images):bpy.data.images.remove(im,do_unlink=True)
keep_actions={v['action'] for v in timelines.values()}
for action in list(bpy.data.actions):
 if action.name not in keep_actions:bpy.data.actions.remove(action,do_unlink=True)
m.scene.render.fps=hz;m.scene.render.fps_base=1.;results=previous['clips'] if reuse else {};out=HERE/'native';out.mkdir(exist_ok=True)
base=np.array([v.co[:] for v in bpy.data.objects[pc.PLUME].data.vertices]);report=HERE/'cloth_receipt.json'
for label,spec in timelines.items():
 print('SIMULATING PLUME',label,flush=True);ac.play(m.rig,bpy.data.actions[spec['action']]);m.scene.frame_set(1)
 original,sim,cloth,pins,settings,added,ground,collection=pc.setup(m.scene)
 native,world=pc.simulate(m.scene,sim,cloth,original,spec['total']);raw=native[spec['extract_start']:];assert len(raw)==spec['length'];full=pins['full_pins']
 disp=np.linalg.norm((raw-base)*70,axis=2);steps=np.linalg.norm(np.diff(raw,axis=0)*70,axis=2);drift=np.linalg.norm((raw[:,full]-base[full])*70,axis=2)
 display=raw.copy();seam=0.
 if spec['loop'] and len(raw)>8:
  difference=(raw[-1]-raw[0])*.5;seam=float(np.max(np.linalg.norm(difference*70,axis=1)));window=min(12,(len(raw)-1)//3)
  for i in range(window+1):
   u=i/window;fade=1-u*u*u*(u*(u*6-15)+10);display[i]+=difference*fade;display[-1-i]-=difference*fade
 display[:,full]=base[full] # Freeze the sewn roots; keep raw solver drift separately.
 filepath=out/(label+'.npz');np.savez_compressed(filepath,native=raw,display=display,base=base,proxy_native=pc.last_proxy_native[spec['extract_start']:])
 row={**spec,'file':str(filepath),'sha256':sha(filepath),'settings':settings,'root_vertices':full,'root_strands':len(pins['seeds']),'max_displacement_mm':float(disp.max()*1000),'max_step_mm':float(steps.max()*1000) if len(steps) else 0.,'max_root_drift_mm':float(drift.max()*1000),'max_seam_adjustment_mm':seam*1000,'max_display_adjustment_mm':float(np.linalg.norm((display-raw)*70,axis=2).max()*1000),'attachment_method':pins['method']};results[label]=row
 report.write_text(json.dumps({'source':str(source),'source_sha256':sha(source),'clips':results,'complete':False,'reused_verified_parent':r.get('physics_cache_reuse_parent') if reuse else None,'provenance':'Unmodified native Blender 4.4 Cloth samples stored separately from explicitly measured seam/root treatment. Physics-only scene is never saved as the full art asset.'},indent=2))
 pc.clear(sim,added,ground,collection)
 assert row['max_displacement_mm']<80 and row['max_step_mm']<40 and row['max_root_drift_mm']<2 and row['max_seam_adjustment_mm']<12,('cloth gate',label,row)
 print('PLUME COMPLETE',label,json.dumps({k:row[k] for k in ('max_displacement_mm','max_step_mm','max_seam_adjustment_mm')}),flush=True)
final=json.loads(report.read_text());final['complete']=True;report.write_text(json.dumps(final,indent=2));assert sha(source)==r['candidate_sha256'];print('NATIVE CLOTH BANK COMPLETE',flush=True)
