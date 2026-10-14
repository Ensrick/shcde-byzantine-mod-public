"""Bind an existing actual private stage to an audit-only case; never run Blender."""
import argparse
import ast
import copy
from pathlib import Path
import common_eevee as c

OWN=Path(__file__).resolve().parent
SOURCE_SHA='33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'


def main():
    p=argparse.ArgumentParser();p.add_argument('--pending-dir',type=Path,required=True)
    p.add_argument('--producer-recipe',type=Path,required=True);p.add_argument('--producer-freeze',type=Path,required=True)
    p.add_argument('--bank',required=True);p.add_argument('--expected-preparation-freeze-sha256',required=True);a=p.parse_args()
    proof_path=OWN/'PREPARATION_FREEZE.json';c.require(c.sha(proof_path)==a.expected_preparation_freeze_sha256,'Exact peer-reviewed preparation freeze required')
    proof=c.read(proof_path)
    for role in ('recipes','stable_inputs','binaries'):
        for path,value in proof[role].items():c.require(c.sha(path)==value,'Frozen preparation authority differs '+path)
    c.require(a.bank.startswith('overhead_saved181_'),'Separate saved181 audit bank required')
    out=a.pending_dir.resolve();pending=c.read(out/'PENDING.json');reference=c.read(out/'PREKEY_REFERENCE.json')
    contract_path=Path(proof['authority_roles']['pending_contract'])
    namespace={};exec(compile(ast.parse(contract_path.read_text(encoding='utf-8-sig')),str(contract_path),'exec'),namespace)
    staged=namespace['validate_pending'](out,SOURCE_SHA,reference['plan_sha256'],c.sha(a.producer_recipe),c.sha(a.producer_freeze))
    # The actual pinned producer freeze must include its recipe and source.
    producer=c.read(a.producer_freeze);recipe_map=producer['sha256']
    c.require(producer['expected_source_sha256']==SOURCE_SHA,'Pending producer is not original ArmV2')
    for path,value in recipe_map.items():c.require(c.sha(path)==value,'Actual pending producer authority changed '+path)
    c.require(recipe_map.get(str(a.producer_recipe))==c.sha(a.producer_recipe) or
              any(Path(path).resolve()==a.producer_recipe.resolve() and value==c.sha(a.producer_recipe) for path,value in recipe_map.items()),
              'Pending producer recipe is outside its actual native freeze')
    authority=copy.deepcopy(proof['authority_roles'])
    authority.update(pending=str(out/'PENDING.json'),source_context=str(out/'ORIGINAL_SOURCE_CONTEXT_V22.json'),
        prekey_reference=str(out/'PREKEY_REFERENCE.json'),original_static=str(out/'ORIGINAL_STATIC_SIGNATURE.json'),
        producer_recipe=str(a.producer_recipe),producer_freeze=str(a.producer_freeze))
    for field in ('prekey','matrices','surfaces'):
        c.require(Path(reference[field]).resolve()==Path(authority[field]).resolve() and
                  c.sha(authority[field])==reference[field+'_sha256'],'Pending source domain differs '+field)
    bank=c.bank_path(a.bank);c.require(not bank.exists() and bank.parent.is_dir(),'Fresh documented audit case parent required')
    inputs=dict(proof['stable_inputs'])
    for path in authority.values():inputs[path]=c.sha(path)
    for value in pending['refs'].values():inputs[value['path']]=value['sha256']
    inputs[str(a.producer_recipe)]=c.sha(a.producer_recipe);inputs[str(a.producer_freeze)]=c.sha(a.producer_freeze)
    # This plan is metadata only. No display/render is authorized by this audit bank.
    frames=[dict(scene_frame=240+2*i,elapsed_seconds=i/30) for i in range(90)]
    frames += [dict(scene_frame=420,elapsed_seconds=i/30,is_final_hold=True) for i in range(90,120)]
    spec=dict(schema='lord_r39_eevee_motion_spec/1',id=a.bank,purpose='complete_source_action',
        scene=dict(path=staged['candidate'],sha256=staged['candidate_sha256']),protected_source_sha256=SOURCE_SHA,
        overhead_audit_mode='private_pending_v22',overhead_audit=authority,audit_only=True,
        fps=30,dimensions=list(c.SIZE),samples=32,render_engine='BLENDER_EEVEE_NEXT',raytracing=False,
        source_scene_fps=60,source_action_range=[240,420],frames=frames,duration_seconds=4.,looping=False,
        views=c.DEFAULT_VIEWS,target=[.14548572162282802,-.2876952692732617,1.0528642318157067],ortho_scale=2.8,
        actor_authorities=inputs,timing_authorities={authority['source_meta']:c.sha(authority['source_meta'])},
        cape_authorities={},check_authorities={},cape_status='body_only_diagnostic',cape_object=None,
        native_saves=0,native_solves=0,export_allowed=False,
        limitations=['Audit-only bank: rendering disabled until complete181 plus clean final retained-child outcome.',
            'Original geometry/materials/raw fists/constraints/limits/actions/context protected; cape absent.',
            'Original armor/precision RED and author acceptance remain unresolved; no native export mapping.',
            'Future EEVEE32 body-motion-only lighting differs from Cycles and cannot certify shading.'])
    c.validate_spec(spec)
    bank.mkdir();c.write_new(bank/'SPEC.json',spec)
    freeze=dict(schema='lord_r39_saved181_freeze/1',spec_sha256=c.sha(bank/'SPEC.json'),recipes=proof['recipes'],
        binaries=proof['binaries'],input_hashes=c.input_hashes(spec),owned_monitor=proof['owned_monitor'],
        launch_gate=proof['launch_gate'],affinity_source=proof['affinity_source'],audit_only=True,
        preparation_freeze_sha256=c.sha(proof_path),candidate_sha256=staged['candidate_sha256'],
        startup_floor_gib=5.5,live_floor_gib=2,wall_seconds=600,native_saves=0,native_solves=0)
    c.write_new(bank/'FREEZE.json',freeze)
    print(dict(bank=str(bank),spec_sha256=c.sha(bank/'SPEC.json'),freeze_sha256=c.sha(bank/'FREEZE.json'),
               actual_candidate_sha256=staged['candidate_sha256'],native_launches=0,actual_binding_review_required=True))


if __name__=='__main__':main()
