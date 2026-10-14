"""Full565 actual keyed critical QA of the exact saved provisional actor.

No donor import, refit, new keys, model changes or native save. Completion is a
separate final receipt; the provisional actor never claims this pass itself.
"""
from pathlib import Path
import ast,json,math,shutil,sys
import bpy,numpy as np
from mathutils import Matrix
OWN=Path(__file__).resolve().parent;sys.path.insert(0,str(OWN))
from common import *
import gear_kit as gk
from model_signature import signature
from guard import source_guard
from clavicle_guard import check_clavicles
from capture_contact_v7 import capture

def main():
    freeze=Path(sys.argv[-1]);freeze_sha=sha(freeze);spec=json.loads(freeze.read_text());verify(spec['sha256'])
    stage1_ref=spec['stage1_receipt'];assert sha(stage1_ref['path'])==stage1_ref['sha256'];p1=json.loads(Path(stage1_ref['path']).read_text());p1root=Path(stage1_ref['path']).parent
    assert p1['schema']=='lord_r43_provisional_greeting/1' and p1['status']=='PROVISIONAL_SAVED_REOPENED; FULL565_CRITICAL_CLOTH_MEDIA_AUTHOR_PENDING'
    assert p1['dense_samples']==283 and p1['source_fidelity_failures']==p1['dense_temporal_failures']==p1['actual_keyed_half_samples']==0 and p1['saved_reopen']
    assert p1['arm_adaptation']=='paired_carry_left_amplitude0' and p1['source']['sha256']=='dd831b45d6faffe68bd80f83342df0ca5d9cb3d6aa95a00931ed56cfd3005d06'
    verify(p1['authorities']);assert sha(p1['source']['path'])==p1['source']['sha256']
    resource_ref=spec['stage1_resource'];assert sha(resource_ref['path'])==resource_ref['sha256'];resource=json.loads(Path(resource_ref['path']).read_text());outcome=resource['native_outcome']
    assert resource['status']=='COMPLETE PROVISIONAL GREETING STAGE1; FULL565 CLOTH AND MEDIA PENDING' and resource['native_launches']==1 and outcome['exit_code']==0 and not outcome.get('termination') and not outcome.get('exception_cleanup_owned_child_stopped') and outcome['minimum_available_ram_gib_observed']>=2
    assert Path(resource['frozen_capture']).resolve()==Path(p1['native_freeze']['path']).resolve() and resource['frozen_capture_sha256']==p1['native_freeze']['sha256']
    completed=resource['completed_output'];assert Path(completed['path']).resolve()==Path(stage1_ref['path']).resolve() and completed['sha256']==stage1_ref['sha256'] and completed['candidate']==p1['candidate'] and completed['actual_keyed_half_samples']==0
    assert sha(p1['native_freeze']['path'])==p1['native_freeze']['sha256']
    stage1_freeze=json.loads(Path(p1['native_freeze']['path']).read_text());verify(stage1_freeze['sha256']);assert sha(OWN/'run_stage1.py')==stage1_freeze['runner_sha256']
    assert sha(bpy.data.filepath)==p1['candidate']['sha256'] and Path(bpy.data.filepath).resolve()==Path(p1['candidate']['path']).resolve()
    assert assignments()==p1['active_actions'];scene=bpy.context.scene;assert (scene.frame_start,scene.frame_end,scene.render.fps,scene.render.fps_base)==(0,282,60,1.)
    out=Path(spec['out']);out.mkdir(parents=True,exist_ok=False);(out/'source_provenance').mkdir()
    # Exact immutable copies retain original source/provisional provenance;
    # their embedded paths are not relabeled as a new source capture.
    for name in ('ORIGINAL_STATIC_SIGNATURE.json','CURRENT_SOURCE_PROOF.json','ORIGINAL_SOURCE_PRE_FIT.json','SAVED_READBACK.json','TEMPORAL_FAILURES.json','SOURCE_FIDELITY_FAILURES.json','source_provenance/SOURCE_PROVENANCE.json','source_provenance/SOURCE_PROVENANCE.npz'):
        shutil.copy2(p1root/name,out/name)
    source=json.loads((p1root/'ORIGINAL_SOURCE_PRE_FIT.json').read_text());protection=json.loads((p1root/'STATIC_PROTECTION.json').read_text());cal=json.loads((p1root/'SOURCE_CALIBRATION.json').read_text());entry=json.loads((p1root/'ENTRY_BASES.json').read_text())
    funcs=functions();body=bpy.data.objects[p1['names']['body']];arms=bpy.data.objects[p1['names']['arms']];rawarms=bpy.data.objects[p1['names']['raw']]
    reset=protection['reset'];profile=protection['clavicle_profile'];original_seals=protection['constraints'];rigs={name:bpy.data.objects[name] for name in original_seals}
    seals=funcs['seals'];req=funcs['req'];source_guard(arms,rawarms,reset);check_clavicles(arms,profile)
    assert all(seals(rig)==original_seals[name] for name,rig in rigs.items())
    write(out/'PAIRED_ENDPOINT_PROOF.json',endpoints(gk,entry,p1root/'source_provenance/SOURCE_PROVENANCE.json'))
    scene.frame_set(0);bpy.context.view_layer.update();critical=critical_class(p1root/'source_provenance/SOURCE_PROVENANCE.json')(gk,Matrix(cal['mace_source']),np.asarray(cal['shaft_point']),np.asarray(cal['shaft_axis']))
    critical_root=out/'critical_checks';critical_root.mkdir();right_mount=np.asarray(cal['right_mount']);mace=bpy.data.objects['Lord_Mace']
    feet0={s:np.asarray(body.matrix_world@body.pose.bones['foot_'+s].head).copy() for s in ('l','r')}
    digit_basis={p.name:np.asarray(p.matrix_basis).copy() for p in body.pose.bones if any(word in p.name for word in ('thumb_','index_','middle_','ring_','pinky_'))}
    half_quality=[];previous_native_quats={}
    node=next(n for n in ast.walk(ast.parse((LEGACY/'build_actor_v8.py').read_text())) if isinstance(n,ast.FunctionDef) and n.name=='after_observation')
    namespace=dict(globals(),**locals());exec(compile(ast.Module(body=[node],type_ignores=[]),str(LEGACY/'build_actor_v8.py'),'exec'),namespace);callback=namespace['after_observation']
    build_info=dict(source=p1['source']['path'],source_sha256=p1['source']['sha256'],recipe_sha256=sha(__file__),freeze_sha256=freeze_sha,
        provisional_actor=p1['candidate'],stage1_receipt=stage1_ref,stage1_resource=resource_ref,
        source_fidelity_failures=[],temporal_failures=[],native_pose_keys='Actual saved native owned LINEAR greeting channels; fresh full565 verification; no reused failed prefix',
        adaptation='paired carry, left gesture0; complete UAL1 Talking torso/head.7 retained')
    report=capture(out/'geometry',gk,build_info,source,[],keyed=True,extra_names=critical.names,expected_triangles=critical.triangles,after_durable_sample=callback)
    write(out/'KEYED_TEMPORAL_FAILURES.json',half_quality);assert not half_quality and report['frames']==report['durable_actual_rows']==565
    paths=sorted(critical_root.glob('phase_*.json'));assert [p.name for p in paths]==[f'phase_{i:03}.json' for i in range(565)]
    for i,path in enumerate(paths):
        row=json.loads(path.read_text());assert row['frame']==i/2 and not row['violations'] and row['original_palm_threshold']==.90
    write(out/'POINT_EXTRACTION_READBACK.json',critical.intersection_points.diagnostics)
    write(out/'PAIRED_ENDPOINT_PROOF.json',endpoints(gk,entry,p1root/'source_provenance/SOURCE_PROVENANCE.json'))
    scene.frame_set(0);bpy.context.view_layer.update();after=signature();expected=json.loads((p1root/'KEYED_STATIC_SIGNATURE.json').read_text());assert after==expected,'Saved provisional model/actions changed during565 QA'
    write(out/'KEYED_STATIC_SIGNATURE.json',after);assert assignments()==p1['active_actions']
    verify(spec['sha256']);verify(p1['authorities']);assert sha(freeze)==freeze_sha and sha(p1['candidate']['path'])==p1['candidate']['sha256'] and sha(p1['source']['path'])==p1['source']['sha256']
    authorities=dict(p1['authorities']);authorities.update({str(Path(stage1_ref['path']).resolve()):stage1_ref['sha256'],str(Path(resource_ref['path']).resolve()):resource_ref['sha256'],str(freeze.resolve()):freeze_sha})
    named=('ORIGINAL_STATIC_SIGNATURE.json','KEYED_STATIC_SIGNATURE.json','CURRENT_SOURCE_PROOF.json','ORIGINAL_SOURCE_PRE_FIT.json','PAIRED_ENDPOINT_PROOF.json','SAVED_READBACK.json','TEMPORAL_FAILURES.json','SOURCE_FIDELITY_FAILURES.json','KEYED_TEMPORAL_FAILURES.json','POINT_EXTRACTION_READBACK.json','source_provenance/SOURCE_PROVENANCE.json','source_provenance/SOURCE_PROVENANCE.npz','geometry/CAPTURE.json')
    for path in [out/name for name in named]+paths:authorities[str(path.resolve())]=sha(path)
    for bank in ('files','critical_files'):
        for name,row in report[bank].items():
            path=out/'geometry'/name;assert sha(path)==row['sha256'];authorities[str(path.resolve())]=row['sha256']
    action=dict(action_id='greeting_r41',actor_scene=p1['candidate']['path'],actor_sha256=p1['candidate']['sha256'],frame_start=0,frame_end=282,fps=60,loop=False,
        source_motion_provenance=dict(author='Quaternius',library='UAL1 Standard',clip='Idle_Talking_Loop',license='CC0',donor_range=[0,88],donor_fps=30,review_range=[0,282],review_fps=60,
            torso_head_amplitude=.7,left_gesture_amplitude=0,arm_adaptation='Approved original paired carry retained throughout. Complete source-led human spine/head address motion and28frame return.',
            staged_verification='Provisional candidate actually saved/reopened in stage1; exact same saved actor receives full565 fresh critical/guard sampling and final complete model/action signature equality in stage2.',native_timing='Review4.7seconds only. Native table mapping/playback and game export remain pending.'))
    final=dict(schema='lord_r41_greeting_actor/1',status='COMPLETE_CURRENT_GREETING_CAPELESS_SAVED; CLOTH_MEDIA_AUTHOR_PENDING',source=p1['source'],candidate=p1['candidate'],clock=p1['clock'],action=action,
        native_freeze=dict(path=str(freeze.resolve()),sha256=freeze_sha),active_actions=p1['active_actions'],authorities=authorities,
        preservation=dict.fromkeys(('original_meshes_uv_weights','original_materials','original_action_data','rig_rest_constraints_bindings','original_fists','neutral_wrists_and_native_limits','approved_paired_carry_endpoints'),True),
        checks=dict(actual_keyed_half_samples=565,range=[0,282],step=.5,source_fidelity_failures=0,dense_temporal_failures=0,keyed_temporal_failures=0,critical_violations=0,saved_reopen=True),
        stages=dict(provisional=stage1_ref,provisional_resource=resource_ref,fresh_critical_keyed_samples=565,failed_prefix_reuse=0),
        limitations='No cloak solve, complete multiview/author approval, native table mapping or deployment. Sampled surface gates are not continuous/coplanar/closed-volume clearance proof.')
    write(out/'ACTOR.json',final);print('R43 staged greeting full565 complete; cloak/media/author pending',p1['candidate']['path'],flush=True)
if __name__=='__main__':main()
