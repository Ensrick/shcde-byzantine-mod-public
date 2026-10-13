"""Carry the same rider-only correction into the separate rare horse idle."""
from pathlib import Path
import bpy, sys, json, numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent; R=H.parents[3]; W=H/'_work'
sys.path.insert(0,str(H.parent/'relaxed_idle_r109')); import native as n
sys.path.insert(0,str(R/'art/cataphract/candidates/right_arm_guard_r1')); import safe_pose
source=n.read(H.parent/'relaxed_idle_r109/head_shake_scene_receipt.json')
p=R/source['scene']; assert n.sha(p)==source['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p)); s=bpy.context.scene; n.retain()
s.frame_set(0); bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']; horse=bpy.data.objects['AnimalArmature']
cape=bpy.data.objects['R109_Current_Idle_Cloth']; plume=bpy.data.objects['R109_Current_Idle_Plume']
helmet=bpy.data.objects['R97_Cataphract_Helmet']; names=list(np.load(W/'source_head_turn.npz')['names'])
data=np.load(W/'source_head_turn.npz'); expected=np.load(W/'expected.npz')
assets=n.protected(); states={o.name:n.c.state(o) for o in s.objects}; hashes=[]
maxima={k:0.0 for k in ['bases','worlds','chests','heads','cape','plume']}
for f in range(145):
    s.frame_set(f); bpy.context.view_layer.update()
    samples={'bases':np.array([np.array(rig.pose.bones[x].matrix_basis) for x in names]),
             'worlds':np.array(rig.matrix_world),
             'chests':np.array(rig.matrix_world@rig.pose.bones['spine_03'].matrix),
             'heads':np.array(helmet.matrix_world),'cape':n.raw(cape),'plume':n.raw(plume)}
    for key,value in samples.items():
        error=float(np.max(np.abs(value-data[key][f]))); maxima[key]=max(maxima[key],error)
        assert error<3e-6,('Rare source differs from shared original rider',f,key,error)
    hashes.append(n.c.rig_hash(horse))
(W/'rare_source_protected.json').write_text(json.dumps({'source':source,'assets':assets,
    'states':states,'horse_rig_hashes':hashes},indent=2)+'\n',encoding='utf8')
original=rig.animation_data.action; rig.animation_data.action=original.copy()
rig.animation_data.action.name='R110_Coordinated_Rider_Rest_Gain3'
setup=json.loads(rig['cataphract_arm_guard_setup']); axial=['spine_01','spine_02','spine_03']
for f in range(145):
    s.frame_set(f)
    # Restore every original local pose before applying the measured three-bone
    # change. Horse action, rider seat and limb/finger bases are untouched.
    for i,name in enumerate(names): rig.pose.bones[name].matrix_basis=Matrix(data['bases'][f,i])
    for name in axial:
        pb=rig.pose.bones[name]; pb.matrix_basis=Matrix(expected['bases'][f,names.index(name)])
    bpy.context.view_layer.update(); safe_pose.require_safe(rig,setup)
    assert n.c.rig_hash(horse)==hashes[f]
    assert np.max(np.abs(np.array(helmet.matrix_world)-expected['heads'][f]))<3e-6
    for name in axial:
        pb=rig.pose.bones[name]
        pb.keyframe_insert('rotation_quaternion' if pb.rotation_mode=='QUATERNION' else 'rotation_euler',frame=f)
for fc in rig.animation_data.action.fcurves:
    if any(fc.data_path.startswith('pose.bones["'+x+'"]') for x in axial):
        for k in fc.keyframe_points: k.interpolation='LINEAR'
pattern=np.array([list(v.co) for v in cape.data.shape_keys.key_blocks['Tailored_flat_rest_pattern'].data])
for old,buffer,label in [(cape,expected['cape'],'Cloth'),(plume,expected['plume'],'Plume')]:
    ob=old.copy(); ob.data=old.data.copy(); ob.name='R110_Coupled_Rest_'+label; s.collection.objects.link(ob)
    old.hide_render=True; ob.animation_data_clear(); ob.parent=None; ob.matrix_world=Matrix.Identity(4)
    n.keys(ob,buffer,list(range(145)),'R110_Coupled_Rest_')
    ob.data.vertices.foreach_set('co',buffer[0].astype(np.float32).ravel()); ob.data.update()
    if label=='Cloth':
        key=ob.shape_key_add(name='Tailored_flat_rest_pattern'); key.data.foreach_set('co',pattern.astype(np.float32).ravel()); key.value=0
        for m in ob.modifiers:
            if m.type=='CLOTH': m.show_viewport=m.show_render=False; m.settings.rest_shape_key=key
    for fc in ob.data.shape_keys.animation_data.action.fcurves: fc.modifiers.new('CYCLES')
actual=n.protected()
for key,values in assets.items(): assert all(actual[key].get(k)==v for k,v in values.items()),key
s.frame_start=0; s.frame_end=143; s.render.fps=40; s.frame_set(0); bpy.context.view_layer.update(); n.retain()
bpy.context.preferences.filepaths.save_version=0
dest=W/'Cataphract_Rider_Rare_Rest_R110A.blend'; assert not dest.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
(H/'rare_scene_receipt.json').write_text(json.dumps({'source':source['scene'],
    'source_sha256':source['scene_sha256'],'scene':dest.relative_to(R).as_posix(),
    'scene_sha256':n.sha(dest),'axial_gain':3.0,'changed_bones':axial,'period_frames':144,'fps':40,
    'original_rare_horse_timing_preserved':True,'shared_source_rider_max_errors':maxima,
    'shared_rider_expected_input_sha256':n.sha(W/'expected.npz'),
    'status':'PROPOSED; saved complete action checks and native review required.'},indent=2)+'\n',encoding='utf8')
print('## R110 separate rare horse idle preserves native horse and shared corrected rider',flush=True)
