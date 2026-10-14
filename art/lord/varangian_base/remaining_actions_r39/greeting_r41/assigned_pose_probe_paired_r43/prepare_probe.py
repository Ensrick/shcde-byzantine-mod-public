"""Bind eight paired-carry poses only after clean provisional Stage1 completion."""
import argparse
import ast
import copy
import json
import math
from pathlib import Path
from adapter import OWN,UNIT,OLD,PROBE,ROOT,BASE,RESET,MONITOR,MONITOR_SHA,MODEL_SHA,PHASES,CODE,c


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('producer_freeze','stage1_receipt','stage1_resource'):
        p.add_argument('--'+name.replace('_','-'),type=Path,required=True)
        p.add_argument('--'+name.replace('_','-')+'-sha256',required=True)
    p.add_argument('--bank',default='assigned_keyposes_v1'); a = p.parse_args()
    deps = {}
    for name in ('producer_freeze','stage1_receipt','stage1_resource'):
        path = getattr(a,name).resolve(); digest = getattr(a,name+'_sha256')
        c.require(c.sha(path) == digest,'Actual provisional authority changed'); deps[str(path)] = digest
    producer = c.read(a.producer_freeze); provisional = c.read(a.stage1_receipt); resource = c.read(a.stage1_resource)
    c.require(provisional['schema'] == 'lord_r43_provisional_greeting/1'
              and provisional['status'] == 'PROVISIONAL_SAVED_REOPENED; FULL565_CRITICAL_CLOTH_MEDIA_AUTHOR_PENDING'
              and provisional['source'] == dict(path=producer['source'],sha256=MODEL_SHA)
              and provisional['native_freeze'] == dict(path=str(a.producer_freeze.resolve()),sha256=a.producer_freeze_sha256)
              and provisional['clock'] == dict(frame_start=0,frame_end=282,fps=60,fps_base=1)
              and provisional['dense_samples'] == 283 and provisional['saved_reopen'] is True
              and provisional['dense_temporal_failures'] == provisional['source_fidelity_failures'] == 0
              and provisional['actual_keyed_half_samples'] == 0
              and provisional['arm_adaptation'] == producer['arm_adaptation'] == 'paired_carry_left_amplitude0',
              'Actual completed provisional paired carry required; no complete565 actor claim')
    outcome = resource['native_outcome']; output = resource['completed_output']
    c.require(resource['status'] == 'COMPLETE PROVISIONAL GREETING STAGE1; FULL565 CLOTH AND MEDIA PENDING'
              and resource['native_launches'] == 1 and outcome['exit_code'] == 0
              and not any(outcome.get(key) for key in ('termination','monitor_failure','exception_cleanup_owned_child_stopped'))
              and math.isfinite(outcome['minimum_available_ram_gib_observed'])
              and outcome['minimum_available_ram_gib_observed'] >= 2
              and resource['frozen_capture_sha256'] == a.producer_freeze_sha256
              and Path(resource['frozen_capture']).resolve() == a.producer_freeze.resolve()
              and Path(output['path']).resolve() == a.stage1_receipt.resolve()
              and output['sha256'] == a.stage1_receipt_sha256 and output['candidate'] == provisional['candidate']
              and output['actual_keyed_half_samples'] == 0,
              'Clean actual original Stage1 owned-resource/result completion required')
    c.require(producer['source_sha256'] == MODEL_SHA and not (Path(producer['out'])/'ACTOR.json').exists()
              and Path(provisional['candidate']['path']).resolve() == Path(producer['candidate_scene']).resolve()
              and c.sha(provisional['candidate']['path']) == provisional['candidate']['sha256'],
              'Actual provisional candidate required; never complete actor acceptance')
    deps[provisional['candidate']['path']] = provisional['candidate']['sha256']
    c.require(c.sha(producer['source']) == MODEL_SHA,'Approved current model changed')
    deps[producer['source']] = MODEL_SHA
    source_meta = Path(producer['out'])/'ORIGINAL_SOURCE_PRE_FIT.json'
    metadata = c.read(source_meta); c.require(metadata['source_sha256'] == MODEL_SHA and len(metadata['raw']) == 13,
                                             'Actual original13surface metadata required')
    deps[str(source_meta)] = c.sha(source_meta); checkpoints = {}
    c.require(provisional['authorities'].get(str(source_meta.resolve())) == c.sha(source_meta),
              'Actual source13surface metadata must be bound by provisional receipt')
    c.require(Path(a.stage1_receipt).resolve().parent == Path(producer['out']).resolve(),
              'Actual provisional/checkpoint root mismatch')
    for phase in PHASES:
        path = Path(producer['out'])/'fit_checkpoints'/f'phase_{int(phase):03d}.json'; row = c.read(path)
        c.require(row['frame'] == int(phase) and set(row['pose_values']) == {'body','arms'}
                  and len(row['geometry_keys']) == 13 and set(row['geometry_keys'].values()) == set(metadata['raw'])
                  and c.sha(row['geometry']) == row['geometry_sha256'],'Actual complete captured assigned pose required')
        deps[str(path)] = c.sha(path); deps[row['geometry']] = row['geometry_sha256']; checkpoints[str(phase)] = str(path)
        c.require(provisional['authorities'].get(str(path.resolve())) == c.sha(path)
                  and provisional['authorities'].get(str(Path(row['geometry']).resolve())) == row['geometry_sha256'],
                  'Captured poses must actually be bound by completed Stage1 receipt')
    prior = c.read(BASE/'FREEZE.json'); c.require(c.sha(BASE/'SPEC.json') == prior['spec_sha256'],'Approved settings baseline changed')
    spec = copy.deepcopy(c.read(BASE/'SPEC.json'))
    extra = [OWN/name for name in CODE] + [OLD/name for name in ('common_eevee.py','render_eevee.py','run_rest.py')]
    extra += [PROBE/'run_probe.py',PROBE/'package_sheets.py',MONITOR,RESET,c.CONFIG,c.SETUP_SOURCE,
        Path(prior['launch_gate']),Path(prior['affinity_source']),UNIT/'media/pixel_guard.py',
        UNIT.parent/'arm_reset_r26/guard.py',UNIT.parent/'carry_skirt_r28/clavicle_guard.py',
        UNIT/'signature_memory/rest_render_compare_v2/compare_render.py',UNIT.parent/'skirt_restore_r29/model_signature.py',
        c.REPO/'art/tools/gear_kit.py']
    c.require(c.sha(MONITOR) == MONITOR_SHA and c.sha(c.CONFIG) == c.CONFIG_SHA
              and c.sha(c.SETUP_SOURCE) == c.SETUP_SHA,'Original settings/monitor changed')
    for path in extra:
        if path.suffix == '.py': ast.parse(path.read_text(encoding='utf-8-sig'))
        digest = c.sha(path); expected = prior['recipes'].get(str(path),prior['input_hashes'].get(str(path)))
        c.require(expected is None or expected == digest,'Original media helper changed'); deps[str(path)] = digest
    assets = {path:digest for path,digest in spec['check_authorities'].items()
              if Path(path).suffix.lower() in ('.png','.jpg','.jpeg','.tga','.dds')}
    for path,digest in {**deps,**assets}.items(): c.require(c.sha(path) == digest,'Actual bound source/array changed')
    for key in ('actor_result_authority','cape_raw_path','cape_build_authority','cape_audit_authority'):
        spec.pop(key,None)
    spec.update(id='greeting_provisional_paired_pose_diagnostic',purpose='diagnostic_source_donor',expected_action=None,
        assigned_checkpoints=checkpoints,assigned_original_metadata=str(source_meta),pose_assignment_only=True,
        provisional_stage1_receipt=str(a.stage1_receipt.resolve()),provisional_stage1_resource=str(a.stage1_resource.resolve()),
        producer_freeze=str(a.producer_freeze.resolve()),
        reset_authority=str(RESET),scene=dict(path=producer['source'],sha256=MODEL_SHA),
        expected_visible_meshes=41,cape_status='body_only_diagnostic',cape_object=None,cape_authorities={},
        actor_authorities=deps,timing_authorities={str(a.producer_freeze.resolve()):a.producer_freeze_sha256},check_authorities=assets,
        source_action_range=[0,282],source_duration_seconds=4.7,source_scene_fps=60,unique_source_phases=8,
        review_endpoint_hold_seconds=0,looping=False,duration_seconds=8/30,
        frames=[dict(scene_frame=phase,elapsed_seconds=index/30,note='PROVISIONAL G83 paired pose; no full565 or motion playback claim') for index,phase in enumerate(PHASES)],
        limitations=['INTERNAL CAPELESS PROVISIONAL PAIRED-POSE DIAGNOSTIC ONLY. Stage1 saved/reopened cleanly; full565 critical contact, cloak, temporal pixels and author clearance remain pending.',
            'Load approved dd831 source; detach two active body/arm actions only in disposable memory, apply full captured mode/location/scale/q/e; no new action or source save.',
            'Every capture must reproduce all13actual source geometry arrays+all captured body/arm joint matrices within original3um bound, with identical evaluated triangles.',
            'Original R26/R28/material and before/after render guards remain; eight isolated poses do not establish motion/contact/cape/author/export acceptance.',
            'R40 fullbody PBR lights/cameras unchanged;41 visible mesh IDs including inherited empty placeholders; one root-granted child,5.5GiB15s/2GiB/600s/CPU2 unchanged.'])
    c.validate_spec(spec); bank = c.bank_path(a.bank); c.require(not bank.exists(),'Previous assigned bank immutable')
    bank.mkdir(parents=True); c.write_new(bank/'SPEC.json',spec)
    freeze = dict(schema='lord_r39_eevee_motion_freeze/1',spec_sha256=c.sha(bank/'SPEC.json'),
        recipes={str(path):c.sha(path) for path in extra},binaries=prior['binaries'],input_hashes=c.input_hashes(spec),
        unique_phases=PHASES,output_frames=8,owned_monitor=str(MONITOR),launch_gate=prior['launch_gate'],
        affinity_source=prior['affinity_source'],resource_policy=prior['resource_policy'],native_saves=0,native_solves=0,
        export_allowed=False,diagnostic_pose_only=True,provisional_stage1_bound=True)
    c.write_new(bank/'FREEZE.json',freeze); c.verify_bank(a.bank)
    print(json.dumps(dict(bank=a.bank,freeze_sha256=c.sha(bank/'FREEZE.json'),images=24,native_launches=0),indent=2))


if __name__ == '__main__': main()
