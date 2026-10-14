"""External safe dispatcher; exact frozen renderer/bank are never modified."""
from pathlib import Path
import argparse
import json
import subprocess
import sys
import time
import uuid

ADAPTER = Path(__file__).resolve().parent
OWN = ADAPTER.parent / 'guarded_dispatch_r1'
MONITOR = OWN.parents[1] / 'cloth_pipeline/dispatch_v5'
SUPPORT = OWN.parent / 'keep_door_contract'
sys.path[:0] = [str(MONITOR), str(SUPPORT), str(OWN), str(OWN.parent)]
from common import BLENDER, read, sha, write_new, require, verify_bank, unique_phases
from owned_process import Windows, monitor_owned
from run_support_v2 import resource_passed
from launch_gate_media_v3 import post_validation_gate


def verify_dispatcher():
    freeze = read(OWN / 'FREEZE_V3.json')
    for path, digest in freeze['inputs'].items():
        require(sha(path) == digest, 'External dispatcher input changed: ' + path)
    for path, digest in read(ADAPTER / 'FREEZE.json')['inputs'].items():
        require(sha(path) == digest, 'Missing-first derivative input changed: ' + path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--bank', required=True)
    parser.add_argument('--renderer', choices=('render_missing_first_v1.py',), required=True)
    parser.add_argument('--resource-grant', required=True)
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    require(bool(args.resource_grant.strip()), 'Need explicit root native resource grant')
    verify_dispatcher()
    bank, spec, freeze = verify_bank(args.bank)
    require(args.bank == 'inspection_body_v6_source_v4' and args.resume, 'Missing-first dispatcher is inspection-resume only')
    original_renderer = OWN.parent / 'render_v3.py'
    require(str(original_renderer) in freeze['recipes'] and sha(original_renderer) == freeze['recipes'][str(original_renderer)],
            'Original bank renderer authority changed')
    renderer = ADAPTER / args.renderer
    require(sha(renderer) == read(ADAPTER / 'FREEZE.json')['inputs'][str(renderer)], 'Missing-first renderer is not separately frozen')
    dispatcher_sha = sha(ADAPTER / 'FREEZE.json')
    job = bank / ('guarded_dispatch_' + uuid.uuid4().hex)
    job.mkdir(parents=True, exist_ok=False)
    record = {'status': 'WAITING FOR ROOT-GRANTED RAM GATE', 'resource_grant': args.resource_grant,
              'bank': str(bank), 'bank_freeze_sha256': sha(bank / 'FREEZE.json'),
              'dispatcher_freeze_sha256': dispatcher_sha, 'source_sha256': spec['scene']['sha256'],
              'renderer_sha256': sha(renderer), 'original_renderer_sha256': sha(original_renderer),
              'original_dispatcher_freeze_sha256': sha(OWN / 'FREEZE_V3.json'),
              'native_launches': 0, 'native_saves': 0, 'native_solves': 0,
              'policy': {'launch_gib': 5.5, 'stable_seconds': 15, 'gate_seconds': 300,
                         'reserve_gib': 2, 'bound_seconds': 900, 'threads': 2},
              'memory_limitations': 'Cleared retained-handle monitor records actual OS peak working set and sampled private bytes; OS peak commit is not available in this unchanged helper.'}
    write_new(job / 'INPUTS.json', record)
    api = Windows()
    gate_start = time.monotonic()
    code = 1
    try:
        stable = None
        print('R39 external media dispatcher waiting for sustained5.5GiB/15s gate', job, flush=True)
        while True:
            free = api.ram()
            now = time.monotonic()
            stable = (stable if stable is not None else now) if free >= 5.5 else None
            if stable is not None and now - stable >= 15:
                break
            require(now - gate_start < 300, 'Media RAM gate held; no native child')
            time.sleep(.5)
        verify_dispatcher()
        require(sha(ADAPTER / 'FREEZE.json') == dispatcher_sha, 'Dispatcher freeze changed during gate')
        verify_bank(args.bank)
        require(sha(bank / 'FREEZE.json') == record['bank_freeze_sha256'], 'Bank changed during gate')
        free = post_validation_gate(api, gate_start, record)
        command = [str(BLENDER), '--background', '-t', '2', '--factory-startup', spec['scene']['path'],
                   '--python-exit-code', '1', '--python', str(renderer), '--', '--bank', args.bank]
        if args.resume:
            command.append('--resume')
        record.update(command=command, available_gib_at_launch=free)
        launch_filetime = api.now()
        with (job / 'blender.log').open('x', encoding='utf-8') as log, (job / 'MEMORY.jsonl').open('x', encoding='utf-8') as trace:
            def factory():
                return subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT,
                                        creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            def started(observation):
                write_new(job / 'RUN.json', {**record, **observation, 'launch_filetime': launch_filetime})
                print('R39 exact retained-handle media child', observation['owned_pid'], flush=True)
            def sampled(row):
                trace.write(json.dumps(row, allow_nan=False) + '\n')
                trace.flush()
            monitor_owned(factory, api, command[0], launch_filetime, started, sampled,
                          wall_seconds=900, reserve_gib=2, poll_seconds=.5, clock=time.monotonic, outcome=record)
        require(resource_passed(record, wall_seconds=900), 'Native media resource/exit contract refused')
        verify_dispatcher()
        verify_bank(args.bank)
        require(sha(ADAPTER / 'FREEZE.json') == dispatcher_sha and
                sha(bank / 'FREEZE.json') == record['bank_freeze_sha256'], 'Frozen authority changed')
        result = read(bank / 'RENDER.json')
        phases = unique_phases(spec)
        require(result['spec_sha256'] == sha(bank / 'SPEC.json') and
                result['intent_sha256'] == sha(bank / 'INTENT.json') and
                result['source_sha256'] == spec['scene']['sha256'] and
                result['unique_phases'] == phases and set(result['views']) == set(spec['views']) and
                result['expected_unique_phases_per_view'] == len(phases) and
                result['expected_output_frames_per_view'] == len(spec['frames']) and
                all(len(rows) == len(phases) for rows in result['views'].values()) and
                result['native_saves'] == result['native_solves'] == 0,
                'Native renderer actual complete-bank contract refused')
        record.update(status='COMPLETE NATIVE BANK; PIXEL/ARTISTIC REVIEW PENDING',
                      complete_native_bank_contract=True, frozen_inputs_unchanged=True,
                      render_receipt_sha256=sha(bank / 'RENDER.json'))
        code = 0
    except BaseException as error:
        record.update(status='REFUSED/INCOMPLETE; ORIGINAL BANK/PIXELS PRESERVED', failure=repr(error),
                      complete_native_bank_contract=False)
        code = 1
    finally:
        record.update(caller_exit_code=code, elapsed_with_gate_seconds=time.monotonic() - gate_start,
                      child_cleanup_authority='Unchanged cleared original-retained-handle cloth dispatch_v5 monitor')
        try:
            write_new(job / 'COMPLETE.json', record)
        except BaseException as error:
            print('R39 media receipt I/O refused after exact owned child cleanup', repr(error), json.dumps(record), flush=True)
            raise
    print('R39 external media completion', record['status'], code, job, flush=True)
    return code


if __name__ == '__main__':
    raise SystemExit(main())
