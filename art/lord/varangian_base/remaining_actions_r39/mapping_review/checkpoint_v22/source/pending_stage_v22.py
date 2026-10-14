"""Atomic private staging contract; never a review/actor acceptance receipt."""
from pathlib import Path
import hashlib,json,os
import bpy

def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def atomic(path,value):
    temporary=path.with_name(path.name+'.pending')
    with temporary.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n');stream.flush();os.fsync(stream.fileno())
    os.replace(temporary,path)

def serial(value):
    if isinstance(value,dict):return {key:serial(item) for key,item in value.items()}
    if isinstance(value,(list,tuple)):return [serial(item) for item in value]
    if hasattr(value,'tolist'):return serial(value.tolist())
    return value

def action_context(ob,allow_empty=False):
    data=ob.animation_data
    if data is None:
        assert allow_empty
        return dict(animation_data_present=False,action=None,action_slot=None,nla=[])
    assert allow_empty or data.action is not None
    slot=data.action_slot
    return dict(animation_data_present=True,action=data.action.name if data.action else None,action_slot=slot.identifier if slot else None,
        action_slot_handle=data.action_slot_handle,action_blend_type=data.action_blend_type,
        action_extrapolation=data.action_extrapolation,action_influence=data.action_influence,use_nla=data.use_nla,
        nla=[dict(name=track.name,mute=track.mute,is_solo=track.is_solo,
                  strips=[dict(name=strip.name,type=strip.type,action=strip.action.name if strip.action else None,
                     frame_start=strip.frame_start,frame_end=strip.frame_end,action_frame_start=strip.action_frame_start,
                     action_frame_end=strip.action_frame_end,blend_type=strip.blend_type,influence=strip.influence,
                     use_animated_influence=strip.use_animated_influence,use_animated_time=strip.use_animated_time)
                     for strip in track.strips]) for track in data.nla_tracks])

def capture_source(out,source_sha,source_bindings,constraint_seals,rest_seals):
    """Capture actual original context before adding/replacing any action."""
    scene=bpy.context.scene
    assert scene.frame_current==240 and scene.frame_subframe==0
    contexts={ob.name:action_context(ob,allow_empty=True) for ob in bpy.data.objects}
    pose_modes_locks={ob.name:{bone.name:dict(rotation_mode=bone.rotation_mode,
        lock_location=list(bone.lock_location),lock_rotation=list(bone.lock_rotation),
        lock_rotation_w=bone.lock_rotation_w,lock_rotations_4d=bone.lock_rotations_4d,
        lock_scale=list(bone.lock_scale)) for bone in ob.pose.bones}
        for ob in bpy.data.objects if ob.type=='ARMATURE'}
    value=dict(status='Actual protected original frame240 context; no action edits yet',
        source_sha256=source_sha,frame=240,original_actions=sorted(action.name for action in bpy.data.actions),
        scene_context=dict(fps=scene.render.fps,fps_base=scene.render.fps_base,
            frame_map_old=scene.render.frame_map_old,frame_map_new=scene.render.frame_map_new,
            gravity=list(scene.gravity),use_gravity=scene.use_gravity,
            units=dict(system=scene.unit_settings.system,scale_length=scene.unit_settings.scale_length),
            world=dict(name=scene.world.name,library=scene.world.library.filepath if scene.world.library else None) if scene.world else None),
        object_animation_context=contexts,object_bindings=serial(source_bindings),
        allrig_constraint_seals=serial(constraint_seals),allrig_rest_seals=rest_seals,
        allrig_pose_modes_locks=pose_modes_locks,
        limitations='This context is source provenance, not an overhead pose or saved-action audit.')
    assert len(value['original_actions'])==188
    atomic(out/'ORIGINAL_SOURCE_CONTEXT_V22.json',value)
    return value

