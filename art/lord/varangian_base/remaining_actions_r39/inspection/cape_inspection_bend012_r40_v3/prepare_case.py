"""Freeze one exact shader-approved capeless inspection; no Blender launch."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from case_common import c,OWN,WORK,NATIVE
APPROVED=Path('D:/CodexArtBackups/lord-varangian/remaining_actions_r39/inspection/head_motion_review/scan_r1/Lord_R39_Inspection_Slow_Scan_R1.blend')
SHA='38ba9e8d92010353ef5d7e895b332c5757b7f2ddc7531825f168ed36f2a0eaef'
def main():
    p=argparse.ArgumentParser();p.add_argument('--actor',type=Path,required=True);p.add_argument('--actor-sha256',required=True)
    p.add_argument('--material-proof',type=Path,required=True);p.add_argument('--material-proof-sha256',required=True)
    a=p.parse_args();c.require(not (OWN/'ACTOR_BINDING.json').exists(),'Preserve frozen baseline')
    c.require(c.sha(APPROVED)==SHA and c.sha(a.actor)==a.actor_sha256 and c.sha(a.material_proof)==a.material_proof_sha256,'Actual actor/material proof identity drift')
    proof=c.read(a.material_proof)
    c.require(proof['schema']=='lord_r40_arm_material_patch/1' and proof['status']=='COMPLETE SAVED ARM-MATERIAL CANDIDATE AND MATCHED EEVEE32 STILLS; AUTHOR PENDING','Actual saved material patch/stills proof incomplete')
    c.require(proof['source']['sha256']==SHA and Path(proof['source']['path']).resolve()==APPROVED.resolve()
        and proof['candidate']['sha256']==a.actor_sha256 and Path(proof['candidate']['path']).resolve()==a.actor.resolve(),'Material receipt source/candidate mismatch')
    expected_slots=[dict(object=f'Lord_R30_Scale_{part}_{side}',slot=0,original='Lord_R30_NordWar_Scale_Original_PBR_Gold',new='Lord_R40_Arm_Scale_Worn_Gold')
        for part in ('shoulder','upper','lower') for side in ('l','r')]
    c.require(proof['allowed_material_changes']==expected_slots,'Unexpected material scope')
    preserved=('coordinates_topology_uv_weights_shape_keys_exact','bindings_rest_pose_constraints_exact','all_original_actions_exact',
        'active_action_clock_exact','original_fists_two_hand_carry_exact','unrelated_materials_images_exact','original_scale_material_graph_retained','native_saved_reopen_exact')
    c.require(set(proof['preservation'])==set(preserved) and all(proof['preservation'][key] is True for key in preserved),'Material patch lacks exact protected model/motion evidence')
    clock=proof['active_action'];c.require(clock['name']=='Lord_R39_Inspection_Slow_Scan_R1' and clock['frames']==[0,285]
        and clock['fps']==60 and clock['fps_base']==1 and bool(clock['slot']),'Patched active clock differs')
    c.require(proof['native_saves']==1 and proof['native_solves']==0 and proof['export_allowed'] is False,'Wrong material proof lifecycle')
    for view in ('before','after'):
        entry=proof['previews'][view];c.require(c.sha(entry['path'])==entry['sha256'],'Material comparison pixels drift')
    c.write(OWN/'ACTOR_BINDING.json',dict(approved_body=str(APPROVED),approved_body_sha256=SHA,
        actor=str(a.actor.resolve()),actor_sha256=a.actor_sha256,material_proof=str(a.material_proof.resolve()),material_proof_sha256=a.material_proof_sha256,
        authority_scope='Root-reviewed shader-only arm change; all geometry/actions/grasp/rest/fists preserved from approved body. Exact proof required before native grant.',
        authorities={str(APPROVED):SHA,str(a.actor.resolve()):a.actor_sha256,str(a.material_proof.resolve()):a.material_proof_sha256}))
    actor=dict(action_id='inspection_bend012_r40',actor_scene=str(a.actor.resolve()),actor_sha256=a.actor_sha256,
        frame_start=0,frame_end=285,fps=60,loop=False,
        source_motion_provenance='Author-approved4.75s slow inspection, original0/23/30.5/135 complete source-pose transitions with two pauses, saved571phase geometry/pairedcarry/fists preserved; shader-only arm patch separately bound. Fresh cape uses quiet standing/no wind.')
    manifest=OWN/'ACTOR.json';c.write(manifest,actor);c.validate_manifest(actor)
    deps,colliders=c.dependencies()
    with c.np.load(c.INPUT,allow_pickle=False) as data:c.validate_pattern(data)
    case=WORK/'inspection_bend012_r40_v3';case.mkdir(parents=True,exist_ok=False)
    freeze=dict(schema=1,action=actor,profile=c.profile_for('quiet_standing'),cloth_profile='quiet_standing',native_floor=None,terminal_settle_frames=0,
        approved_cape=str(c.APPROVED),approved_cape_sha256=c.APPROVED_SHA,pattern=str(c.INPUT),pattern_sha256=c.INPUT_SHA,
        dependencies=deps,colliders=colliders,warmup=120,cycles=4,case=str(case),native_out=str(NATIVE/'inspection_bend012_r40'),
        manifest_path=str(manifest.resolve()),manifest_sha256=c.sha(manifest),status='FROZEN; no native preparation or simulation yet')
    old=c.read(WORK/'inspection_r40_v2/dispatch_solve/SOLVE_FREEZE.json')['profile']
    delta={k:[old[k],freeze['profile'][k]] for k in old if old[k]!=freeze['profile'][k]}
    c.require(delta=={'bending_stiffness':[.006,.012]},'Exactly one physical delta required')
    c.validate_freeze(freeze);c.write(case/'FREEZE.json',freeze)
    print(json.dumps(dict(freeze=str(case/'FREEZE.json'),freeze_sha256=c.sha(case/'FREEZE.json'),planned_native_samples=len(c.make_clock(actor)),native_out=freeze['native_out']),indent=2))
if __name__=='__main__':main()
