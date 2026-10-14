"""Save a provisional greeting through the original owned handle; no565 claim."""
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


def completed(spec):
    out=Path(spec['out']);path=out/'PROVISIONAL.json'
    receipt=json.loads(path.read_text(encoding='utf-8'))
    assert receipt['schema']=='lord_r43_provisional_greeting/1'
    assert receipt['status']=='PROVISIONAL_SAVED_REOPENED; FULL565_CRITICAL_CLOTH_MEDIA_AUTHOR_PENDING'
    assert receipt['source']==dict(path=spec['source'],sha256=spec['source_sha256'])
    assert Path(receipt['candidate']['path']).resolve()==Path(spec['candidate_scene']).resolve()
    assert sha(receipt['candidate']['path'])==receipt['candidate']['sha256']
    assert receipt['clock']==dict(frame_start=0,frame_end=282,fps=60,fps_base=1)
    assert receipt['native_freeze']['sha256']==spec['_actual_freeze_sha256']
    assert Path(receipt['native_freeze']['path']).resolve()==Path(spec['_actual_freeze']).resolve()
    assert receipt['dense_samples']==283 and receipt['dense_temporal_failures']==receipt['source_fidelity_failures']==0
    assert receipt['actual_keyed_half_samples']==0 and receipt['saved_reopen'] is True
    assert receipt['arm_adaptation']==spec['arm_adaptation']=='paired_carry_left_amplitude0'
    active=receipt['active_actions'];assert len(active)==4
    assert active['Shared_Humanoid_CC0_Rig']['name']=='Lord_R41_Greeting_Body'
    assert active['Lord_R26_Original_Quaternius_Arm_Rig']['name']=='Lord_R41_Greeting_Arms'
    assert active['Shared_Humanoid_CC0_Rig']['slot'] and active['Lord_R26_Original_Quaternius_Arm_Rig']['slot']
    required=[Path(spec['_actual_freeze'])]+[out/name for name in (
        'ORIGINAL_STATIC_SIGNATURE.json','KEYED_STATIC_SIGNATURE.json','CURRENT_SOURCE_PROOF.json',
        'PAIRED_ENDPOINT_PROOF.json','SAVED_READBACK.json','ENTRY_BASES.json','SOURCE_CALIBRATION.json',
        'STATIC_PROTECTION.json','ORIGINAL_SOURCE_PRE_FIT.json','ARM_ADAPTATION_READBACK.json',
        'TEMPORAL_FAILURES.json','SOURCE_FIDELITY_FAILURES.json',
        'source_provenance/SOURCE_PROVENANCE.json','source_provenance/SOURCE_PROVENANCE.npz')]
    required += [out/'fit_checkpoints'/f'phase_{i:03}.{suffix}' for suffix in ('json','npz') for i in range(283)]
    assert {Path(p).resolve() for p in receipt['authorities']}=={p.resolve() for p in required},'Missing or unexpected provisional proof domain'
    verify(receipt['authorities'])
    for suffix in ('json','npz'):
        paths=sorted((out/'fit_checkpoints').glob('phase_*.'+suffix))
        assert [p.name for p in paths]==[f'phase_{i:03}.{suffix}' for i in range(283)]
        assert all(receipt['authorities'][str(p.resolve())]==sha(p) for p in paths)
    assert not (out/'ACTOR.json').exists(),'Provisional must not publish a complete actor receipt'
    return dict(path=str(path),sha256=sha(path),candidate=receipt['candidate'],actual_keyed_half_samples=0,
                status='PROVISIONAL saved/reopened; full565 critical, cloak and media pending')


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
    command = [spec['blender'], '--background', '--factory-startup', '-t', '2', spec['source'],
               '--python-exit-code', '1', '--python', str(OWN / 'stage1.py'), '--', str(args.freeze)]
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
                print('R43 provisional greeting native actor started', value['owned_pid'], flush=True)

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
        state['status'] = 'COMPLETE PROVISIONAL GREETING STAGE1; FULL565 CLOTH AND MEDIA PENDING'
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
