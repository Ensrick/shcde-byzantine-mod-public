"""Save/reopen a fully protected PROVISIONAL greeting before expensive565 QA."""
from pathlib import Path
import json,sys
import bpy,numpy as np
from mathutils import Matrix,Quaternion,Vector
OWN=Path(__file__).resolve().parent;sys.path.insert(0,str(OWN))
from common import *
import build_actor_v3 as original
import source_bridge_v3 as bridge
from model_signature import signature,digest
SPEC=None;FREEZE=None;BANK=None;PLAN_RECEIPT=None

def plan(model,palm,donor,reference,rotation,left_base,left_axis,elbow_base):
    global BANK,PLAN_RECEIPT
    assert SPEC['arm_adaptation']=='paired_carry_left_amplitude0'
    values=np.tile(model.initial,(283,1))
    BANK=tuple(np.tile(value,(283,1)) for value in (left_base[:3,3],left_axis,elbow_base))
    assert all(a.shape==(283,3) and np.isfinite(a).all() for a in BANK)
    assert np.all(values>=model.lo) and np.all(values<=model.hi)
    PLAN_RECEIPT=dict(policy='paired_carry_left_amplitude0',frames=283,left_gesture_amplitude=0,torso_head_amplitude=.7,
        actual_original_controls=model.initial.tolist(),constant_palm_target=left_base[:3,3].tolist(),constant_axis=left_axis.tolist(),constant_elbow_target=elbow_base.tolist(),
        native_initial_fk_error=model.calibration_error,source_fidelity_budget_mm=5,
        provenance='Quaternius UAL1 Idle_Talking_Loop complete spine/head motion retained at.7; approved original paired weapon carry held unchanged. No free-hand gesture, no source-target distance waiver.')
    write(Path(SPEC['out'])/'ARM_ADAPTATION_READBACK.json',PLAN_RECEIPT)
    return values

