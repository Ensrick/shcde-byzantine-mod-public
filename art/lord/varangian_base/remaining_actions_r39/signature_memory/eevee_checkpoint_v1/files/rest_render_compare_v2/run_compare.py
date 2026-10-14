"""Specific four-image comparison launcher. Importing never launches Blender."""
import argparse
import ast
import ctypes
import datetime
import hashlib
import importlib.util
import json
import math
import os
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

OWN = Path(__file__).resolve().parent
FREEZE = OWN/'FREEZE.json'
STATUS = 'COMPLETE FOUR REVIEW-ONLY ENGINE COMPARISON IMAGES; VISUAL REVIEW PENDING'


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path, value):
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2, allow_nan=False); stream.write('\n')
        stream.flush(); os.fsync(stream.fileno())


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec); sys.modules[name] = result
    spec.loader.exec_module(result)
    return result


def verify(expected):
    assert sha(FREEZE) == expected, 'Immutable comparison freeze changed'
    freeze = json.loads(FREEZE.read_text())
    for path, digest in freeze['dependencies'].items():
        assert sha(path) == digest, ('Frozen input changed', path)
    return freeze


def clean_resource(record):
    assert record['exit_code'] == 0, 'Owned child did not exit cleanly'
    assert not any(record.get(key) for key in ('termination', 'monitor_failure', 'exception_cleanup_owned_child_stopped')), 'Recorded resource/monitor stop cannot pass'
    minimum = record['minimum_available_ram_gib_observed']
    assert record['memory_samples'] > 0 and isinstance(minimum, (float, int)) and math.isfinite(minimum) and minimum >= 2, 'Complete finite live reserve observations required'


