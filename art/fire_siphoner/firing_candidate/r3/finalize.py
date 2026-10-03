"""Append native motion-matched plume keys; preserve every existing shape."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1]
sys.path[:0]=[str(UNIT/'transition_cloth_r1'),str(UNIT/'finish_r1')]
from motion_common import ac
import preserve,finish_common
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((HERE/'motion_receipt.json').read_text());c=json.loads((HERE/'cloth_receipt.json').read_text())
assert sha(bpy.data.filepath)==r['candidate_sha256']==c['source_sha256'] and c['complete']
before=preserve.manifest();obj=bpy.data.objects['IB_Helmet10_plume'];keys=obj.data.shape_keys
def shape_fingerprints():
    return {key.name:hashlib.sha256(np.array([v.co[:] for v in key.data],dtype=np.float32).tobytes()).hexdigest() for key in keys.key_blocks}
old_shapes=shape_fingerprints();pairs=dict(r['pairs']);plume_actions={}
for label,clip in c['clips'].items():
    assert sha(clip['file'])==clip['sha256'];array=np.load(clip['file'])['display'];times=[]
    for i,co in enumerate(array):
        key=obj.shape_key_add(name=f'RightFirst R3 {label} {i:03d}',from_mix=False)
        key.data.foreach_set('co',co.astype(np.float32).ravel());key.interpolation='KEY_LINEAR';times.append(float(key.frame))
    pair=pairs[label];end=pair['range'][1]
    action=ac.write_keys('FS_RightFirst_Plume_'+label.title()+'_R3',keys,{('eval_time',0):[value for i,t in enumerate(times) for value in (1.+(end-1)*i/(len(times)-1),t)]})
    action.use_fake_user=True;plume_actions[label]=action.name
    pairs[label]={**pair,'plume':action.name,'native_samples':len(times),'plume_status':'New native simulation with bounded endpoint display fitting.'}
for alternate,info in c['head_identity'].items():
    pairs[alternate]={**pairs[alternate],'plume':plume_actions[info['same_as']],'plume_status':'Shares verified identical head motion; arm/weapon clearance sampled separately.'}
preserved=preserve.check(before);now=shape_fingerprints()
assert all(now.get(k)==v for k,v in old_shapes.items()),'Original plume shapes changed'
shape_preserved={'original_shapes':len(old_shapes),'added_shapes':len(now)-len(old_shapes),'all_original_coordinate_hashes_match':True}
bpy.context.scene['FS_Firing_RightFirst_Pairs_R3']=json.dumps(pairs)
text=bpy.data.texts.new('FS_Select_Firing_RightFirst_R3.py')
text.write('''# Set clip to rest_to_aim / rest_to_aim_low / rest_to_aim_high / rest_to_ready,
# or their reversed *_to_rest joins. This selects body, prop and plume together.
clip="rest_to_aim"
import bpy,json
scene=bpy.context.scene;pair=json.loads(scene["FS_Firing_RightFirst_Pairs_R3"])[clip]
owners=[bpy.data.objects["Shared_Humanoid_CC0_Rig"],bpy.data.objects["Sol_Hand_Siphon"],bpy.data.objects["IB_Helmet10_plume"].data.shape_keys]
for owner,key in zip(owners,("body","prop","plume")):
    ad=owner.animation_data_create()
    for track in ad.nla_tracks:track.mute=True
    action=bpy.data.actions[pair[key]];ad.action=action;ad.action_slot=action.slots[0]
for obj in bpy.data.objects:
    if obj.name.startswith(("FS_Finish_Death_","FS_Death_","Fire_Siphoner_Death_")):
        obj.hide_render=obj.hide_viewport=True
owners[1].hide_render=owners[1].hide_viewport=False
scene.render.fps=round(pair["fps"]);scene.render.fps_base=scene.render.fps/pair["fps"]
scene.frame_start=1;scene.frame_end=pair["range"][1];scene.frame_set(1)
''')
finish_common.pose({'pairs':pairs},'rest',1)
path=HERE/'fire_siphoner_firing_r3.blend';bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
out={**r,'motion_source':r['candidate'],'motion_source_sha256':r['candidate_sha256'],'candidate':str(path),'candidate_sha256':sha(path),'pairs':pairs,'preserved':preserved,'shape_preserved':shape_preserved,'cloth_receipt':str(HERE/'cloth_receipt.json'),
     'plume_limits':'Four new native forward-time cloth bakes; low/high verified identical head matrices; display join fitting explicitly measured.'}
(HERE/'receipt.json').write_text(json.dumps(out,indent=2)+'\n');print('FINAL RIGHT-FIRST SAVED',sha(path),flush=True)
