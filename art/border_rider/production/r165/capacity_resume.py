"""Wait for spare RAM and resume only a proven memory-guard stop.

Partial attempts are moved intact into this revision's ignored archive, with
hashes. Their pixels are never adopted as a finished receipt. Other failures
stop for review. Nothing here controls a foreign process or writes game files.
"""
import argparse
import ctypes
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

import run_bank as bank

O, R, S, W = bank.O, bank.R, bank.S, bank.W


def pid_live(pid):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
    kernel.OpenProcess.restype = ctypes.c_void_p
    # An exited process object can stay open while Popen/another observer holds
    # a handle. Object existence is not evidence that its worker is running.
    handle = kernel.OpenProcess(0x00100000, False, int(pid))  # SYNCHRONIZE
    if handle:
        kernel.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        kernel.WaitForSingleObject.restype = ctypes.c_ulong
        kernel.CloseHandle.argtypes = [ctypes.c_void_p]
        try:
            status = kernel.WaitForSingleObject(handle, 0)
            if status == 0:  # WAIT_OBJECT_0: terminated, including retained handles
                return False
            if status == 258:  # WAIT_TIMEOUT: still executing
                return True
            raise RuntimeError('Worker termination state unknown; refuse its outputs')
        finally:
            kernel.CloseHandle(handle)
    if ctypes.get_last_error() == 87:
        return False
    raise RuntimeError('Worker existence unknown; refuse to touch its outputs')


def archive_capacity_stop(state):
    assert state['state'] == 'stopped-needs-review'
    assert 'CAPACITY STOP:' in state.get('error', ''), 'Only a proven live-memory guard stop may resume'
    assert not pid_live(state['worker_pid']), 'Original export worker is still alive'
    if state.get('child_pid'):
        assert not pid_live(state['child_pid']), 'Original native child is still alive'
    name, stage = state['stage'].split('/')
    assert name in {r['id'] for r in json.loads((O / 'plan.json').read_bytes())['actions']}
    category = dict(raw='raw', finish='finished', pack='atlas', semantic='semantic')[stage]
    source = (S / '_work' / category / name).resolve()
    assert source.is_relative_to((S / '_work' / category).resolve())
    dest = (W / 'capacity_stops' / (name + '_' + stage + '_' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))).resolve()
    assert dest.is_relative_to((W / 'capacity_stops').resolve())
    dest.mkdir(parents=True, exist_ok=False)
    files = {p.relative_to(source).as_posix(): bank.sha(p) for p in source.rglob('*') if p.is_file()} if source.exists() else {}
    for filename in ['progress.json', 'worker_stdout.txt', 'worker_stderr.txt', 'worker_launch.json']:
        if (W / filename).exists():
            shutil.copyfile(W / filename, dest / filename)
    log = R / state['log']
    assert log.resolve().is_relative_to((W / 'logs').resolve())
    shutil.copyfile(log, dest / 'stage_log.txt')
    # Same-volume atomic rename, after resolved source/destination checks above.
    # No deletion, scene edit, stale-pixel reuse or foreign output sweep occurs.
    if source.exists():
        source.rename(dest / 'partial')
    receipt = dict(state=state, files=files, archive=dest.relative_to(R).as_posix(),
                   scope='Preserved failed partial attempt; never a completed action or reused render')
    bank.save(dest / 'receipt.json', receipt)
    return receipt


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--blender', required=True, type=Path)
    a = parser.parse_args()
    plan = json.loads((O / 'plan.json').read_bytes())
    floor = plan['resume_free_memory_bytes']
    deadline = time.monotonic() + plan['capacity_wait_limit_seconds']
    record = dict(schema='border-rider-r165-capacity-queue/1', worker_pid=os.getpid(),
                  started_utc=bank.utc(), attempts=0, capacity_archives=[], installed=False,
                  required_available_memory_bytes=floor, stable_seconds=plan['capacity_stable_seconds'])

    def status(**values):
        record.update(values, updated_utc=bank.utc())
        bank.save(W / 'resume_status.json', record)

    try:
        previous = json.loads((W / 'progress.json').read_bytes())
        record['capacity_archives'].append(archive_capacity_stop(previous)['archive'])
        for attempt in range(1, plan['capacity_retry_limit'] + 1):
            stable_from = None
            while True:
                now = time.monotonic()
                if now > deadline:
                    raise RuntimeError('Capacity wait expired; completed actions and archived partials preserved')
                free = bank.free_memory()
                stable_from = (stable_from or now) if free >= floor else None
                stable = now - stable_from if stable_from is not None else 0
                status(state='waiting-for-capacity', available_memory_bytes=free,
                       consecutive_capacity_seconds=round(stable, 1), export_worker_pid=None)
                if stable >= plan['capacity_stable_seconds']:
                    break
                time.sleep(5)
            bank.check_frozen(plan)
            with (W / 'worker_stdout.txt').open('w', encoding='utf-8') as stdout, (W / 'worker_stderr.txt').open('w', encoding='utf-8') as stderr:
                with subprocess.Popen([sys.executable, str(O / 'run_bank.py'), '--blender', str(a.blender)],
                                      cwd=R, stdout=stdout, stderr=stderr,
                                      creationflags=0x08000000 | 0x00004000) as child:
                    status(state='export-worker-running', attempts=attempt, export_worker_pid=child.pid)
                    code = child.wait()
            state = json.loads((W / 'progress.json').read_bytes())
            if code == 0:
                assert state['state'] == 'export-complete-awaiting-review'
                receipt = json.loads((O / 'EXPORT_RECEIPT.json').read_bytes())
                assert receipt['complete_actions'] == 29 and receipt['total_phase_facing_pairs'] == 13736
                status(state='export-complete-awaiting-review', export_worker_pid=None)
                return
            record['capacity_archives'].append(archive_capacity_stop(state)['archive'])
        raise RuntimeError('Capacity retries exhausted; preserved outputs need review')
    except BaseException as error:
        status(state='stopped-needs-review', error=type(error).__name__ + ': ' + str(error), export_worker_pid=None)
        raise


if __name__ == '__main__':
    main()
