"""Append verified native cloth samples to the unchanged full art master."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from motion_common import ac,b1
import preserve,plume_common as pc
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();r=json.loads((HERE/'motion_receipt.json').read_text());c=json.loads((HERE/'cloth_receipt.json').read_text());assert c['complete'] and c['source_sha256']==r['candidate_sha256'] and sha(bpy.data.filepath)==r['candidate_sha256']
before=json.loads((HERE/'protected_source.json').read_text());preserve.check(before);obj=bpy.data.objects[pc.PLUME];assert obj.data.shape_keys is None
obj.shape_key_add(name='Basis');keyid=obj.data.shape_keys;keyid.use_relative=False;offset=1;pairs={};pending={};previous_key_frame=0.
for label,clip in c['clips'].items():
 assert sha(clip['file'])==clip['sha256'];data=np.load(clip['file']);coords=data['display'];start=offset;actual_times=[]
 for co in coords:
  key=obj.shape_key_add(name=f'Cloth {label} {offset:04d}',from_mix=False);key.data.foreach_set('co',co.astype(np.float32).ravel());key.interpolation='KEY_LINEAR';assert 9.95<key.frame-previous_key_frame<10.05,('absolute key spacing',offset,key.frame,previous_key_frame);previous_key_frame=key.frame;actual_times.append(float(key.frame));offset+=1
 pending[label]=(start,offset-1,len(coords),actual_times)
 print('APPENDED PLUME',label,len(coords),flush=True)
for label,(start,last,count,actual_times) in pending.items():
 clip=c['clips'][label];pair=clip['source_pair'];end=pair['range'][1];keys=[value for i,k in enumerate(actual_times) for value in (1.+(end-1)*i/(count-1),k)] if end>1 else [1,actual_times[0]]
 action=ac.write_keys('FS_Plume_'+label.title()+'_Cloth_R1',keyid,{('eval_time',0):keys});action.use_fake_user=True
 pairs[label]={**pair,'plume':action.name,'plume_shape_bank':[start,last],'actual_absolute_key_frames':actual_times,'native_samples':count,'plume_loop':clip['loop']}
rig=bpy.data.objects[b1.RIG];prop=bpy.data.objects['Sol_Hand_Siphon'];p=pairs['rest'];ac.play(rig,bpy.data.actions[p['body']]);ac.play(prop,bpy.data.actions[p['prop']]);ac.play(keyid,bpy.data.actions[p['plume']]);scene=bpy.context.scene;scene.render.fps=16;scene.render.fps_base=1.;scene.frame_start=1;scene.frame_end=81;scene.frame_set(1)
scene['FS_Polish_Pairs_R1']=json.dumps(pairs)
text=bpy.data.texts.new('FS_Polish_Select_Clip_R1.py');text.write('''# Change only this clip name, then run this text in Blender.
clip = "rest"
import bpy, json
scene=bpy.context.scene
pair=json.loads(scene["FS_Polish_Pairs_R1"])[clip]
owners=[bpy.data.objects["Shared_Humanoid_CC0_Rig"],bpy.data.objects["Sol_Hand_Siphon"],bpy.data.objects["IB_Helmet10_plume"].data.shape_keys]
for owner,key in zip(owners,("body","prop","plume")):
 ad=owner.animation_data_create()
 for track in ad.nla_tracks: track.mute=True
 action=bpy.data.actions[pair[key]];ad.action=action;ad.action_slot=action.slots[0]
scene.render.fps=round(pair["fps"])
scene.render.fps_base=scene.render.fps/pair["fps"]
scene.frame_start=1;scene.frame_end=pair["range"][1];scene.frame_set(1)
print("Selected",clip,"at",pair["fps"],"fps")
''')
preserved=preserve.check(before);bpy.context.preferences.filepaths.save_version=0;revision='r2' if r.get('physics_cache_reuse_parent') else 'r1';dest=HERE/f'fire_siphoner_polished_cloth_{revision}.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
(HERE/'final_receipt.json').write_text(json.dumps({'source':r['source'],'source_sha256':r['source_sha256'],'motion_source':r['candidate'],'motion_sha256':r['candidate_sha256'],'candidate':str(dest),'candidate_sha256':sha(dest),'pairs':pairs,'preserved':preserved,'physics':'Native Blender Cloth baked into absolute mesh shape samples; play body, prop and plume actions together. No callbacks or external cache required for playback.','author_review':'Pending review of the new joins and plume; original approval is not transferred to new work.','installed':False},indent=2));print('POLISHED CLOTH MASTER SAVED',flush=True)
