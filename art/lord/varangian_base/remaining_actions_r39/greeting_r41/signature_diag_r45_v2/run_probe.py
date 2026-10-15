"""Run three read-only history signatures through the original owned-process guard."""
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
SOURCE_SHA = 'dd831b45d6faffe68bd80f83342df0ca5d9cb3d6aa95a00931ed56cfd3005d06'
CANDIDATE_SHA = '03bb307c939d519e7c86ad53e0ffaeddaca6e5599d6db91d7cffb4a5997b2dad'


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
    out = Path(spec['out']).resolve()
    path = out / 'DIAGNOSTIC.json'
    receipt = json.loads(path.read_text(encoding='utf-8'))
    assert receipt['schema'] == 'lord_r45_signature_diagnostic/1'
    assert receipt['status'] == 'COMPLETE_READ_ONLY_SIGNATURE_DIAGNOSTIC'
    actual_freeze = dict(path=spec['_actual_freeze'], sha256=spec['_actual_freeze_sha256'])
    assert receipt['native_freeze'] == actual_freeze
    for key, source_path, digest in [('source', spec['source'], SOURCE_SHA),
                                     ('candidate', spec['candidate_scene'], CANDIDATE_SHA)]:
        ref = receipt[key]
        assert set(ref) == {'path', 'sha256'}
        assert Path(ref['path']).resolve() == Path(source_path).resolve()
        assert ref['sha256'] == digest and sha(source_path) == digest
    assert receipt['expected_signature'] == spec['expected_signature']
    assert spec['expected_signature']['sha256'] == '4ca840134041213a1f8c735e46d5ea4c33e37f4079aab3f86afe75a2d827acbd'
    for key in ('expected_signature', 'actual_signature', 'armature_details', 'diff'):
        ref = receipt[key]
        assert set(ref) == {'path', 'sha256'} and sha(ref['path']) == ref['sha256']
        if key != 'expected_signature':
            assert Path(ref['path']).resolve().parent == out
    assert Path(receipt['actual_signature']['path']).resolve() == out / 'ACTUAL_SIGNATURE.json'
    assert type(receipt['raw_equal']) is bool and type(receipt['canonical_equal']) is bool
    expected = json.loads(Path(receipt['expected_signature']['path']).read_text(encoding='utf-8'))
    actual = json.loads(Path(receipt['actual_signature']['path']).read_text(encoding='utf-8'))
    assert receipt['canonical_equal'] is (actual == expected)
    assert not receipt['raw_equal'] or receipt['canonical_equal']
    labels = ('fresh0', 'after49_5_to0', 'after282_to0')
    snapshots = receipt['snapshots']
    assert isinstance(snapshots, list) and len(snapshots) == 3
    assert [row['label'] for row in snapshots] == list(labels)
    canonical_results = []
    for row in snapshots:
        assert set(row) == {'label', 'frame_history', 'actual_signature', 'armature_details', 'diff', 'raw_equal', 'canonical_equal'}
        assert row['frame_history'] == {'fresh0': [0], 'after49_5_to0': [49.5, 0], 'after282_to0': [282, 0]}[row['label']]
        suffix = '' if row['label'] == 'fresh0' else '_' + row['label']
        for key, stem in (('actual_signature', 'ACTUAL_SIGNATURE'),
                          ('armature_details', 'ARMATURE_DETAILS'), ('diff', 'DIFF')):
            ref = row[key]
            assert isinstance(ref, dict) and set(ref) == {'path', 'sha256'}
            assert Path(ref['path']).resolve() == out / (stem + suffix + '.json')
            assert sha(ref['path']) == ref['sha256']
            if row['label'] == 'fresh0':
                assert ref == receipt[key]
        assert type(row['raw_equal']) is bool and type(row['canonical_equal']) is bool
        snapshot = json.loads(Path(row['actual_signature']['path']).read_text(encoding='utf-8'))
        canonical_equal = snapshot == expected
        assert row['canonical_equal'] is canonical_equal
        assert not row['raw_equal'] or row['canonical_equal']
        diff = json.loads(Path(row['diff']['path']).read_text(encoding='utf-8'))
        assert type(diff['raw_equal']) is bool and type(diff['canonical_equal']) is bool
        assert diff['raw_equal'] is row['raw_equal'] and diff['canonical_equal'] is row['canonical_equal']
        if row['label'] == 'fresh0':
            assert row['raw_equal'] is receipt['raw_equal'] and row['canonical_equal'] is receipt['canonical_equal']
        canonical_results.append(canonical_equal)
    assert type(receipt['all_snapshots_canonical_equal']) is bool
    assert receipt['all_snapshots_canonical_equal'] is all(canonical_results)
    assert receipt['source_candidate_unchanged'] is True
    assert receipt['no_save'] is True and receipt['no_render'] is True
    return dict(path=str(path), sha256=sha(path), candidate=receipt['candidate'],
                raw_equal=receipt['raw_equal'], canonical_equal=receipt['canonical_equal'],
                all_snapshots_canonical_equal=receipt['all_snapshots_canonical_equal'],
                status='READ_ONLY_DIAGNOSTIC_COMPLETE; ANIMATION_PASS_NOT_ASSERTED')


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
    assert args.work.resolve() == Path(spec['resource_work']).resolve()
    spec['_actual_freeze'] = str(args.freeze.resolve())
    spec['_actual_freeze_sha256'] = args.freeze_sha256
    assert spec['source_sha256'] == SOURCE_SHA
    assert sha(MONITOR) == MONITOR_SHA and sha(GATE) == spec['gate_sha256']
    assert spec['runner_sha256'] == sha(__file__)
    assert Path(spec['runner']).resolve() == Path(__file__).resolve()
    contracts = {str(args.freeze): args.freeze_sha256, str(MONITOR): MONITOR_SHA,
                 str(GATE): spec['gate_sha256'], str(Path(__file__)): sha(__file__),
                 str(Path(spec['source'])): SOURCE_SHA,
                 str(Path(spec['candidate_scene'])): CANDIDATE_SHA}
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
               '--python-exit-code', '1', '--python', str(OWN / 'probe.py'), '--', str(args.freeze)]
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
                print('R45 read-only signature diagnostic started', value['owned_pid'], flush=True)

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
        state['status'] = 'COMPLETE READ ONLY SIGNATURE DIAGNOSTIC; ANIMATION PASS NOT ASSERTED'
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
