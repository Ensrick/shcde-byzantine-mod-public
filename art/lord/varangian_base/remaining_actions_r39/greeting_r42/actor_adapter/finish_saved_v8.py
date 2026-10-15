"""Read-only completion of the preserved R42 saved diagnostic, without reauthoring.

Only the intentionally hidden bone-child Mace's derived matrix_local cache is
outside serialized equality. Its actual basis, parent/inverse, mesh and every
other signature/structure field remain exact. No Blender file is saved here.
"""
from pathlib import Path
import hashlib
import importlib.util
import json
import sys
import time
import bpy

OWN=Path(__file__).resolve().parent
INPUT_PATH=Path('D:/CodexArtWork/Lord_Greeting_R42/actor_v8_verify_preparation/VERIFY_INPUTS.json')
INPUT_SHA='6fe8e31cc6e905ce1bcae8ee00da5e924a2c7a3f4c82e42388dd606144c1e152'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
def write(p,x):Path(p).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def compare_saved_signature(expected,actual,hidden,structure,expected_structure):
    """One explicit derived-cache normalization; all authored data stay exact."""
    assert hidden==(True,True,True),'Mace must remain hidden by every source flag'
    assert structure==expected_structure,'Actual saved rest/native/attachment structures changed'
    for field in ('parent','parent_type','parent_bone','inverse','basis','material_slots'):
        assert structure['bindings']['Lord_Mace'][field]==expected_structure['bindings']['Lord_Mace'][field]
    assert actual['meshes']['Lord_Mace']==expected['meshes']['Lord_Mace']
    normalized=json.loads(json.dumps(actual,allow_nan=False))
    observed=normalized['bindings']['Lord_Mace']['local']
    normalized['bindings']['Lord_Mace']['local']=expected['bindings']['Lord_Mace']['local']
    assert normalized==expected,'A field outside the hidden Mace derived local cache changed'
    return observed


