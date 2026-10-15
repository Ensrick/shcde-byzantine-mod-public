"""Continue complete greeting verification with explicit completed-witness reuse."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[5]
UNIT = OWN.parents[1]
MONITOR = UNIT / 'inspection/head_motion_review/terminal_grace/owned_process.py'
MONITOR_SHA = 'c43744a8cff3d0a6aa72c53158e184e2d753a2c755f93adc36e8b95e9d32be95'
GATE = UNIT / 'greeting/launch_gate_greeting_v10.py'


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def verify(mapping):
    assert mapping and all(sha(path) == digest for path, digest in mapping.items()), 'Frozen source changed'


def validate_resume_proof(spec,out,receipt,capture):
    reference=spec['resume_manifest'];assert sha(reference['path'])==reference['sha256']
    manifest=json.loads(Path(reference['path']).read_text(encoding='utf-8'))
    assert manifest['schema']=='lord_r43_failed_prefix_manifest/1'
    assert manifest['stage1_receipt']==spec['stage1_receipt'] and manifest['stage1_resource']==spec['stage1_resource']
    count=manifest['completed_callbacks'];assert type(count) is int and 0<count<565
    verify(manifest['authorities'])
    final_authorities={Path(p).resolve():h for p,h in receipt['authorities'].items()}
    inherited={Path(p).resolve():h for p,h in manifest['authorities'].items()}
    inherited[Path(reference['path']).resolve()]=reference['sha256']
    assert all(final_authorities.get(p)==h for p,h in inherited.items()),'Final actor omits inherited prefix provenance'
    path=out/'PREFIX_RESUME_PROOF.json';proof=json.loads(path.read_text(encoding='utf-8'))
    assert proof['schema']=='lord_r43_stage2_prefix_resume/1'
    assert proof['status']=='COMPLETE_PREFIX_PARITY_AND_565_DOMAIN; MODEL_RESOURCE_GATES_SEPARATE'
    assert proof['manifest']==reference and proof['failed_producer']==manifest['failed_resource']
    assert proof['failed_producer']['status'].startswith('FAILED')
    assert proof['fresh_geometry_samples']==proof['fresh_nonphysical_guard_callbacks']==565
    assert proof['exact_parity_rows']==proof['reused_completed_critical_witnesses']==count
    assert proof['fresh_critical_callbacks']==565-count and proof['range']==[0,282] and proof['step']==.5
    for key,filename in [('prefix_parity','PREFIX_PARITY.json'),('completed_marker','CALLBACK_COMPLETE_PREFIX.json')]:
        ref=proof[key];expected=out/'geometry'/filename
        assert Path(ref['path']).resolve()==expected.resolve() and sha(expected)==ref['sha256']
        assert receipt['authorities'][str(expected.resolve())]==ref['sha256']
    parity=json.loads((out/'geometry/PREFIX_PARITY.json').read_text(encoding='utf-8'))
    assert parity['manifest']==reference and len(parity['rows'])==count
    for i,row in enumerate(parity['rows']):
        assert row['index']==i and row['frame']==i/2
        assert all(row[k] is True for k in ['all_surface_topology_exact','full_body_arm_joints_basis_mace_exact','original_nonphysical_guards_rechecked'])
    marker=json.loads((out/'geometry/CALLBACK_COMPLETE_PREFIX.json').read_text(encoding='utf-8'))
    assert marker['schema']=='lord_r43_callback_complete_prefix/1' and marker['manifest']==reference
    assert marker['completed_rows']==565 and marker['last']==282 and marker['step']==.5 and marker['half_quality_failures']==0
    assert marker['reused_completed_critical_witnesses']==count and marker['fresh_critical_callbacks']==565-count
    stages=receipt['stages'];assert stages['failed_prefix_reuse']==count and stages['fresh_critical_keyed_samples']==565-count
    assert stages['prefix_resume']['manifest']==reference and stages['prefix_resume']['old_producer_status']==manifest['failed_resource']['status']
    assert Path(stages['proof']['path']).resolve()==path.resolve() and stages['proof']['sha256']==sha(path)
    assert receipt['authorities'][str(path.resolve())]==sha(path)
    captured=capture['input']['prefix_resume']
    assert captured['old_producer_status']==manifest['failed_resource']['status']
    assert captured['manifest']==reference and captured['fresh_geometry_samples']==captured['fresh_nonphysical_guard_callbacks']==565
    assert captured['reused_completed_critical_witnesses']==count and captured['fresh_critical_callbacks']==565-count
    return dict(path=str(path),sha256=sha(path),reused_completed_critical_witnesses=count,fresh_critical_callbacks=565-count)


def completed(spec):
    out = Path(spec['out'])
    path = out / 'ACTOR.json'
    receipt = json.loads(path.read_text(encoding='utf-8'))
    cloth = OWN.parent / 'cloth'
    sys.path.insert(0, str(cloth))
    checker = load('_r41_actor_strict_receipt', cloth / 'prepare_case.py')
    action = checker.validate_actor_receipt(receipt, path)
    assert receipt['source']['sha256'] == spec['source_sha256']
    assert Path(receipt['source']['path']).resolve() == Path(spec['source']).resolve()
    assert Path(action['actor_scene']).resolve() == Path(spec['candidate_scene']).resolve()
    assert receipt['native_freeze']['sha256'] == spec['_actual_freeze_sha256']
    assert Path(receipt['native_freeze']['path']).resolve() == Path(spec['_actual_freeze']).resolve()
    capture = json.loads((out / 'geometry/CAPTURE.json').read_text(encoding='utf-8'))
    assert capture['frames'] == capture['durable_actual_rows'] == 565
    assert capture['range'] == [0, 282] and capture['step'] == .5
    assert capture['input']['freeze_sha256'] == spec['_actual_freeze_sha256']
    assert capture['input']['source_sha256'] == spec['source_sha256']
    assert Path(capture['input']['source']).resolve() == Path(spec['source']).resolve()
    assert capture['input']['recipe_sha256'] == sha(OWN / 'stage2_resume.py')
    assert capture['action_curves_created'] and not capture['source_saved']
    assert not capture['candidate_saved'] and not capture['rendered']
    required = {'CONTACTS.json', 'ORIGINAL_SOURCE.json', 'POSES.json'}
    required.update(name + '.npz' for name in (
        'Lord_Mace', 'Lord_R12_Articulated_Lamellar_Skirt', 'Lord_R14_Lamellar_Torso',
        'Lord_R14_Waist_Cushion', 'Lord_R26_Rigid_Bracer_l', 'Lord_R26_Rigid_Bracer_r',
        'Lord_R30_Original_Closed_Hands', 'Lord_R30_Scale_lower_l', 'Lord_R30_Scale_lower_r',
        'Lord_R30_Scale_shoulder_r', 'Lord_R30_Scale_upper_l', 'Lord_R30_Scale_upper_r',
        'Male_Peasant_Legs'))
    assert set(capture['files']) == required
    assert set(capture['critical_files']) == set(spec['critical_file_names'])
    for suffix in ('json', 'npz'):
        assert {p.name for p in (Path(spec['stage1_receipt']['path']).parent / 'fit_checkpoints').glob('phase_*.' + suffix)} == {
            f'phase_{i:03}.{suffix}' for i in range(283)}
    assert {p.name for p in (out / 'critical_checks').glob('phase_*.json')} == {
        f'phase_{i:03}.json' for i in range(565)}
    prefix_path = out / 'geometry/COMPLETE_PREFIX.json'
    prefix = json.loads(prefix_path.read_text(encoding='utf-8'))
    assert prefix['observed_rows'] == 565 and prefix['last'] == 282 and prefix['step'] == .5
    assert prefix['keyed_action_sampling'] is True
    resume=validate_resume_proof(spec,out,receipt,capture)
    return dict(path=str(path), sha256=sha(path), candidate=receipt['candidate'],
                actual_keyed_half_samples=565, preservation=receipt['preservation'],
                prefix_sha256=sha(prefix_path),resume=resume)



def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--freeze', type=Path, required=True)
    parser.add_argument('--freeze-sha256', required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--resource-grant', required=True)
    args = parser.parse_args()
    assert args.resource_grant.strip() and not args.work.exists()
    assert sha(args.freeze) == args.freeze_sha256
    spec = json.loads(args.freeze.read_text(encoding='utf-8'))
    assert not Path(spec['out']).exists()
    spec['_actual_freeze']=str(args.freeze.resolve())
    spec['_actual_freeze_sha256']=args.freeze_sha256
    assert spec['source_sha256'] == 'dd831b45d6faffe68bd80f83342df0ca5d9cb3d6aa95a00931ed56cfd3005d06'
    assert sha(MONITOR) == MONITOR_SHA and sha(GATE) == spec['gate_sha256']
    assert spec['runner_sha256'] == sha(__file__)
    contracts = {str(args.freeze): args.freeze_sha256, str(MONITOR): MONITOR_SHA,
                 str(GATE): spec['gate_sha256'], str(Path(__file__)): sha(__file__)}
    verify(spec['sha256']); verify(contracts)
    args.work.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    monitor = load('_r41_capture_owned', MONITOR)
    gate = load('_r41_capture_gate', GATE)
    api = monitor.Windows()
    state = dict(status='RUNNING startup gate', resource_grant=args.resource_grant,
                 frozen_capture=str(args.freeze), frozen_capture_sha256=args.freeze_sha256,
                 native_launches=0, whole_job_bound_seconds=1200,
                 launch_floor_gib=5, sustained_seconds=15, startup_bound_seconds=300,
                 reserve_gib=2, cpu_threads=2, priority='BelowNormal')
    command = [spec['blender'], '--background', '--factory-startup', '-t', '2', spec['candidate_scene'],
               '--python-exit-code', '1', '--python', str(OWN / 'stage2_resume.py'), '--', str(args.freeze)]
    state['command'] = command
    outcome = {}
    try:
        gate.post_validation_gate(api, started, state)
        verify(spec['sha256']); verify(contracts)
        gate.post_validation_gate(api, started, state)
        verify(contracts)
        assert api.ram() >= 5 and time.monotonic()-started < 300
        write(args.work / 'GATE.json', state)
        with (args.work / 'blender.log').open('w', encoding='utf-8') as log, \
             (args.work / 'memory.jsonl').open('w', encoding='utf-8') as metrics:
            def publish_start(value):
                write(args.work / 'STARTED.json', value)
                print('R43 resumed saved greeting verification started', value['owned_pid'], flush=True)

            def publish_sample(value):
                metrics.write(json.dumps(value) + '\n'); metrics.flush()

            launch_filetime = api.now()

            def factory():
                assert api.ram() >= 5 and time.monotonic()-started < 300
                return subprocess.Popen(command, cwd=REPO, stdout=log, stderr=subprocess.STDOUT,
                                        creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW)

            monitor.monitor_owned(factory, api, spec['blender'], launch_filetime,
                                  publish_start, publish_sample, wall_seconds=1200-(time.monotonic()-started),
                                  reserve_gib=2, poll_seconds=.5, outcome=outcome)
        assert outcome['exit_code'] == 0 and not outcome.get('termination')
        assert not outcome.get('exception_cleanup_owned_child_stopped')
        assert outcome['minimum_available_ram_gib_observed'] >= 2
        verify(spec['sha256']); verify(contracts)
        state['completed_output'] = completed(spec)
        assert time.monotonic()-started < 1200
        state['status'] = 'COMPLETE RESUMED GREETING ACTOR; CLOTH AND MEDIA PENDING'
    except BaseException as exc:
        state.update(status='FAILED startup/native/resource/input/output gate', error=repr(exc))
        raise
    finally:
        state.update(native_outcome=outcome, native_launches=outcome.get('native_launches', 0),
                     elapsed_seconds=time.monotonic()-started)
        write(args.work / 'COMPLETE.json', state)
    print(json.dumps(dict(status=state['status'], output=state['completed_output'])), flush=True)


if __name__ == '__main__':
    main()
