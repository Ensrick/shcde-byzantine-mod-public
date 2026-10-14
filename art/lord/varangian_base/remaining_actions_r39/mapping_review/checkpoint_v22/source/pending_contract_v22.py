"""Verify private-stage lineage only. Never makes an actor eligible for review."""
from pathlib import Path
import hashlib,json

STATUS='PENDING-AUDIT private staged artifact only'
BODY='Shared_Humanoid_CC0_Rig'
ARMS='Lord_R26_Original_Quaternius_Arm_Rig'
MACE='Lord_Mace'
DECLARED={BODY:'Lord_R39_Overhead_UNACCEPTED_Body_60Hz',
          ARMS:'Lord_R39_Overhead_UNACCEPTED_Neutral_Wrist_Arms_60Hz',
          MACE:'Lord_R39_Overhead_UNACCEPTED_Source_Axial_Slide_60Hz'}
REQUIRED_REFS=('PREKEY_REFERENCE.json','ORIGINAL_STATIC_SIGNATURE.json',
    'ORIGINAL_ARM_BASES_REST_CONSTRAINTS.json','ORIGINAL_NATIVE_MACE_STACK.json',
    'NATIVE_CHANGED_FINGER_NEGATIVE.json','ORIGINAL_SOURCE_CONTEXT_V22.json','PENDING_FRAME0_PROOF.json')

def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))

def require(value,message):
    if not value:raise RuntimeError(message)

def validate_pending(out,source_sha,plan_sha,recipe_sha,freeze_sha):
    out=Path(out).resolve();value=read(out/'PENDING.json')
    require(value.get('schema')=='lord_overhead_pending_stage/1' and value.get('status')==STATUS,'Wrong pending schema/status')
    require(all(value.get(key) is False for key in ('review_eligible','promotion_eligible','saved_reopen_complete181','movie_ready')),'Private stage falsely claims review/audit/movie eligibility')
    require(not (out/'RESULT.json').exists(),'Pending producer must not publish REVIEW/RESULT')
    require(value.get('source_sha256')==source_sha and value.get('plan_sha256')==plan_sha and
        value.get('recipe_sha256')==recipe_sha and value.get('native_freeze_sha256')==freeze_sha,'Wrong pending source/plan/producer/freeze')
    candidate=out/'Lord_R39_Overhead_PENDING_AUDIT.blend'
    require(Path(value['candidate']).resolve()==candidate and sha(candidate)==value['candidate_sha256'],'Wrong/missing/changed private staged scene')
    require(value.get('complete_keys') is True and value.get('authoritative_prekey_samples')==181 and
        value.get('saved_frame')==240 and value.get('range')==[240,420] and value.get('fps')==60 and value.get('fps_base')==1,'Incomplete keys/prekey or wrong saved timing')
    require(value.get('original_action_count')==188 and value.get('current_action_count')==191 and
        value.get('original_actions_preserved') is True and value.get('declared_actions')==DECLARED,'Wrong protected/new action inventory')
    require(set(value['active_context'])==set(DECLARED),'Missing active action/slot context')
    for name,action in DECLARED.items():
        context=value['active_context'][name]
        require(context.get('animation_data_present') is True and context.get('action')==action and
            bool(context.get('action_slot')),'Wrong actual active action/slot '+name)
    require(value['active_context'][BODY]['action_slot']==value['source_body_action_slot'],'Wrong body source action slot')
    body=value['key_coverage'][BODY]
    require(isinstance(body['channels'],int) and body['channels']>0 and body['channels']==body['source_channels'] and
        all(isinstance(body.get(key),str) and len(body[key])==64 for key in ('source_curve_signature_sha256','actual_curve_signature_sha256')),'Missing complete source body channel signature')
    controls=value['native_control_channels']
    require(len(controls)==len({(entry['path'],entry['index']) for entry in controls})==12,'Incomplete native controller declaration')
    for name,count in ((ARMS,12),(MACE,3)):
        coverage=value['key_coverage'][name];entries=coverage['entries']
        require(coverage['channels']==len(entries)==count and coverage['keys_per_channel']==181,'Incomplete staged channel coverage '+name)
        require(len({(entry['path'],entry['index']) for entry in entries})==count and
            all(entry['keys']==181 and entry['first']==240 and entry['last']==420 and entry['interpolation']=='LINEAR' for entry in entries),'Incomplete/duplicate staged keys '+name)
        if name==MACE:require({(entry['path'],entry['index']) for entry in entries}=={('location',i) for i in range(3)},'Non-location mace channels')
        else:require({(entry['path'],entry['index']) for entry in entries}=={(entry['path'],entry['index']) for entry in controls} and
            all(entry['path'].startswith('pose.bones[') and entry['path'].endswith('.rotation_euler') for entry in entries),'Non-controller arm channels')
    for name in REQUIRED_REFS:
        entry=value['refs'][name]
        require(Path(entry['path']).resolve()==out/name and sha(out/name)==entry['sha256'],'Changed/misbound pending evidence '+name)
    require(Path(value['original_source_context']).resolve()==out/'ORIGINAL_SOURCE_CONTEXT_V22.json' and
        value['original_source_context_sha256']==value['refs']['ORIGINAL_SOURCE_CONTEXT_V22.json']['sha256'],'Wrong original context binding')
    source=read(out/'ORIGINAL_SOURCE_CONTEXT_V22.json')
    require(source['source_sha256']==source_sha and source['frame']==240 and len(set(source['original_actions']))==188,'Wrong original source context')
    require(source['object_animation_context'][ARMS]['action'] is None and source['object_animation_context'][MACE]['action'] is None,'Source arm/mace already animated')
    require(all(name in source for name in ('object_bindings','allrig_constraint_seals','allrig_rest_seals','allrig_pose_modes_locks')),'Missing protected original binding/rig context')
    frame0=read(out/'PENDING_FRAME0_PROOF.json')
    require(frame0['source_sha256']==source_sha and frame0['plan_sha256']==plan_sha and
        frame0['row']['frame']==240 and frame0['row']['source_phase']==0 and frame0['row'].get('keyed_actual_geometry_identity'),'Missing exact current keyed entry proof')
    require(frame0['matrices']['frame']==240 and frame0['matrices']['source_phase']==0,'Wrong keyed entry matrix proof')
    return dict(status=STATUS,receipt=str(out/'PENDING.json'),receipt_sha256=sha(out/'PENDING.json'),
        candidate=str(candidate),candidate_sha256=value['candidate_sha256'],review_eligible=False,
        saved_reopen_complete181=False,movie_ready=False,
        limitation='Receipt/hash/key coverage checked only; no independent saved reopening, physical action or process success inferred.')