def main():
    started=time.monotonic();out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)
    assert sha(INPUT_PATH)==INPUT_SHA;inputs=read(INPUT_PATH)
    assert inputs['schema']=='lord_r42_saved_diagnostic_verification_inputs/1'
    assert all(sha(p)==h for p,h in inputs['inputs'].items())
    candidate=Path(inputs['candidate']['path']);candidate_sha=inputs['candidate']['sha256']
    assert Path(bpy.data.filepath).resolve()==candidate.resolve() and sha(candidate)==candidate_sha
    source=Path(inputs['source']['path']);source_sha=inputs['source']['sha256']
    assert source_sha=='03bb307c939d519e7c86ad53e0ffaeddaca6e5599d6db91d7cffb4a5997b2dad' and sha(source)==source_sha
    producer=Path(inputs['producer']);dispatch=Path(inputs['producer_dispatch'])
    failed=read(dispatch/'COMPLETED.json')
    assert failed['status']=='FAILED_PRESERVED' and failed['exit_code']==1
    assert failed['source_unchanged'] and failed['source_dependencies_unchanged']
    assert failed['freeze_sha256']==sha(dispatch/'FREEZE.json')
    freeze=read(dispatch/'FREEZE.json')
    assert freeze['script_sha256']=='ba64ed6b9023b353f50465d3cd8f1876f57e6523e92ff80b50293857fb1678df'
    assert freeze['scene_sha256']==source_sha and Path(freeze['output']).resolve()==producer.resolve()
    builder_path=OWN/'build_v7_keys_diagnostic.py';assert sha(builder_path)==freeze['script_sha256']
    spec=importlib.util.spec_from_file_location('r42_preserved_builder_v7',builder_path)
    b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
    scene=bpy.context.scene;scene.frame_set(0);bpy.context.view_layer.update()
    assert (scene.frame_start,scene.frame_end,scene.render.fps,scene.render.fps_base)==(0,432,60,1.)
    profile=read(producer/'HAND_PROFILE.json');expected=read(producer/'BEFORE_SAVE_SIGNATURE.json')
    expected_structure=read(producer/'STRUCTURE_AFTER.json');structure=b.structures()
    b.protected_equal(read(producer/'STRUCTURE_BEFORE.json'),structure,profile)
    actual=b.canon(b.signature());mace=bpy.data.objects['Lord_Mace']
    hidden=(bool(mace.hide_render),bool(mace.hide_viewport),bool(mace.hide_get()))
    observed=compare_saved_signature(expected,actual,hidden,structure,expected_structure)
    active=b.active_actions();assert active==read(producer/'ACTIVE_ACTIONS_BEFORE.json')==read(producer/'ACTIVE_ACTIONS_AFTER.json')
    actual_pose={rig.name:b.native_pose_channels(rig) for rig in bpy.data.objects if rig.type=='ARMATURE'}
    assert actual_pose==read(producer/'BEFORE_SAVE_POSE_RNA.json')==read(producer/'AFTER_REOPEN_POSE_RNA.json')
    original_difference=read(producer/'SAVE_COMPARISON.json')
    assert original_difference['active_actions_equal'] and not original_difference['active_action_differences'] and not original_difference['native_pose_differences']
    assert len(original_difference['signature_differences'])==12
    assert all(row['path'].startswith('/bindings/Lord_Mace/local/') for row in original_difference['signature_differences'])
    assert sha(producer/'NEW_KEYS_BEFORE_SAVE.npz')==sha(producer/'NEW_KEYS_AFTER_REOPEN.npz')
    write(out/'SAVED_SIGNATURE_ACTUAL.json',actual)
    write(out/'HIDDEN_MACE_CACHE.json',dict(status='NOT CHECKED FOR SERIALIZED EQUALITY: hidden bone-child derived matrix_local cache only',
        reason='Mace is intentionally hidden throughout this unarmed greeting. Actual authored basis, parent/inverse, raw mesh and all saved structures are exact; every other signature field remains exact.',
        expected_local=expected['bindings']['Lord_Mace']['local'],actual_local=observed,
        original_twelve_differences=original_difference['signature_differences'],
        actual_differences=b.structure_differences(expected,actual),matrix_basis_checked_exact=True,parent_inverse_checked_exact=True))
    retention=read(producer/'ACTION_RETENTION.json')
    for name,row in retention['actions'].items():
        assert name in bpy.data.actions and bool(bpy.data.actions[name].use_fake_user)==row['expected_fake_user']
    arms=bpy.data.objects[b.ARMS];raw=bpy.data.objects[b.RAW]
    reset=b.read('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json')
    clavicles=json.loads(arms['R28_CLAVICLE_PROFILE'])
    review_frames=[0,51,108,150,240,402,432];saved_frames=review_frames+[433,462,552]
    for frame in saved_frames:
        scene.frame_set(frame);bpy.context.view_layer.update()
        b.guard_source_arm_with_hands(arms,raw,reset,profile,frame);b.check_clavicles(arms,clavicles)
        assert (mace.hide_render,mace.hide_viewport,mace.hide_get())==(True,True,True)
    scene.frame_set(0);bpy.context.view_layer.update()
    assert b.structures()==expected_structure and b.active_actions()==active
    compare_saved_signature(expected,b.canon(b.signature()),hidden,b.structures(),expected_structure)
    visible=sorted(o.name for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and not o.hide_viewport and not o.hide_get())
    assert len(visible)==40 and 'Lord_Mace' not in visible
    rows=read(producer/'FIT_ROWS.json');assert len(rows)==433 and [r['frame'] for r in rows]==list(range(433))
    physical=read(producer/'PHYSICAL_SAMPLES.json');assert physical['actual_phase_count']==7 and not physical['complete_contact_clearance']
    verification=dict(schema='lord_r42_saved_diagnostic_verification/1',status='PASS_GUARDED_DIAGNOSTIC; AUTHOR_AND_BODY_CONTACT_REVIEW_PENDING',
        candidate=inputs['candidate'],source=inputs['source'],native_save_performed=False,saved_scene_changed=False,
        preserved_failed_producer=failed,prekey_native_guard_frames_inherited_from_producer=433,
        saved_reopen_native_hand_arm_guard_frames=saved_frames,full_half_frame_contact_audit=False,
        exact_authored_saved_structures=True,exact_all_other_signature_fields=True,
        exact_action_assignments_and_pose_rna=True,exact_two_new_key_handle_type_arrays=True,
        hidden_derived_cache=dict(path=str(out/'HIDDEN_MACE_CACHE.json'),sha256=sha(out/'HIDDEN_MACE_CACHE.json')),
        input_manifest=dict(path=str(INPUT_PATH),sha256=INPUT_SHA),elapsed_seconds=time.monotonic()-started)
    write(out/'VERIFICATION.json',verification)
    old_artifacts=('BUILD_INPUTS.json','NATIVE_ARM_MODEL.json','PALM_NORMALS.json','FIT_ROWS.json','ACTION_RETENTION.json',
        'FIT_CHECKPOINT.json','SOURCE_RNA_CHANNELS.json','REPLAY_SOURCE_PARITY.json','STRUCTURE_RESTORE_COMPARISON.json','STRUCTURE_COMPARISON.json')
    artifacts={name:dict(path=str(producer/name),sha256=sha(producer/name)) for name in old_artifacts}
    artifacts['VERIFICATION.json']=dict(path=str(out/'VERIFICATION.json'),sha256=sha(out/'VERIFICATION.json'))
    report=dict(schema='lord_r42_unarmed_greeting_actor/1',status='UNACCEPTED_DIAGNOSTIC; BODY_CONTACT_AND_AUTHOR_REVIEW_PENDING',
        source=inputs['source'],candidate=inputs['candidate'],clock=dict(frame_start=0,frame_end=432,fps=60,fps_base=1),
        active_actions=active,visible_meshes=visible,mace_hidden=True,saved_reopen=True,full_static_preservation=True,
        hand_profile=dict(path=str(producer/'HAND_PROFILE.json'),sha256=sha(producer/'HAND_PROFILE.json')),
        macro_plan=dict(path=str(OWN.parent/'macro_plan.json'),sha256=sha(OWN.parent/'macro_plan.json')),
        fit_summary=dict(integer_frames=433,max_wrist_error_mm=max(r['actual'][s]['wrist_error_mm'] for r in rows for s in ('l','r')),
            max_signed_normal_error_deg=max(r['actual'][s]['palm_normal_error_deg'] for r in rows for s in ('l','r')),
            max_control_step_deg=max(r['max_control_step_deg'] for r in rows),original_native_limits_preserved=True,
            prekey_native_hand_arm_guard_frames=433,saved_reopen_native_hand_arm_guard_frames=saved_frames),
        physical_contact_coverage=dict(path=str(producer/'PHYSICAL_SAMPLES.json'),sha256=sha(producer/'PHYSICAL_SAMPLES.json'),sampled_frames=review_frames,complete_clearance=False),
        artifacts=artifacts,source_motion=dict(author='Quaternius',clip='Idle_Talking_Loop',license='CC0',source_range=[0,88],source_fps=30,
            review_range=[0,432],retimed_full_body=True,body_arm_fine_amplitude=.3,source_reference_open_frame=0),
        saved_verification=artifacts['VERIFICATION.json'],review_frames=review_frames,author_approved=False,cloth_ready=False,export_ready=False,installed=False,
        limitations='Unaccepted complete body draft, verified from the existing saved candidate without saving it again. Only the invisible Mace derived local cache is not compared. Sampled physical candidates remain uncleared; no full half-frame/continuous/containment proof, fresh cape, author acceptance or game timing.')
    report['authorities']=dict(inputs['inputs']);report['authorities'][str(INPUT_PATH.resolve())]=INPUT_SHA
    report['authorities'][str(Path(__file__).resolve())]=sha(__file__)
    for name in ('SAVED_SIGNATURE_ACTUAL.json','HIDDEN_MACE_CACHE.json','VERIFICATION.json'):
        report['authorities'][str((out/name).resolve())]=sha(out/name)
    assert all(sha(p)==h for p,h in inputs['inputs'].items()) and sha(INPUT_PATH)==INPUT_SHA and sha(candidate)==candidate_sha
    write(out/'ACTOR.json',report)
    print(json.dumps(dict(actor=str(out/'ACTOR.json'),actor_sha256=sha(out/'ACTOR.json'),candidate_sha256=candidate_sha,
        native_save_performed=False,fit_summary=report['fit_summary'])),flush=True)


if __name__=='__main__':main()
