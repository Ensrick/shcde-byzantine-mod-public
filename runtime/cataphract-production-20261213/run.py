"""Supervise the Cataphract production render. One Blender at a time, no game writes.

py -3 run.py --ref <commit> [--only ACTION] [--max-frames N] [--once]

Machine rule 2026-12-14 (global CLAUDE.md, CPU and RAM limits): a job this size runs
only while the owner is away from the PC, through repos/.machine-limits/limits.py, and
ends when the owner returns. This replaces "may render while the PC is in use".
Desktop protection: below-normal priority, two render threads, a commit cap on the Job,
start only with 9.8 GiB physical RAM free, soft stop (finish the frame, close
cleanly) below 6 GiB or when the game starts, immediate stop below 4.5 GiB. With a
game open or the owner back: immediate stop below 6 GiB, and 40 seconds at most for the soft stop.
Create <bank>/STOP to stop by hand. Restarting resumes from the last saved frame.
"""
import argparse, ctypes, json, os, subprocess, sys, time
from ctypes import wintypes
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BANK = ROOT / '_work/cataphract-full-variants-20261028/production_20261213'
FROZEN = ROOT / 'art/cataphract/production/full_variants_20261028'
LIMITS = ROOT.parent / '.machine-limits/limits.py'
sys.path.insert(0, str(LIMITS.parent))
import limits  # noqa: E402
BLENDER = 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
GIB = 2**30
START_FREE, SOFT_FREE, HARD_FREE, COMMIT_FREE = 9.8 * GIB, 6 * GIB, 4.5 * GIB, 8 * GIB
JOB_BYTES = 10 * GIB
PEAK_GB = 7  # Death scenes, measured 6.7 GiB for everything inside the Job.
QUIET_SECONDS = 180  # Games that open and close in a row would end each run while it loads.
GAME_GRACE_SECONDS = 40  # Finished frames are already saved; closing Blender can hold its memory for longer.
GAMES = {'stronghold crusader definitive edition.exe', 'skyrimse.exe', 'k2.exe'}
k32 = ctypes.WinDLL('kernel32', use_last_error=True)


class Memory(ctypes.Structure):
    _fields_ = [('length', wintypes.DWORD), ('load', wintypes.DWORD)] + [
        (n, ctypes.c_ulonglong) for n in ('total', 'free', 'commit_total', 'commit_free', 'v1', 'v2', 'v3')]


class Basic(ctypes.Structure):
    _fields_ = [('t1', ctypes.c_longlong), ('t2', ctypes.c_longlong), ('flags', wintypes.DWORD),
                ('min_ws', ctypes.c_size_t), ('max_ws', ctypes.c_size_t), ('active', wintypes.DWORD),
                ('affinity', ctypes.c_size_t), ('priority', wintypes.DWORD), ('scheduling', wintypes.DWORD)]


class Extended(ctypes.Structure):
    _fields_ = [('basic', Basic), ('io', ctypes.c_ulonglong * 6), ('process_limit', ctypes.c_size_t),
                ('job_limit', ctypes.c_size_t), ('peak_process', ctypes.c_size_t), ('peak_job', ctypes.c_size_t)]


k32.CreateJobObjectW.restype = wintypes.HANDLE
k32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
k32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
k32.QueryInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p]
k32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
k32.CloseHandle.argtypes = [wintypes.HANDLE]


def memory():
    value = Memory()
    value.length = ctypes.sizeof(value)
    if not k32.GlobalMemoryStatusEx(ctypes.byref(value)):
        raise ctypes.WinError(ctypes.get_last_error())
    return value.free, value.commit_free


def make_job():
    """Kill-on-close, so a dead supervisor never leaves a render behind."""
    job = k32.CreateJobObjectW(None, None)
    info = Extended()
    # commit cap | kill on close | priority class. The launcher sets the cores.
    info.basic.flags = 0x200 | 0x2000 | 0x20
    info.basic.priority = 0x4000
    info.job_limit = JOB_BYTES
    if not job or not k32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info)):
        raise ctypes.WinError(ctypes.get_last_error())
    return job


def peak(job):
    info = Extended()
    k32.QueryInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info), None)
    return info.peak_job


def running(names):
    out = subprocess.run(['tasklist', '/fo', 'csv', '/nh'], capture_output=True, text=True, errors='replace',
                         creationflags=subprocess.CREATE_NO_WINDOW).stdout.lower()
    return next((name for name in names if '"' + name + '"' in out), None)


def say(text):
    line = datetime.now().isoformat(timespec='seconds') + ' ' + text
    print(line, flush=True)
    with (BANK / 'run.log').open('a', encoding='utf-8') as stream:
        stream.write(line + '\n')


def status(**value):
    temp = BANK / 'STATUS.json.new'
    temp.write_text(json.dumps(dict(value, utc=time.time(), supervisor=os.getpid()), indent=1), encoding='utf-8')
    for _ in range(20):  # The status page may have the file open for a moment.
        try:
            os.replace(temp, BANK / 'STATUS.json')
            return
        except PermissionError:
            time.sleep(.05)


def wait_for_room():
    told, closed = None, None
    while True:
        if (BANK / 'STOP').exists():
            return False
        free, commit = memory()
        busy = running(sorted(GAMES) + ['blender.exe'])
        reason = (busy + ' is open') if busy else (
            'waiting for memory' if free < START_FREE or commit < JOB_BYTES + COMMIT_FREE else None)
        if busy in GAMES:
            closed = time.monotonic()
        elif reason is None and closed is not None and time.monotonic() - closed < QUIET_SECONDS:
            reason = 'a game just closed, waiting three minutes'
        if reason is None:
            reason = '; '.join(limits.gate(PEAK_GB, away_only=True)[3]) or None
        if reason is None:
            return True
        status(state='WAITING', reason=reason, free_bytes=free)
        kind = ''.join(c for c in reason if not c.isdigit())
        if kind != told:
            say(f'{reason} ({free / GIB:.1f} GiB free)')
            told = kind
        time.sleep(20)