def publish(out,body,rig,mace,before,required,curve_list,curve_signature,params,source_sha,plan_sha,recipe,freeze,frame0):
    """Called after the original full key/static guards and exact frame0 guard."""
    objects=(body,rig,mace)
    declared={body.name:'Lord_R39_Overhead_UNACCEPTED_Body_60Hz',
              rig.name:'Lord_R39_Overhead_UNACCEPTED_Neutral_Wrist_Arms_60Hz',
              mace.name:'Lord_R39_Overhead_UNACCEPTED_Source_Axial_Slide_60Hz'}
    contexts={ob.name:action_context(ob) for ob in objects}
    assert all(contexts[name]['action']==name2 for name,name2 in declared.items())
    assert contexts[body.name]['action_slot']==required['slot']
    original=set(before['actions']);current={action.name for action in bpy.data.actions}
    assert len(original)==188 and len(current)==191 and current-original==set(declared.values())
    coverage={}
    for ob,expected in ((rig,len(params)),(mace,3)):
        channels=curve_list(ob.animation_data.action);assert len(channels)==expected
        expected_channels={('location',index) for index in range(3)} if ob==mace else {
            ('pose.bones["'+name+'"].rotation_euler',index) for name,index in params}
        assert {(channel.data_path,channel.array_index) for channel in channels}==expected_channels
        entries=[]
        for channel in channels:
            keys=list(channel.keyframe_points)
            assert len(keys)==181 and all(key.co.x==240+i and key.interpolation=='LINEAR' for i,key in enumerate(keys))
            assert channel.data_path=='location' if ob==mace else channel.data_path.startswith('pose.bones[') and channel.data_path.endswith('.rotation_euler')
            entries.append(dict(path=channel.data_path,index=channel.array_index,keys=181,first=240,last=420,interpolation='LINEAR'))
        coverage[ob.name]=dict(channels=len(channels),keys_per_channel=181,entries=entries)
    assert len(curve_list(body.animation_data.action))==len(required['curves'])
    coverage[body.name]=dict(channels=len(required['curves']),source_channels=len(required['curves']),
        source_curve_signature_sha256=hashlib.sha256(json.dumps(required['curves'],sort_keys=True).encode()).hexdigest(),
        actual_curve_signature_sha256=hashlib.sha256(json.dumps(curve_signature(body.animation_data.action),sort_keys=True).encode()).hexdigest(),
        timing='Original full source keys/handles preserved by tuple-first240+2*source_time; full181 saved pose proof still required')
    scene=bpy.context.scene;assert scene.frame_current==240 and scene.frame_subframe==0 and scene.render.fps==60 and scene.render.fps_base==1
    refs={}
    for name in ('PREKEY_REFERENCE.json','ORIGINAL_STATIC_SIGNATURE.json','ORIGINAL_ARM_BASES_REST_CONSTRAINTS.json','ORIGINAL_NATIVE_MACE_STACK.json','NATIVE_CHANGED_FINGER_NEGATIVE.json','ORIGINAL_SOURCE_CONTEXT_V22.json'):
        refs[name]=dict(path=str(out/name),sha256=sha(out/name))
    source_context=json.loads((out/'ORIGINAL_SOURCE_CONTEXT_V22.json').read_text(encoding='utf-8'))
    assert source_context['source_sha256']==source_sha and source_context['frame']==240
    assert set(source_context['original_actions'])==original
    assert source_context['object_animation_context'][rig.name]['action'] is None
    assert source_context['object_animation_context'][mace.name]['action'] is None
    atomic(out/'PENDING_FRAME0_PROOF.json',dict(status='One actual keyed phase proof only; not whole saved action',source_sha256=source_sha,plan_sha256=plan_sha,**frame0))
    refs['PENDING_FRAME0_PROOF.json']=dict(path=str(out/'PENDING_FRAME0_PROOF.json'),sha256=sha(out/'PENDING_FRAME0_PROOF.json'))
    candidate=out/'Lord_R39_Overhead_PENDING_AUDIT.blend'
    assert not candidate.exists();bpy.context.preferences.filepaths.save_version=0
    result=bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True);assert 'FINISHED' in result and candidate.is_file()
    value=dict(schema='lord_overhead_pending_stage/1',status='PENDING-AUDIT private staged artifact only',
        review_eligible=False,promotion_eligible=False,saved_reopen_complete181=False,movie_ready=False,
        candidate=str(candidate),candidate_sha256=sha(candidate),source_sha256=source_sha,plan_sha256=plan_sha,
        recipe_sha256=sha(recipe),native_freeze_sha256=sha(freeze),complete_keys=True,key_coverage=coverage,
        native_control_channels=[dict(path='pose.bones["'+name+'"].rotation_euler',index=index) for name,index in params],
        original_action_count=188,current_action_count=191,original_actions_preserved=True,declared_actions=declared,active_context=contexts,
        original_source_context=str(out/'ORIGINAL_SOURCE_CONTEXT_V22.json'),original_source_context_sha256=refs['ORIGINAL_SOURCE_CONTEXT_V22.json']['sha256'],
        source_body_action=required['action'],source_body_action_slot=required['slot'],saved_frame=240,range=[240,420],fps=60,fps_base=1,
        authoritative_prekey_samples=181,refs=refs,
        completed_pre_save_guards=['Exact original source/model/materials/original188actions inventory',
            'Original allrig rest/constraints and object bindings', 'Exact native carrying entry/recovery controls',
            'Full181 keys on12 native arm controls and3 location-only mace channels',
            'Original raw source fists/neutral wrists/native limits and exact current frame0 geometry/pose'],
        limitations=['This is a recoverable untrusted private stage, not a completed/current/UNACCEPTED-review actor.',
            'Complete181 independently reopened actual geometry/pose/source/action/model/fist/wrist checks required before any review/movie.',
            'Original4e-6 evaluated precision and source-armor RED remain failed; no guard or human limit weakened.',
            'Original post-key181 checks still run after this save; a resource stop or later failure never establishes acceptance.',
            'No cloth/export/runtime/game/source-original save or author approval.'])
    atomic(out/'PENDING.json',value)
    print('OVERHEAD_PRIVATE_PENDING_STAGE',str(candidate),value['candidate_sha256'],flush=True)
    return value
