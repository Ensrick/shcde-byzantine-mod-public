"""Freeze eight actual G79 assigned-pose checkpoints, preserving its failed receipt."""
import argparse
import ast
import copy
import json
from pathlib import Path
from adapter import OWN,UNIT,OLD,PROBE,ROOT,BASE,RESET,MONITOR,MONITOR_SHA,MODEL_SHA,PHASES,CODE,c


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('producer_freeze','failed_receipt'):
        p.add_argument('--'+name.replace('_','-'),type=Path,required=True)
        p.add_argument('--'+name.replace('_','-')+'-sha256',required=True)
    p.add_argument('--bank',default='assigned_keyposes_v1'); a = p.parse_args()
    deps = {}
    for name in ('producer_freeze','failed_receipt'):
        path = getattr(a,name).resolve(); digest = getattr(a,name+'_sha256')
        c.require(c.sha(path) == digest,'Original failed evidence changed'); deps[str(path)] = digest
    producer = c.read(a.producer_freeze); failure = c.read(a.failed_receipt)
    c.require(producer['source_sha256'] == MODEL_SHA and failure['frozen_capture_sha256'] == a.producer_freeze_sha256
              and failure['status'].startswith('FAILED'),'Exact failed G79 producer/source required; never a passed actor')
    c.require(c.sha(producer['source']) == MODEL_SHA,'Approved current model changed')
    deps[producer['source']] = MODEL_SHA
    source_meta = Path(producer['out'])/'ORIGINAL_SOURCE_PRE_FIT.json'
    metadata = c.read(source_meta); c.require(metadata['source_sha256'] == MODEL_SHA and len(metadata['raw']) == 13,
                                             'Actual original13surface metadata required')
    deps[str(source_meta)] = c.sha(source_meta); checkpoints = {}
    for phase in PHASES:
        path = Path(producer['out'])/'fit_checkpoints'/f'phase_{int(phase):03d}.json'; row = c.read(path)
        c.require(row['frame'] == int(phase) and set(row['pose_values']) == {'body','arms'}
                  and len(row['geometry_keys']) == 13 and set(row['geometry_keys'].values()) == set(metadata['raw'])
                  and c.sha(row['geometry']) == row['geometry_sha256'],'Actual complete captured assigned pose required')
        deps[str(path)] = c.sha(path); deps[row['geometry']] = row['geometry_sha256']; checkpoints[str(phase)] = str(path)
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
    spec.update(id='greeting_assigned_pose_diagnostic',purpose='diagnostic_source_donor',expected_action=None,
        assigned_checkpoints=checkpoints,assigned_original_metadata=str(source_meta),pose_assignment_only=True,
        failed_producer_receipt=str(a.failed_receipt.resolve()),producer_freeze=str(a.producer_freeze.resolve()),
        reset_authority=str(RESET),scene=dict(path=producer['source'],sha256=MODEL_SHA),
        expected_visible_meshes=41,cape_status='body_only_diagnostic',cape_object=None,cape_authorities={},
        actor_authorities=deps,timing_authorities={str(a.producer_freeze.resolve()):a.producer_freeze_sha256},check_authorities=assets,
        source_action_range=[0,282],source_duration_seconds=4.7,source_scene_fps=60,unique_source_phases=8,
        review_endpoint_hold_seconds=0,looping=False,duration_seconds=8/30,
        frames=[dict(scene_frame=phase,elapsed_seconds=index/30,note='FAILED G79 assigned pose, not saved actor/motion playback') for index,phase in enumerate(PHASES)],
        limitations=['INTERNAL CAPELESS ASSIGNED-POSE DIAGNOSTIC ONLY. G79 failed before actor save; its failed original evidence is retained and bound.',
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
        export_allowed=False,diagnostic_pose_only=True,failed_producer_preserved=True)
    c.write_new(bank/'FREEZE.json',freeze); c.verify_bank(a.bank)
    print(json.dumps(dict(bank=a.bank,freeze_sha256=c.sha(bank/'FREEZE.json'),images=24,native_launches=0),indent=2))


if __name__ == '__main__': main()
