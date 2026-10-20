"""Resume the frozen R164 base bank, with one hidden native worker and no install.

Every completed action is independently receipted. An interrupted partial action
is preserved and refused, not silently reused. Only this worker's Popen handle
may be stopped by its memory guard. Other sessions/processes are never touched.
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

O = Path(__file__).resolve().parent
R = O.parents[3]
S = O.parent / 'r164'
W = O / '_work'
sys.path.insert(0, str(S))
import export_support as ex

GiB = 1024 ** 3


def sha(p):
    with Path(p).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def save(p, value):
    temp = p.with_suffix(p.suffix + '.tmp')
    temp.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    os.replace(temp, p)


class Memory(ctypes.Structure):
    _fields_ = [('length', ctypes.c_ulong), ('load', ctypes.c_ulong),
                ('total', ctypes.c_ulonglong), ('available', ctypes.c_ulonglong),
                ('totalPage', ctypes.c_ulonglong), ('availablePage', ctypes.c_ulonglong),
                ('totalVirtual', ctypes.c_ulonglong), ('availableVirtual', ctypes.c_ulonglong),
                ('extended', ctypes.c_ulonglong)]


def free_memory():
    value = Memory()
    value.length = ctypes.sizeof(value)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(value)):
        raise OSError('Cannot read actual available physical memory')
    return value.available


def check_frozen(plan):
    for rel, digest in plan['recipe_hashes'].items():
        assert sha(R / rel) == digest, 'Frozen recipe changed: ' + rel
    for row in plan['actions']:
        assert sha(R / row['candidate']) == row['candidate_sha256'], 'Approved source changed: ' + row['id']


def update(record, **values):
    record.update(values, updated_utc=utc())
    save(W / 'progress.json', record)


def launch(command, label, state, plan, native=False):
    check_frozen(plan)
    if plan.get('storage_preflight_script'):
        # Production assets, not disposable art reviews. Explicit FreeSpace
        # guard accounts for the current C: reserve and whole export peak.
        output = R / plan['storage_output_directory']
        guard = R.parent / plan['storage_preflight_script']
        checked = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass',
                                  '-File', str(guard), '-Mode', 'FreeSpace', '-ProtectPath', str(output),
                                  '-RequiredGiB', str(plan['storage_peak_gib'])], capture_output=True, text=True)
        assert checked.returncode == 0, 'STORAGE PREFLIGHT REFUSED: ' + checked.stdout[-1600:] + checked.stderr[-600:]
        update(state, storage_checked_utc=utc(), storage_peak_gib=plan['storage_peak_gib'],
               storage_output_directory=plan['storage_output_directory'])
    command = list(command)
    if native and plan.get('native_factory_startup'):
        command.insert(1, '--factory-startup')
    if native and plan.get('native_python_bootstrap'):
        at = command.index('--python')
        command[at:at] = ['--python', R / plan['native_python_bootstrap']]
    assert shutil.disk_usage(S).free >= plan['minimum_free_disk_bytes'], 'Disk reserve reached; no next process'
    start_wait = time.monotonic()
    launch_floor = plan['launch_free_memory_bytes'] if native else plan.get('auxiliary_launch_free_memory_bytes', plan['launch_free_memory_bytes'])
    while free_memory() < launch_floor:
        update(state, state='waiting-for-memory', stage=label, child_pid=None,
               available_memory_bytes=free_memory())
        if time.monotonic() - start_wait > 900:
            raise RuntimeError(f'CAPACITY BLOCKED: {launch_floor / GiB:g} GiB launch floor not available for 15 minutes')
        time.sleep(5)
    log = W / 'logs' / (label.replace('/', '_') + '.txt')
    started = time.monotonic()
    env = dict(os.environ, OMP_NUM_THREADS='2', OPENBLAS_NUM_THREADS='2', MKL_NUM_THREADS='2',
               DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false', DOTNET_GENERATE_ASPNET_CERTIFICATE='false')
    if plan.get('temporary_directory'):
        temporary = R / plan['temporary_directory']
        temporary.mkdir(parents=True, exist_ok=True)
        assert temporary.drive == (R / plan['storage_output_directory']).drive, 'A second temp volume requires its own storage guard'
        env.update(TEMP=str(temporary), TMP=str(temporary))
    minimum_memory = free_memory()
    with log.open('w', encoding='utf-8') as stream:
        with subprocess.Popen([str(x) for x in command], cwd=R, env=env,
                              stdout=stream, stderr=subprocess.STDOUT,
                              creationflags=0x08000000 | 0x00004000) as child:
            update(state, state='running', stage=label, child_pid=child.pid,
                   log=log.relative_to(R).as_posix(), stage_started_utc=utc())
            reason = None
            while child.poll() is None:
                memory = free_memory()
                minimum_memory = min(minimum_memory, memory)
                if memory < plan['live_free_memory_reserve_bytes']:
                    reason = 'CAPACITY STOP: available RAM fell below 2 GiB reserve'
                if shutil.disk_usage(S).free < plan['minimum_free_disk_bytes']:
                    reason = 'STORAGE STOP: working disk reserve reached; partial output preserved'
                if time.monotonic() - started > (2400 if native else 1800):
                    reason = 'Stage exceeded its bounded runtime; raw output preserved'
                if reason:
                    child.terminate()
                    try:
                        child.wait(timeout=15)
                    except subprocess.TimeoutExpired:
                        child.kill()
                        child.wait(timeout=15)
                    break
                update(state, elapsed_stage_seconds=round(time.monotonic() - started, 1),
                       available_memory_bytes=memory, stage_min_available_memory_bytes=minimum_memory)
                time.sleep(2)
            code = child.returncode
    entry = dict(stage=label, log=log.relative_to(R).as_posix(), exit_code=code,
                 elapsed_seconds=round(time.monotonic() - started, 2),
                 minimum_available_memory_bytes=minimum_memory, stop_reason=reason)
    state['processes'].append(entry)
    update(state, child_pid=None)
    assert code == 0 and reason is None, f'{label}: {reason or "process failed"}; see preserved {log.name}'
    print('STAGE COMPLETE', label, entry['elapsed_seconds'], 'seconds', flush=True)


def semantic_receipt(row):
    folder = S / '_work/semantic' / row['id']
    path = folder / 'frames.json'
    if not path.exists():
        return None
    receipt = json.loads(path.read_bytes())
    assert not receipt['complete'] and receipt.get('semantic_wrapper_sha256') == sha(S / 'semantic_probe.py')
    assert receipt['input_sha256'] == row['candidate_sha256']
    assert receipt['inputs_sha256'] == sha(S / 'inputs.json')
    assert receipt['exporter_sha256'] == sha(S / 'render.py')
    actual = {(f['phase_index'], f['horse_facing']) for f in receipt['frames']}
    assert actual == {(i, f) for i in range(row['samples']) for f in row['facings']}
    return receipt


def full_audit(plan, state):
    import numpy as np
    from PIL import Image
    rows = []
    for row in plan['actions']:
        name = row['id']
        raw = ex.raw_receipt(S / '_work/raw' / name, row, sha(S / 'render.py'), sha(S / 'inputs.json'))
        finished = ex.finished_receipt(S / '_work/finished' / name, S / '_work/raw' / name / 'frames.json', sha(S / 'finish.py'))
        packed = ex.packed_receipts(S / '_work/atlas' / name, S / '_work/finished' / name / 'frames.json', row['samples'] * 8)
        semantic = semantic_receipt(row)
        assert raw and finished and packed and semantic, name
        pixels = []
        for f in semantic['frames']:
            image = S / '_work/semantic' / name / f['images']['lower']['path']
            assert sha(image) == f['images']['lower']['sha256']
            with Image.open(image) as im:
                a = np.array(im.convert('RGBA'))
            upper = int(((a[:, :, 0] > 128) & (a[:, :, 2] < 64) & (a[:, :, 3] > 32)).sum())
            lower = int(((a[:, :, 2] > 128) & (a[:, :, 0] < 64) & (a[:, :, 3] > 32)).sum())
            assert upper == 0 and lower > 0, (name, f['key'], upper, lower)
            pixels.append(dict(phase=f['phase_index'], facing=f['horse_facing'], upper_pixels=upper, lower_pixels=lower))
        rows.append(dict(action=name, source_sha256=row['candidate_sha256'],
                         raw_receipt_sha256=sha(S / '_work/raw' / name / 'frames.json'),
                         finished_receipt_sha256=sha(S / '_work/finished' / name / 'frames.json'),
                         semantic_receipt_sha256=sha(S / '_work/semantic' / name / 'frames.json'),
                         atlas_receipt_sha256=[sha(S / '_work/atlas' / name / layer / 'manifest.json') for layer in ('lower', 'upper')],
                         lower_semantic_frames=pixels))
        update(state, state='auditing', stage=name + '/pixel-audit', audited_actions=len(rows))
    audit = dict(schema='border-rider-r165-full-layer-audit/1', checked_utc=utc(),
                 source_commit=plan['source_commit'], inputs_sha256=sha(S / 'inputs.json'),
                 exporter_sha256=sha(S / 'render.py'), complete_bank=True,
                 producer_plan_sha256=sha(O / 'plan.json'), recipe_hashes=plan['recipe_hashes'],
                 complete_actions=len(rows), upper_pixels_in_lower=0,
                 total_phase_facing_pairs=sum(len(r['lower_semantic_frames']) for r in rows),
                 actions=rows, appearance='Bay/ChiRho only', variants_exported=False,
                 source_approvals_preserved=True, installed=False,
                 acceptance='Full offline export audit only; visual review/staging/install/live acceptance separate')
    assert len(rows) == 29
    check_frozen(plan)
    save(S / 'layer-audit.json', audit)
    save(O / 'EXPORT_RECEIPT.json', audit)
    return audit


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--blender', required=True, type=Path)
    parser.add_argument('--plan', type=Path, default=O / 'plan.json')
    a = parser.parse_args()
    plan = json.loads(a.plan.read_bytes())
    assert a.blender.is_file()
    W.mkdir(exist_ok=True)
    (W / 'logs').mkdir(exist_ok=True)
    lock = W / 'worker.lock'
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.write(fd, str(os.getpid()).encode())
    os.close(fd)
    state = dict(schema='border-rider-r165-progress/1', worker_pid=os.getpid(), started_utc=utc(),
                 source_commit=plan['source_commit'], completed_actions=[], processes=[],
                 expected_actions=29, expected_phase_facing_pairs=13736, installed=False)
    update(state, state='preflight', child_pid=None)
    try:
        check_frozen(plan)
        if shutil.disk_usage(S).free < plan['required_start_free_disk_bytes']:
            raise RuntimeError('Insufficient disk for measured export plus reserve')
        # Finish the16 relative shots first, then all other approved base actions.
        actions = sorted(plan['actions'], key=lambda r: (not r['id'].startswith(('standing_aim_', 'moving_aim_')), r['id']))
        for row in actions:
            name = row['id']
            rawdir = S / '_work/raw' / name
            raw = ex.raw_receipt(rawdir, row, sha(S / 'render.py'), sha(S / 'inputs.json'))
            if not raw:
                assert not rawdir.exists() or not any(rawdir.iterdir()), 'Unreceipted partial raw preserved: ' + name
                launch([a.blender, '-b', '-t', '2', '--python-exit-code', '13', '--python', S / 'render.py', '--', name], name + '/raw', state, plan, True)
                assert ex.raw_receipt(rawdir, row, sha(S / 'render.py'), sha(S / 'inputs.json'))
            finishdir = S / '_work/finished' / name
            if not ex.finished_receipt(finishdir, rawdir / 'frames.json', sha(S / 'finish.py')):
                assert not finishdir.exists() or not any(finishdir.iterdir()), 'Partial finish preserved: ' + name
                launch([sys.executable, S / 'finish.py', name], name + '/finish', state, plan)
            if not ex.packed_receipts(S / '_work/atlas' / name, finishdir / 'frames.json', row['samples'] * 8):
                launch([sys.executable, S / 'pack.py', name], name + '/pack', state, plan)
            if not semantic_receipt(row):
                semdir = S / '_work/semantic' / name
                assert not semdir.exists() or not any(semdir.iterdir()), 'Partial semantic preserved: ' + name
                launch([a.blender, '-b', '-t', '2', '--python-exit-code', '13', '--python', S / 'semantic_probe.py', '--', name], name + '/semantic', state, plan, True)
            assert semantic_receipt(row)
            state['completed_actions'].append(name)
            update(state, state='action-complete', stage=name, completed_phase_facing_pairs=sum(
                x['samples'] * 8 for x in plan['actions'] if x['id'] in state['completed_actions']))
            print('ACTION COMPLETE', name, len(state['completed_actions']), '/29', flush=True)
        audit = full_audit(plan, state)
        check_frozen(plan)
        update(state, state='export-complete-awaiting-review', stage='complete', child_pid=None,
               audit=O.joinpath('EXPORT_RECEIPT.json').relative_to(R).as_posix(),
               total_pairs=audit['total_phase_facing_pairs'])
        print('FULL BASE EXPORT COMPLETE; no installation or live acceptance', flush=True)
    except BaseException as error:
        update(state, state='stopped-needs-review', error=type(error).__name__ + ': ' + str(error), child_pid=None)
        raise
    finally:
        if lock.exists() and lock.read_text() == str(os.getpid()):
            lock.unlink()


if __name__ == '__main__':
    main()