def finish(context):
    out=Path(SPEC['out']);body,arms=context['body'],context['arms'];scene=bpy.context.scene
    assert not context['temporal_failures'] and not context['source_fidelity_failures']
    for name,rows in [('TEMPORAL_FAILURES',context['temporal_failures']),('SOURCE_FIDELITY_FAILURES',context['source_fidelity_failures'])]:write(out/(name+'.json'),rows)
    write(out/'ENTRY_BASES.json',{rig:{name:value.tolist() for name,value in bones.items()} for rig,bones in bridge.INITIAL['rigs'].items()})
    bridge.endpoints(context['gk'],body,arms);scene.frame_set(0);bpy.context.view_layer.update();after=signature();before=context['before']
    assert after['meshes']==before['meshes'] and after['materials']==before['materials']
    assert set(after['actions'])==set(before['actions'])|{'Lord_R41_Greeting_Body','Lord_R41_Greeting_Arms'}
    assert all(after['actions'][name]==value for name,value in before['actions'].items())
    for name,rig in context['rigs'].items():
        assert context['seals'](rig)==context['original_seals'][name]
        assert digest([(b.name,b.parent.name if b.parent else None,context['matrix'](b.matrix_local)) for b in rig.data.bones])==context['original_rest'][name]
    for name,value in context['bindings'].items():
        o=bpy.data.objects[name];now=dict(parent=o.parent.name if o.parent else None,parent_type=o.parent_type,parent_bone=o.parent_bone,parent_inverse=context['matrix'](o.matrix_parent_inverse),basis=context['matrix'](o.matrix_basis));assert now==value,('Attachment changed',name)
    active=assignments();assert active[body.name]['name']=='Lord_R41_Greeting_Body' and active[arms.name]['name']=='Lord_R41_Greeting_Arms'
    assert active[body.name]['slot'] and active[arms.name]['slot']
    write(out/'KEYED_STATIC_SIGNATURE.json',after)
    calibration=dict(mace_source=context['matrix'](context['mace_source']),shaft_point=context['shaft_point'].tolist(),shaft_axis=context['shaft_axis'].tolist(),right_mount=context['matrix'](context['right_mount']))
    protection=dict(constraints=context['original_seals'],rest=context['original_rest'],bindings=context['bindings'],reset=context['reset'],clavicle_profile=context['profile'])
    write(out/'SOURCE_CALIBRATION.json',calibration);write(out/'STATIC_PROTECTION.json',protection)
    names=dict(body=body.name,arms=arms.name,raw=context['rawarms'].name);candidate=Path(SPEC['candidate_scene']);assert not candidate.exists();candidate.parent.mkdir(parents=True,exist_ok=False)
    scene.frame_start=0;scene.frame_end=282;scene.render.fps=60;scene.render.fps_base=1.;bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True,relative_remap=False);candidate_sha=sha(candidate)
    bpy.ops.wm.open_mainfile(filepath=str(candidate));scene=bpy.context.scene;scene.frame_set(0);bpy.context.view_layer.update()
    assert signature()==after and assignments()==active and (scene.frame_start,scene.frame_end,scene.render.fps,scene.render.fps_base)==(0,282,60,1.)
    context['source_guard'](bpy.data.objects[names['arms']],bpy.data.objects[names['raw']],protection['reset']);context['check_clavicles'](bpy.data.objects[names['arms']],protection['clavicle_profile'])
    bridge.endpoints(context['gk'],bpy.data.objects[names['body']],bpy.data.objects[names['arms']])
    write(out/'SAVED_READBACK.json',dict(status='PASS actual provisional saved reopening',candidate_sha256=candidate_sha,complete_static_action_signature_exact=True,active_actions=active,clock=[0,282,60,1.],current_paired_endpoints_exact=True))
    verify(SPEC['sha256']);assert sha(candidate)==candidate_sha
    required=[FREEZE,out/'ORIGINAL_STATIC_SIGNATURE.json',out/'KEYED_STATIC_SIGNATURE.json',out/'CURRENT_SOURCE_PROOF.json',out/'PAIRED_ENDPOINT_PROOF.json',out/'SAVED_READBACK.json',out/'ENTRY_BASES.json',out/'SOURCE_CALIBRATION.json',out/'STATIC_PROTECTION.json',out/'ORIGINAL_SOURCE_PRE_FIT.json',out/'ARM_ADAPTATION_READBACK.json',out/'TEMPORAL_FAILURES.json',out/'SOURCE_FIDELITY_FAILURES.json',out/'source_provenance/SOURCE_PROVENANCE.json',out/'source_provenance/SOURCE_PROVENANCE.npz']
    for suffix in ('json','npz'):
        paths=sorted((out/'fit_checkpoints').glob('phase_*.'+suffix));assert [p.name for p in paths]==['phase_'+str(i).zfill(3)+'.'+suffix for i in range(283)];required+=paths
    report=dict(schema='lord_r43_provisional_greeting/1',status='PROVISIONAL_SAVED_REOPENED; FULL565_CRITICAL_CLOTH_MEDIA_AUTHOR_PENDING',source=dict(path=SPEC['source'],sha256=SPEC['source_sha256']),candidate=dict(path=str(candidate),sha256=candidate_sha),clock=dict(frame_start=0,frame_end=282,fps=60,fps_base=1),active_actions=active,names=names,authorities={str(p.resolve()):sha(p) for p in required},native_freeze=dict(path=str(FREEZE.resolve()),sha256=sha(FREEZE)),dense_samples=283,dense_temporal_failures=0,source_fidelity_failures=0,actual_keyed_half_samples=0,saved_reopen=True,arm_adaptation=SPEC['arm_adaptation'],limitations='Provisional motion/model only. No565 critical contact pass, cloak, author acceptance or deployment.')
    write(out/'PROVISIONAL.json',report);print('R43 provisional greeting saved/reopened; full565 pending',candidate,candidate_sha,flush=True)

def adapted_source():
    text=original.adapted_source()
    old='        def residual(value):';assert text.count(old)==1
    text=text.replace(old,'        goal,goal_axis,elbow_goal=(a[index] for a in _bank())\n'+old)
    stop=text.index('    critical=GreetingCritical(gk,mace_source,shaft_point,shaft_axis)');end=text.index("\nif __name__=='__main__':",stop)
    text=text[:stop]+'    _finish_provisional(dict(globals(),**locals()))\n'+text[end:]
    return text
def main():
    global SPEC,FREEZE
    FREEZE=Path(sys.argv[-1]);SPEC=json.loads(FREEZE.read_text());freeze_sha=sha(FREEZE);verify(SPEC['sha256']);assert sha(bpy.data.filepath)==SPEC['source_sha256']
    bridge.configure(SPEC)
    exec(compile(adapted_source(),str(Path(__file__)),'exec'),dict(__file__=str(Path(__file__)),__name__='__main__',_spec=SPEC,_actor_own=str(OWN),_repository=str(REPO),_legacy=str(LEGACY),_freeze_path=str(FREEZE),_plan=plan,_bank=lambda:BANK,_finish_provisional=finish))
    assert sha(FREEZE)==freeze_sha
if __name__=='__main__':main()
