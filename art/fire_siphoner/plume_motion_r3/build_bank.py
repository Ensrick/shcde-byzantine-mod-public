"""Restore the full original model and append only the new native plume bank."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'transition_cloth_r1';sys.path[:0]=[str(HERE),str(OLD)]
from motion_common import ac,b1
import preserve,profiles
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();r=json.loads((OLD/'motion_receipt.json').read_text());c=json.loads((HERE/'cloth_receipt.json').read_text())
assert c['complete'] and c['display_join_fitting_version']==3 and c['source_sha256']==r['candidate_sha256'] and sha(bpy.data.filepath)==r['candidate_sha256']
before=preserve.manifest();(HERE/'protected_motion_source.json').write_text(json.dumps(before,indent=2));obj=bpy.data.objects[profiles.pc.PLUME];assert obj.data.shape_keys is None
obj.shape_key_add(name='Basis');keys=obj.data.shape_keys;keys.use_relative=False;times={};pairs={}
for label,clip in c['clips'].items():
 assert sha(clip['file'])==clip['sha256'];array=np.load(clip['file'])['display'];times[label]=[]
 for i,co in enumerate(array):
  key=obj.shape_key_add(name=f'R3 {label} {i:03d}',from_mix=False);key.data.foreach_set('co',co.astype(np.float32).ravel());key.interpolation='KEY_LINEAR';times[label].append(float(key.frame))
 print('R3 PLUME APPENDED',label,len(array),flush=True)
for label,actual_times in times.items():
 clip=c['clips'][label];pair=clip['source_pair'];end=pair['range'][1];count=len(actual_times)
 values=[value for i,t in enumerate(actual_times) for value in (1.+(end-1)*i/(count-1),t)] if end>1 else [1.,actual_times[0]]
 action=ac.write_keys('FS_Plume_'+label.title()+'_Cloth_R3',keys,{('eval_time',0):values});action.use_fake_user=True
 pairs[label]={**pair,'plume':action.name,'actual_absolute_key_frames':actual_times,'native_samples':count,'plume_loop':clip['loop']}
rig=bpy.data.objects[b1.RIG];prop=bpy.data.objects['Sol_Hand_Siphon'];pair=pairs['rest'];ac.play(rig,bpy.data.actions[pair['body']]);ac.play(prop,bpy.data.actions[pair['prop']]);ac.play(keys,bpy.data.actions[pair['plume']]);scene=bpy.context.scene
scene.render.fps=16;scene.render.fps_base=1.;scene.frame_start=1;scene.frame_end=81;scene.frame_set(1);scene['FS_Polish_Pairs_R3']=json.dumps(pairs)
text=bpy.data.texts.new('FS_Select_Living_Clip_R3.py');text.write('''# Change the name, then run manually to select all three saved tracks.
clip="rest"
import bpy,json
scene=bpy.context.scene;pair=json.loads(scene["FS_Polish_Pairs_R3"])[clip]
owners=[bpy.data.objects["Shared_Humanoid_CC0_Rig"],bpy.data.objects["Sol_Hand_Siphon"],bpy.data.objects["IB_Helmet10_plume"].data.shape_keys]
for owner,key in zip(owners,("body","prop","plume")):
 ad=owner.animation_data_create()
 for track in ad.nla_tracks:track.mute=True
 action=bpy.data.actions[pair[key]];ad.action=action;ad.action_slot=action.slots[0]
scene.render.fps=round(pair["fps"]);scene.render.fps_base=scene.render.fps/pair["fps"]
scene.frame_start=1;scene.frame_end=pair["range"][1];scene.frame_set(1)
''')
preserved=preserve.check(before);bpy.context.preferences.filepaths.save_version=0;path=HERE/'fire_siphoner_polished_cloth_r3.blend';bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
out={'source':r['candidate'],'source_sha256':r['candidate_sha256'],'previous_art':json.loads((OLD/'final_receipt.json').read_text())['candidate'],'candidate':str(path),'candidate_sha256':sha(path),'pairs':pairs,'preserved':preserved,'physics_profile':c['profile'],'physics_profile_sha256':c['profile_sha256'],'physics_clip_profiles':{label:clip['settings']['profile'] for label,clip in c['clips'].items()},'author_review':'Pending revised plume review','installed':False,'death_scenes':'Approved R2 scenes remain separate and untouched.'}
(HERE/'final_receipt.json').write_text(json.dumps(out,indent=2));assert sha(r['candidate'])==r['candidate_sha256'];print('FULL R3 PLUME MASTER SAVED',flush=True)
