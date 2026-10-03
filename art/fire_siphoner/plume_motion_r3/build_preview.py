"""Matched old/new native plume banks on the unchanged inspection performance."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'transition_cloth_r1';sys.path[:0]=[str(HERE),str(OLD)]
from motion_common import ac,b1
import preserve,profiles
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
profile=sys.argv[sys.argv.index('--')+1]
metrics=json.loads((HERE/'probe_metrics.json').read_text())[profile]
assert 5.<metrics['span_helmet_local_mm']<80.,('not visible or excessive',metrics)
assert metrics['max_step_mm']<8. and metrics['max_root_drift_mm']<2. and metrics['loop_gap_mm']<6.,('unstable',metrics)
r=json.loads((OLD/'motion_receipt.json').read_text());assert sha(bpy.data.filepath)==r['candidate_sha256'];before=preserve.manifest()
obj=bpy.data.objects[profiles.pc.PLUME];assert obj.data.shape_keys is None
old=json.loads((OLD/'cloth_receipt.json').read_text())['clips']['inspection'];assert sha(old['file'])==old['sha256']
assert sha(metrics['file'])==metrics['sha256']
native=np.load(metrics['file']);raw=native['native'];display=raw.copy();base=native['base'];full=metrics['root_vertices'];display[:,full]=base[full]
difference=(display[-1]-display[0])*.5;window=12
for i in range(window+1):
 u=i/window;fade=1-u*u*u*(u*(u*6-15)+10);display[i]+=difference*fade;display[-1-i]-=difference*fade
assert np.max(np.abs(display[-1]-display[0]))<1e-12
np.savez_compressed(HERE/(profile+'_display.npz'),native=raw,display=display,base=base,proxy_native=native['proxy_native'])
arrays={'before':np.load(old['file'])['display'],'after':display}
obj.shape_key_add(name='Basis');keys=obj.data.shape_keys;keys.use_relative=False;times={}
for label,array in arrays.items():
 times[label]=[]
 for i,co in enumerate(array):
  key=obj.shape_key_add(name=f'R3 {label} {i:03d}',from_mix=False);key.data.foreach_set('co',co.astype(np.float32).ravel());key.interpolation='KEY_LINEAR';times[label].append(float(key.frame))
actions={}
for label,frames in times.items():
 values=[value for i,t in enumerate(frames) for value in (1.+120*i/(len(frames)-1),t)]
 action=ac.write_keys('FS_Plume_Inspection_'+label.title()+'_R3',keys,{('eval_time',0):values});action.use_fake_user=True;actions[label]=action.name
pair=r['cores']['inspection'];rig=bpy.data.objects[b1.RIG];prop=bpy.data.objects['Sol_Hand_Siphon'];ac.play(rig,bpy.data.actions[pair['body']]);ac.play(prop,bpy.data.actions[pair['prop']]);ac.play(keys,bpy.data.actions[actions['after']])
scene=bpy.context.scene;scene.render.fps=20;scene.render.fps_base=1.;scene.frame_start=1;scene.frame_end=121;scene.frame_set(1)
assert max(np.linalg.norm((profiles.pc.evaluated(obj)-display[0])*70,axis=1))*1000<.01
preserved=preserve.check(before);bpy.context.preferences.filepaths.save_version=0
path=HERE/('fire_siphoner_plume_'+profile+'_r3.blend');bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
out={'source':r['candidate'],'source_sha256':r['candidate_sha256'],'candidate':str(path),'candidate_sha256':sha(path),'profile':profile,'body_prop':pair,'plume_actions':actions,'metrics':metrics,'max_display_adjustment_mm':float(np.linalg.norm((display-raw)*70,axis=2).max()*1000),'display_span_mm':float(np.linalg.norm(np.ptp(display,axis=0)*70,axis=1).max()*1000),'preserved':preserved,'author_review':'Pending matched preview','installed':False,'scope':'Inspection plume only. Original body/prop actions and all model base geometry/materials preserved.'}
(HERE/'preview_receipt.json').write_text(json.dumps(out,indent=2))
assert sha(r['candidate'])==r['candidate_sha256']
print('MATCHED PLUME PREVIEW SAVED',path,flush=True)
