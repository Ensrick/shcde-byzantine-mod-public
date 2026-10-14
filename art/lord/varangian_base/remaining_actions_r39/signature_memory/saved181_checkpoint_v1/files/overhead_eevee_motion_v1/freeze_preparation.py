"""One bounded offline code/authority freeze. Actual candidate remains absent."""
import ast
from pathlib import Path
import common_eevee as c

OWN=Path(__file__).resolve().parent;R39=OWN.parents[1]
WORK=Path('__R39_BIND_WORK_ROOT_FWD__')
G45=WORK/'mapping_review/native_overhead_preview_v20_popen_r1'


def main():
    base=c.ROOT/'rest_eevee_motion_v1';rest=c.read(base/'FREEZE.json')
    c.require(c.sha(base/'FREEZE.json')=='588917598de53966f4235ba387fd0c81b04bb31bc51e00913d21020ee468a245','Original peer-cleared rest freeze changed')
    roles=dict(prekey=str(G45/'output/PREKEY.json'),matrices=str(G45/'output/ACTUAL_PREKEY_MATRICES.json'),
        surfaces=str(G45/'output/ACTUAL_PREKEY_SURFACES.npz'),complete_prekey=str(G45/'COMPLETE_PREKEY_VERIFIED.json'),
        provenance=str(G45/'output/source_provenance/SOURCE_PROVENANCE.json'),
        provenance_arrays=str(G45/'output/source_provenance/SOURCE_PROVENANCE.npz'),
        source_assets=str(WORK/'existing_actions/rest_saved_audit_v1/ASSETS.json'),
        source_assets_result=str(WORK/'existing_actions/rest_saved_audit_v1/RESULT.json'),
        source_meta=str(WORK/'existing_actions/samples_v2/overhead.json'),
        source_plan=str(WORK/'mapping_review/reachable_overhead_v19/PLAN.json'),
        reset='__R39_BIND_BACKUP_C_FWD__/arm_reset_r26/reset_v5/reset.json',
        state_recipe=str(R39/'existing_actions/audit_rest.py'),pending_contract=str(R39/'mapping_review/pending_contract_v22.py'),
        pending_stage=str(R39/'mapping_review/pending_stage_v22.py'))
    pins={str(R39.parent/'skirt_restore_r29/model_signature.py'):'2bc2c1859be57ac2649e277c1a26326b2c787cd1ff3aff19f1fa57d281903e47',
        roles['state_recipe']:'c024aebde8ad7193e724478e370badd2de104480d2e430ea357a83a9f422cc68',
        roles['pending_contract']:'e880f8ddb5736eeca7bd8ff43730c6d442690bceeff12563bd611b3e539d1904',
        roles['pending_stage']:'84f5cd043bdb5680f671e6fe526ccfe782a43c06e0c448250f556e6f971fc29e',
        roles['source_assets']:'a3b8ff7cf015bd5dc34e4767ff8938e9e995b24822b495f62c90a3fe4d3fa7a4',
        roles['source_assets_result']:'402c1f7e34e4d223807793d3bc438556ef965ac1011abec50ba756e95d1367d0',
        roles['prekey']:'3f6787b8336fdaf93b87854be209463c6424501c70027711520ab80b817bbafd',
        roles['surfaces']:'0c979c67bccb494d62ddb6dcf54e4c49860a173a1b4de43c704de9e36fe7970d',
        roles['matrices']:'4db5984975ae6ee6d7f703dcb26c8ebcd65501b2ca56c441ea95ef307712cccc',
        str(OWN.parent/'owned_exit_v1/owned_process.py'):'a78840b8320a0c9d7f440261f03bd32e87dce81955f20b1d76a87457693483af'}
    for path,value in pins.items():c.require(c.sha(path)==value,'Immutable prior authority changed '+path)
    recipes={str(path):c.sha(path) for path in OWN.glob('*.py')}
    for path in OWN.glob('*.py'):ast.parse(path.read_text(encoding='utf-8-sig'))
    dependencies=[R39/'media/pixel_guard.py',c.REPO/'art/tools/gear_kit.py',
        R39.parent/'skirt_restore_r29/model_signature.py',R39.parent/'arm_reset_r26/guard.py',
        R39.parent/'carry_skirt_r28/clavicle_guard.py',Path(roles['state_recipe']),Path(roles['pending_stage']),
        Path(roles['pending_contract']),OWN.parent/'owned_exit_v1/owned_process.py',
        R39/'media/guarded_dispatch_r1/launch_gate_media_v3.py',OWN.parent/'lean_actor/run_authority.py']
    original=rest['recipes']|rest['input_hashes']
    for path in dependencies:
        key=next((name for name in original if Path(name).resolve()==path.resolve()),None)
        if key:c.require(c.sha(path)==original[key],'Original protected helper changed '+str(path))
        recipes[str(path)]=c.sha(path)
    stable={path:c.sha(path) for path in roles.values()}
    source='__R39_BIND_BACKUP_C_FWD__/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend'
    stable[source]=c.sha(source);c.require(stable[source]=='33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04','Original ArmV2 source changed')
    meta=c.read(roles['source_meta'])
    for field in ('source','samples_file'):stable[meta[field]]=c.sha(meta[field]);c.require(stable[meta[field]]==meta['sha256' if field=='source' else 'samples_sha256'],'Original donor source/sample changed')
    for path,value in rest['input_hashes'].items():
        if Path(path).suffix.lower() in ('.png','.jpg','.jpeg'):c.require(c.sha(path)==value,'Protected external texture changed');stable[path]=value
    for path,value in rest['binaries'].items():c.require(c.sha(path)==value,'Pinned binary changed')
    c.write_new(OWN/'PREPARATION_FREEZE.json',dict(status='FROZEN OFFLINE AUDIT-ONLY TEMPLATE; ACTUAL CANDIDATE/BANK ABSENT; PEER REVIEW PENDING',
        schema='lord_r39_overhead_saved181_preparation/1',recipes=recipes,stable_inputs=stable,binaries=rest['binaries'],
        authority_roles=roles,owned_monitor=str(OWN.parent/'owned_exit_v1/owned_process.py'),
        launch_gate=str(R39/'media/guarded_dispatch_r1/launch_gate_media_v3.py'),affinity_source=str(OWN.parent/'lean_actor/run_authority.py'),
        candidate_sha256=None,native_launches=0,native_saves=0,native_solves=0,renderer_launchable=False,
        startup_policy='5.5GiB/15s/reset300s and fresh post-validation gate',live_policy='2GiB/0.5s/600s CPU2 BelowNormal original retained handle',
        test_groups=6,negative_fixture_subcases=50,limitations='Pure output/resource contracts and real G45 archived facts only; actual saved candidate/native181/review eligibility/media unproven.'))
    print('PREPARATION FREEZE',c.sha(OWN/'PREPARATION_FREEZE.json'),len(recipes),len(stable))


if __name__=='__main__':main()
