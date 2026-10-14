"""Bind an actual saved capeless greeting into one immutable24PNG keypose bank."""
import argparse
import ast
import copy
import json
from pathlib import Path
from adapter import OWN, UNIT, OLD, ROOT, BASE, RESET, MONITOR, MONITOR_SHA, MODEL_SHA, PHASES, CODE, c, proof


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--actor-proof',type=Path,required=True); p.add_argument('--actor-proof-sha256',required=True)
    p.add_argument('--bank',default='keyposes_v1'); a = p.parse_args()
    c.require(c.sha(a.actor_proof) == a.actor_proof_sha256,'Actual saved actor proof changed')
    actor = c.read(a.actor_proof); deps = dict(actor['authorities'])
    deps[str(a.actor_proof.resolve())] = a.actor_proof_sha256
    deps[actor['candidate']['path']] = actor['candidate']['sha256']
    c.require(actor['source']['sha256'] == MODEL_SHA,'Current approved appearance lineage required')
    deps[actor['source']['path']] = MODEL_SHA
    prior = c.read(BASE/'FREEZE.json'); c.require(c.sha(BASE/'SPEC.json') == prior['spec_sha256'],'Approved camera source changed')
    spec = copy.deepcopy(c.read(BASE/'SPEC.json'))
    extra = [OWN/name for name in CODE] + [OLD/name for name in ('common_eevee.py','render_eevee.py','run_rest.py')]
    extra += [MONITOR, RESET, c.CONFIG, c.SETUP_SOURCE, Path(prior['launch_gate']),Path(prior['affinity_source']),
              UNIT/'media/pixel_guard.py', UNIT.parent/'arm_reset_r26/guard.py',
              UNIT.parent/'carry_skirt_r28/clavicle_guard.py',
              UNIT/'signature_memory/rest_render_compare_v2/compare_render.py',
              UNIT.parent/'skirt_restore_r29/model_signature.py']
    c.require(c.sha(MONITOR) == MONITOR_SHA and c.sha(c.CONFIG) == c.CONFIG_SHA
              and c.sha(c.SETUP_SOURCE) == c.SETUP_SHA,'Original settings/monitor changed')
    for path in extra:
        if path.suffix == '.py': ast.parse(path.read_text(encoding='utf-8-sig'))
        digest = c.sha(path); expected = prior['recipes'].get(str(path),prior['input_hashes'].get(str(path)))
        c.require(expected is None or expected == digest,'Original frozen helper changed'); deps[str(path)] = digest
    assets = {path:digest for path,digest in spec['check_authorities'].items()
              if Path(path).suffix.lower() in ('.png','.jpg','.jpeg','.tga','.dds')}
    for path,digest in {**deps,**assets}.items(): c.require(c.sha(path) == digest,'Exact actual source dependency changed')
    for key in ('actor_result_authority','cape_raw_path','cape_build_authority','cape_audit_authority'):
        spec.pop(key,None)
    spec.update(id='greeting_keypose_diagnostic',purpose='diagnostic_source_donor',
        actor_proof=str(a.actor_proof.resolve()),expected_action=actor['active_actions']['Shared_Humanoid_CC0_Rig']['name'],
        expected_visible_meshes=41,reset_authority=str(RESET),scene=actor['candidate'],cape_status='body_only_diagnostic',
        cape_object=None,cape_authorities={},actor_authorities=deps,timing_authorities={str(a.actor_proof.resolve()):a.actor_proof_sha256},
        check_authorities=assets,source_action_range=[0,282],source_duration_seconds=4.7,source_scene_fps=60,
        unique_source_phases=8,review_endpoint_hold_seconds=0,looping=False,duration_seconds=8/30,
        frames=[dict(scene_frame=phase,elapsed_seconds=index/30,note='Isolated saved pose, not motion playback') for index,phase in enumerate(PHASES)],
        limitations=['INTERNAL CAPELESS KEYPOSE DIAGNOSTIC ONLY. Eight isolated poses; no action playback, timing, author or export approval.',
            'Original native41 visible mesh IDs and material display; R40 PBR lights/cameras unchanged; no model save or cloth solve.',
            'Actual decorative armor/torso contact findings remain unresolved; these original pixels exist to classify their visible consequence.',
            'Full nonempty equipped geometry remains in frame. Inherited donor IDs may be empty. All24 originalPNGs individually receipted.',
            'One root-granted owned child;5.5GiB15s entry/2GiB live reserve,600seconds,CPU2/BelowNormal unchanged.'])
    c.validate_spec(spec); proof(spec); bank = c.bank_path(a.bank)
    c.require(not bank.exists(),'Previous diagnostic bank immutable'); bank.mkdir(parents=True)
    c.write_new(bank/'SPEC.json',spec)
    freeze = dict(schema='lord_r39_eevee_motion_freeze/1',spec_sha256=c.sha(bank/'SPEC.json'),
        recipes={str(path):c.sha(path) for path in extra},binaries=prior['binaries'],input_hashes=c.input_hashes(spec),
        unique_phases=PHASES,output_frames=8,owned_monitor=str(MONITOR),launch_gate=prior['launch_gate'],
        affinity_source=prior['affinity_source'],resource_policy=prior['resource_policy'],native_saves=0,native_solves=0,
        export_allowed=False,diagnostic_pose_only=True)
    c.write_new(bank/'FREEZE.json',freeze); c.verify_bank(a.bank)
    print(json.dumps(dict(bank=a.bank,freeze_sha256=c.sha(bank/'FREEZE.json'),images=24,native_launches=0),indent=2))


if __name__ == '__main__': main()
