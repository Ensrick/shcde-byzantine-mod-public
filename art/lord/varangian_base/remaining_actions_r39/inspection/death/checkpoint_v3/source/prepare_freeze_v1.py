from pathlib import Path
import hashlib,json,ast
OWN=Path(__file__).resolve().parent;REPO=Path('${REPO_FWD}');WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inspection/death')
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
paths=[
    Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend'),
    Path('D:/CodexArtBackups/lord-varangian/cloaked_r9/Lord_Melee_Death.blend'),
    Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v2/death.npz'),
    Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v2/death.json'),
    Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/DEATH_RELEASE_SOURCE.json'),
    Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inventory/INVENTORY.json'),
    Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/current_geometry_v1/RESULT.json'),
    Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/calm_walk/native_probe_v2/BASELINE.json'),
    Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json'),
    WORK/'complete_plan_v4/PLAN.npz',WORK/'complete_plan_v4/PLAN.json',WORK/'complete_plan_v4/WHOLE_PATH_CHECK.json',WORK/'complete_plan_v4/FK_PHASES.jsonl',WORK/'BATCH_RESIDUAL_PROOF_V4.json',
    OWN/'build_death_v1.py',OWN/'dispatch_death_v1.py',OWN/'plan_death_v4.py',OWN/'death_batch_v4.py',OWN/'death_batch_v2.py',OWN/'check_plan_v4.py',OWN/'prove_batch_v4.py',
    OWN.parent/'build_v3.py',OWN.parent.parent/'existing_actions/arm_model.py',OWN.parent.parent/'existing_actions/batched_fk.py',
    REPO/'art/tools/anim_cookbook.py',REPO/'art/tools/gear_kit.py',REPO/'art/lord/varangian_base/skirt_restore_r29/model_signature.py',REPO/'art/lord/varangian_base/arm_reset_r26/guard.py',REPO/'art/lord/varangian_base/carry_skirt_r28/clavicle_guard.py',REPO/'art/lord/varangian_base/carry_skirt_r28/PROPOSED_REVIEW.json',
    OWN/'SKELETON_SOURCE_COMPARE.json',OWN/'MAIN_FIST_SOURCE_COMPARE.json',
]
for p in paths:
    if p.suffix=='.py':ast.parse(p.read_text(encoding='utf-8'))
proof=json.loads((WORK/'complete_plan_v4/WHOLE_PATH_CHECK.json').read_text(encoding='utf-8'))
assert proof['samples']==325 and proof['maximum_held_relative_matrix_error']<2e-6
assert proof['maximum_actual_local_joint_rotation_step_deg']<5
assert proof['plan_npz_sha256']==sha(WORK/'complete_plan_v4/PLAN.npz')
deps={str(p):sha(p) for p in paths}
result=dict(status='FROZEN PREPARED ONLY; exclusive root slot required, no native job run',dependencies=deps,source_sha256='33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04',plan_sha256=proof['plan_npz_sha256'],policy='Complete accepted83bone sourcebody unchanged; original40currentfists eachrig/neutralwrists/sealednativecontrols; separate handrelease; exactoriginal droppedweapon from30; completeprekey325/saved325/floor andcontact observations; original188actions/fullsignaturecollector; finalheld163/192/282; no cloth/render/game/source saves.',body_preview_seconds=5.4,native_retimming_pending_seconds=2.1,resource_policy='Full original collector retains5GiB launchfloor/live2GiB userreserve/2threads/BelowNormal/600s ownchild.',limitations='Contact face counts never waive actual visible/penetration classification. Source body final132–162 includes submicrofloat32 reconstruction and is not a byte-identical source hold. Currentsecondarycontrols are source-guided neutralwrist adaptation, with maximum15.22degree upper/forearmdirection residual during strict temporalcontinuation. Source skeleton/arm math is not native acceptance.')
(OWN/'DEATH_BUILD_V1_FREEZE.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print('DEATH_NATIVE_RECIPE_FROZEN',sha(OWN/'DEATH_BUILD_V1_FREEZE.json'),sha(OWN/'build_death_v1.py'))
