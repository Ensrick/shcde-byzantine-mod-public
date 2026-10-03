"""Complete footwork review with unchanged approved head-local plume tracks.

Rejected native bakes are not integrated or described as validated simulation.
"""
import bpy,sys,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1]
sys.path[:0]=[str(UNIT/'transition_cloth_r1'),str(UNIT/'finish_r1')]
from motion_common import ac
import preserve,finish_common
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((HERE/'motion_receipt.json').read_text());assert sha(bpy.data.filepath)==r['candidate_sha256']
before=preserve.manifest();pairs=dict(r['pairs'])
for label in r['changed_actions']:
    pairs[label]={**pairs[label],'plume_status':'Approved source head-local animation retained for footwork review. New translational-inertia response NOT certified.'}
bpy.context.scene['FS_Firing_RightFirst_Pairs_R3']=json.dumps(pairs)
text=bpy.data.texts.new('FS_Select_Firing_RightFirst_R3.py')
text.write('''# Change the clip name then run to select all three synchronized tracks.
clip="rest_to_aim"
import bpy,json
scene=bpy.context.scene;pair=json.loads(scene["FS_Firing_RightFirst_Pairs_R3"])[clip]
owners=[bpy.data.objects["Shared_Humanoid_CC0_Rig"],bpy.data.objects["Sol_Hand_Siphon"],bpy.data.objects["IB_Helmet10_plume"].data.shape_keys]
for owner,key in zip(owners,("body","prop","plume")):
    ad=owner.animation_data_create()
    for track in ad.nla_tracks:track.mute=True
    action=bpy.data.actions[pair[key]];ad.action=action;ad.action_slot=action.slots[0]
for obj in bpy.data.objects:
    if obj.name.startswith(("FS_Finish_Death_","FS_Death_","Fire_Siphoner_Death_")):obj.hide_render=obj.hide_viewport=True
owners[1].hide_render=owners[1].hide_viewport=False
scene.render.fps=round(pair["fps"]);scene.render.fps_base=scene.render.fps/pair["fps"]
scene.frame_start=1;scene.frame_end=pair["range"][1];scene.frame_set(1)
''')
finish_common.pose({'pairs':pairs},'rest',1);preserved=preserve.check(before)
path=HERE/'fire_siphoner_firing_r3.blend';bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
out={**r,'motion_source':r['candidate'],'motion_source_sha256':r['candidate_sha256'],'candidate':str(path),'candidate_sha256':sha(path),'pairs':pairs,'preserved':preserved,
    'shape_preserved':{'added_shapes':0,'original_shapes_unchanged':True},
    'native_physics_status':'Rejected new bakes are not integrated. Approved source head-local plume movement retained for complete footwork review; changed translation inertia is not rebaked.',
    'plume_limits':'No fresh-simulation certification. Actual source plume/changed arm and device clearance checked separately.',
    'scope':'Complete right-back-first entry/recovery review, matched body/prop/source-plume. All static aim poses and +/-18-degree pitch unchanged.',
    'author_review':'pending','installed':False}
(HERE/'receipt.json').write_text(json.dumps(out,indent=2)+'\n');print('FOOTWORK REVIEW SAVED',sha(path),flush=True)