def completed(out, freeze, expected, grant, common):
    assert not (out/'FAILURE.json').exists(), 'Native refusal retained'
    result = json.loads((out/'RESULTS.json').read_text())
    assert result['status'] == STATUS and result['source_sha256'] == freeze['source_sha256']
    assert result['freeze_sha256'] == expected and result['resource_grant'] == grant
    assert result['native_saves'] == result['native_solves'] == 0 and result['complete_motion_clip'] is False and result['export_allowed'] is False
    assert result['phases'] == freeze['phases'] and result['images'] == 4 and result['actual_source_unchanged'] is True
    assert result['limits'] == freeze['limits'] and len(result['rows']) == 4
    expected_pairs = {(engine['id'], phase) for engine in freeze['engines'] for phase in freeze['phases']}
    assert {(row['engine']['id'], row['phase']) for row in result['rows']} == expected_pairs
    expected_evidence = {'NATIVE_ENTRY.json', 'INTENT.json', 'CONTEXT.json'} | {engine+'/'+f'frame_{phase}.json' for engine, phase in expected_pairs}
    assert set(result['evidence_sha256']) == expected_evidence
    for name, digest in result['evidence_sha256'].items():
        assert sha(out/name) == digest, ('Durable receipt differs', name)
    entry = json.loads((out/'NATIVE_ENTRY.json').read_text())
    assert entry['source_sha256'] == freeze['source_sha256'] and entry['freeze_sha256'] == expected and entry['resource_grant'] == grant
    intent = json.loads((out/'INTENT.json').read_text())
    assert intent['source_sha256'] == freeze['source_sha256'] and intent['freeze_sha256'] == expected and intent['phases'] == freeze['phases']
    assert intent['view'] == freeze['view'] and intent['dimensions'] == [480, 576] and intent['source_fps'] == 60
    assert set(intent['observations']) == set(intent['framing']) == set(intent['source_guards']) == {str(phase) for phase in freeze['phases']}
    for row in result['rows']:
        engine = next(engine for engine in freeze['engines'] if engine['id'] == row['engine']['id'])
        phase = row['phase']; path = out/engine['id']/f'frame_{phase}.png'
        assert row['engine'] == engine and Path(row['path']).resolve() == path.resolve()
        assert row == json.loads(path.with_suffix('.json').read_text()) and sha(path) == row['sha256']
        assert row['view'] == freeze['view'] and row['source_elapsed_seconds'] == (phase-240)/60
        assert row['material_guard_exact'] is True and row['actor_and_rig_fingerprint'] == intent['observations'][str(phase)]['actual_geometry_and_rigs_sha256']
        assert all(math.isfinite(row[key]) and row[key] >= 0 for key in ['render_and_write_seconds', 'validation_seconds'])
        dimensions, metadata = common.png_info(path)
        assert dimensions == (480, 576) and path.stat().st_size < common.MAX_BYTES and metadata == row['metadata']
        assert Path(metadata['File']).resolve() == Path(freeze['source']).resolve() and int(metadata['Frame']) == phase
        assert metadata['Camera'] == 'R39 '+freeze['view']
        assert metadata['Note'] == 'R39 REVIEW ONLY '+engine['id']+' samples='+str(engine['samples'])+' source='+freeze['source_sha256']
        settings = row['actual_engine_settings']
        assert settings['engine'] == engine['engine'] and settings['samples'] == engine['samples']
        if engine['engine'] == 'CYCLES':
            assert int(metadata['cycles.ViewLayer.samples']) == 8 and settings['cycles_device'] == 'GPU' and settings['cycles_denoiser'] == 'OPTIX'
            assert settings['cycles_use_denoising'] is True and settings['cycles_denoising_use_gpu'] is True
            assert settings['cycles_compute_device_type'] == 'CUDA' and settings['cycles_seed'] == 0 and settings['cycles_animated_seed'] is False
            assert row['actual_cycles_devices'] and all('3080 Ti' in name for name in row['actual_cycles_devices'])
        else:
            assert settings['raytracing'] is False
            backend = row['actual_eevee_backend']
            assert '3080' in backend['renderer'] and 'NVIDIA' in backend['vendor'].upper()
    return {'results_sha256': sha(out/'RESULTS.json'), 'images': 4, 'visual_review': 'PENDING', 'adoption': False}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--expected-freeze-sha256', required=True)
    parser.add_argument('--resource-grant', required=True)
    args = parser.parse_args()
    assert os.name == 'nt' and args.resource_grant.strip(), 'Explicit root Windows exclusive grant required'
    freeze = verify(args.expected_freeze_sha256)
    common = load('_rest_compare_media_common', Path(freeze['media'])/'common.py')
    common.verify_bank(freeze['baseline_bank'])
    out = Path(freeze['out']); job = out.parent/(out.name+'_dispatch')
    assert not out.exists() and not job.exists() and out.parent.is_dir(), 'Fresh root-prepared paths required'
    job.mkdir()
    monitor = load('_rest_compare_owned', freeze['owned_process'])
    gate = load('_rest_compare_gate', freeze['launch_gate'])
    # Reuse exactly the already native-tested original-handle affinity function.
    tree = ast.parse(Path(freeze['affinity_source']).read_text())
    nodes = [node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in ('ProcessMemory', 'child_resources')]
    assert len(nodes) == 2
    namespace = dict(ctypes=ctypes, wintypes=wintypes)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), freeze['affinity_source'], 'exec'), namespace)
    record = dict(status='PRELAUNCH', freeze_sha256=args.expected_freeze_sha256, resource_grant=args.resource_grant,
                  source=freeze['source'], source_sha256=freeze['source_sha256'], native_launches=0,
                  started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  startup_floor_gib=5.5, sustained_seconds=15, startup_wall_seconds=300,
                  live_floor_gib=2, child_wall_seconds=300, poll_seconds=.5, threads=2, priority='BelowNormal')
    api = monitor.Windows(); gate_start = time.monotonic(); code = 1
    try:
        # One shared startup deadline; input verification cannot reuse an older gate.
        gate.post_validation_gate(api, gate_start, record)
        verify(args.expected_freeze_sha256); common.verify_bank(freeze['baseline_bank'])
        gate.post_validation_gate(api, gate_start, record)
        command = [freeze['blender'], '--factory-startup', '--background', freeze['source'], '--threads', '2',
                   '--python-exit-code', '1', '--python', str(OWN/'compare_render.py'), '--',
                   '--expected-freeze-sha256', args.expected_freeze_sha256, '--resource-grant', args.resource_grant]
        record['command'] = command
        holder = {}
        with (job/'stdout.log').open('xb') as stdout, (job/'stderr.log').open('xb') as stderr, (job/'MEMORY.jsonl').open('x', encoding='utf-8') as observations:
            def factory():
                child = subprocess.Popen(command, cwd=freeze['repo'], stdout=stdout, stderr=stderr,
                                         creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
                holder['child'] = child
                return child
            def started(actual):
                # Callback is inside monitor_owned's cleanup-protected ownership.
                record['cpu_affinity_mask'] = namespace['child_resources'](holder['child'], set_affinity=True)
                write(job/'STARTED.json', {**record, **actual})
                print('REST COMPARE OWNED PID', actual['owned_pid'], flush=True)
            def sample(row):
                observations.write(json.dumps(row, allow_nan=False)+'\n'); observations.flush()
            monitor.monitor_owned(factory, api, freeze['blender'], api.now(), started, sample,
                                  wall_seconds=300, reserve_gib=2, poll_seconds=.5, outcome=record)
        # Bind exactly the immutable launch hash after child exit, before success.
        verify(args.expected_freeze_sha256); common.verify_bank(freeze['baseline_bank'])
        clean_resource(record)
        assert 'REST COMPARE COMPLETE 4 images; no clip/export/acceptance' in (job/'stdout.log').read_text(errors='replace')
        record['completed_output'] = completed(out, freeze, args.expected_freeze_sha256, args.resource_grant, common)
        record['status'] = 'PASS FOUR NEW GUARDED COMPARISON PNGS; VISUAL REVIEW/ADOPTION PENDING'
        code = 0
    except BaseException as error:
        record.update(status='REFUSED/INCOMPLETE', error=repr(error))
    record['caller_exit_code'] = code
    write(job/'COMPLETED.json', record)
    print(json.dumps(record, allow_nan=False), flush=True)
    raise SystemExit(code)


if __name__ == '__main__':
    main()