def attempt(action, ref, frames, extra):
    run = BANK / 'runs' / (datetime.now().strftime('%Y%m%dT%H%M%S') + '_' + action)
    run.mkdir(parents=True)
    env = dict(os.environ, CAT_JOB_BYTES=str(JOB_BYTES), OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='2',
               PYTHONDONTWRITEBYTECODE='1', TEMP=str(run), TMP=str(run))
    command = [sys.executable, '-B', str(LIMITS), 'run', '--ram', str(PEAK_GB), '--away-only', '--', BLENDER, '--background', '--factory-startup', '-t', '2', '--python-exit-code', '1',
               '--python', str(HERE / 'worker.py'), '--', '--action', action, '--bank', str(BANK),
               '--run', str(run), '--source-ref', ref, '--max-frames', str(frames), *extra]
    job = make_job()
    started, reason, lowest, checked, game, opened = time.monotonic(), None, 1 << 62, 0., None, None
    with (run / 'worker.log').open('wb') as output:
        child = subprocess.Popen(command, cwd=ROOT, env=env, stdin=subprocess.DEVNULL, stdout=output,
                                 stderr=subprocess.STDOUT,
                                 creationflags=subprocess.CREATE_NO_WINDOW | 0x4000)
        try:
            if not k32.AssignProcessToJobObject(job, int(child._handle)):
                raise ctypes.WinError(ctypes.get_last_error())
            while child.poll() is None:
                free, commit = memory()
                lowest = min(lowest, free)
                now = time.monotonic()
                if now - checked > 5:
                    checked = now
                    game = 'game opened' if running(GAMES) else 'owner is back' if limits.owner() == 'here' else None
                    opened = (opened or now) if game else None
                    status(state='RENDERING', action=action, run=run.name, free_bytes=free, lowest_bytes=lowest,
                           stopping=reason)
                if opened and (free < SOFT_FREE or now - opened > GAME_GRACE_SECONDS):
                    reason = game + ', ended at once'
                    child.kill()
                    break
                if free < HARD_FREE or commit < 4 * GIB:
                    reason = 'hard memory stop'
                    child.kill()
                    break
                soft = (game if game else 'low memory' if free < SOFT_FREE else
                        'STOP file' if (BANK / 'STOP').exists() else None)
                if soft and reason is None:
                    reason = soft
                    (run / 'STOP').touch()
                    say(f'{action}: {soft}, finishing the current frame ({free / GIB:.1f} GiB free)')
                time.sleep(.5)
            child.wait(timeout=60)
        finally:
            used = peak(job)
            k32.CloseHandle(job)  # Ends anything still inside the Job.
    if child.returncode == 75 and reason is None:
        reason = 'refused by the machine limits'
        time.sleep(60)
    result = dict(action=action, exit_code=child.returncode, reason=reason, seconds=time.monotonic() - started,
                  peak_job_gib=used / GIB, lowest_free_gib=lowest / GIB)
    (run / 'RESULT.json').write_text(json.dumps(result, indent=1), encoding='utf-8')
    say(json.dumps(result))
    return result


def done_frames(action):
    path = BANK / action / 'progress.json'
    return json.loads(path.read_text(encoding='utf-8'))['phases_done'] if path.exists() else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--ref', required=True)
    parser.add_argument('--only')
    parser.add_argument('--max-frames', type=int, default=64)
    parser.add_argument('--once', action='store_true')
    args, extra = parser.parse_known_args()
    ref = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', args.ref + '^{commit}'], text=True).strip()
    for path in (HERE / 'worker.py', HERE / 'run.py'):
        blob = subprocess.check_output(['git', '-C', str(ROOT), 'show', ref + ':' + path.relative_to(ROOT).as_posix()])
        if path.read_bytes().replace(b'\r\n', b'\n') != blob.replace(b'\r\n', b'\n'):
            raise SystemExit('Commit the runner first: ' + path.name)
    BANK.mkdir(parents=True, exist_ok=True)
    gate = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File',
                           str(ROOT.parent / '.storage-maintenance/Invoke-AIStorageMaintenance.ps1'), '-Mode',
                           'FreeSpace', '-ProtectPath', str(BANK), '-RequiredGiB', '45'],
                          capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    if gate.returncode:
        raise SystemExit('Not enough disk space: ' + gate.stdout.decode(errors='replace')[-400:])
    actions = [a for a in json.loads((FROZEN / 'inputs.json').read_text(encoding='utf-8-sig'))['actions']
               if args.only in (None, a['action'])]
    if not actions:
        raise SystemExit('Unknown action')
    failures = 0
    for item in actions:
        name = item['action']
        while not (BANK / name / 'receipt.json').exists():
            if not wait_for_room():
                say('stopped by STOP file')
                return 0
            before = done_frames(name)
            result = attempt(name, ref, args.max_frames, extra)
            if args.once:
                return 0 if result['exit_code'] == 0 else 1
            if result['exit_code'] and result['reason'] is None:
                failures = failures + 1 if done_frames(name) == before else 1
                if failures >= 3:  # The same frame failed three times: needs a look, not a retry loop.
                    status(state='FAILED', action=name, run=result)
                    say(f'{name} failed three times without progress; stopped')
                    return 1
            else:
                failures = 0
    status(state='DONE')
    say('All requested actions are complete.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
