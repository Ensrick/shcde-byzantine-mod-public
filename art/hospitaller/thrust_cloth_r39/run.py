"""One low-priority CPU child with memory, desktop reserve and time guards."""
import argparse
import ctypes as ct
from ctypes import wintypes as wt
import json
import os
from pathlib import Path
import subprocess
import sys
import time


class Memory(ct.Structure):
    _fields_ = [('length', wt.DWORD), ('load', wt.DWORD)] + [
        (name, ct.c_ulonglong) for name in
        ('total_phys', 'free_phys', 'total_page', 'free_page', 'total_virtual', 'free_virtual', 'extended')]


class Counters(ct.Structure):
    _fields_ = [('cb', wt.DWORD), ('faults', wt.DWORD)] + [
        (name, ct.c_size_t) for name in
        ('peak_rss', 'rss', 'peak_pool', 'pool', 'peak_nonpool', 'nonpool', 'commit', 'peak_commit', 'private')]


def memory():
    m = Memory()
    m.length = ct.sizeof(m)
    assert ct.windll.kernel32.GlobalMemoryStatusEx(ct.byref(m))
    return m


GIB = 2**30
RESERVE = 4 * GIB
RUNTIME = Path(__file__).resolve().parents[3] / 'runtime'
sys.path[:0] = [str(RUNTIME / name) for name in (
    'cataphract-low-memory-pilot-20261029', 'cataphract-export-speed-20261029')]
from supervise import Windows, conflicts
from profile_run import OwnedJob, system_probe


def launch_allowed(available_physical, available_commit, budget):
    return min(available_physical, available_commit) >= RESERVE + budget


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--seconds', type=int, default=1200)
    p.add_argument('--budget-mib', type=int, default=3072)
    p.add_argument('--preflight-only', action='store_true')
    p.add_argument('command', nargs=argparse.REMAINDER)
    a = p.parse_args()
    cmd = a.command[1:] if a.command[:1] == ['--'] else a.command
    assert (cmd or a.preflight_only) and 1 <= a.seconds <= 2400
    a.out.mkdir(parents=True, exist_ok=False)
    assert 1024 <= a.budget_mib <= 6144
    budget = a.budget_mib * 2**20
    api = Windows()
    start = memory()
    busy = conflicts(api.processes())
    report = dict(command=cmd, max_child_bytes=budget, minimum_free_physical=RESERVE,
                  minimum_free_commit=RESERVE, cpu_threads=2, seconds_limit=a.seconds,
                  initial_free_physical=start.free_phys, initial_free_commit=start.free_page,
                  required_launch_physical=RESERVE+budget, required_launch_commit=RESERVE+budget,
                  child_launched=False, competing_processes=busy)
    if not launch_allowed(start.free_phys, start.free_page, budget):
        report.update(state='BLOCKED', stop_reason='Desktop memory reserve unavailable; no child launched')
    elif a.preflight_only:
        report.update(state='PREFLIGHT_PASS', stop_reason=None)
    else:
        report.update(state='STARTING', stop_reason=None)
    (a.out / 'preflight.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    if report['state'] == 'BLOCKED' or a.preflight_only:
        (a.out / 'completed.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(report))
        return 2 if report['state'] == 'BLOCKED' else 0
    environment = os.environ.copy()
    environment.update(OMP_NUM_THREADS='2', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1')
    token = a.out.resolve() / 'admitted'
    bootstrap = (
        'from pathlib import Path\nimport time\n'
        'deadline = time.monotonic() + 15\n'
        f'while not Path({str(token)!r}).is_file():\n'
        '    if time.monotonic() > deadline: raise RuntimeError("Job admission timed out")\n'
        '    time.sleep(.05)\n'
    )
    index = cmd.index('--python')
    cmd[index:index] = ['--python-expr', bootstrap]
    started = time.monotonic()
    peak_rss = peak_private = 0
    minimum_free = start.free_phys
    reason = None
    with (a.out / 'producer.log').open('w', encoding='utf-8') as log:
        job = OwnedJob()
        limits = system_probe.ExtendedLimit()
        limits.BasicLimitInformation.LimitFlags = 0x2000 | 0x200
        limits.JobMemoryLimit = budget
        if not job.api.SetInformationJobObject(job.handle, 9, ct.byref(limits), ct.sizeof(limits)):
            job.close()
            raise OSError('Could not set owned Job memory cap')
        child = None
        try:
            child = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=environment,
                                     creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            job.assign(child)
            report.update(pid=child.pid, child_launched=True)
            (a.out / 'started.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
            token.touch()
            while child.poll() is None:
                counters = Counters()
                counters.cb = ct.sizeof(counters)
                if not ct.windll.psapi.GetProcessMemoryInfo(wt.HANDLE(int(child._handle)), ct.byref(counters), ct.sizeof(counters)):
                    if child.poll() is not None:
                        break
                    raise OSError('Owned child memory telemetry unavailable')
                peak_rss = max(peak_rss, counters.peak_rss)
                peak_private = max(peak_private, counters.peak_commit)
                current = memory()
                minimum_free = min(minimum_free, current.free_phys)
                now = time.monotonic()
                if min(current.free_phys, current.free_page) < RESERVE:
                    reason = 'Desktop memory reserve crossed'
                elif now - started > a.seconds:
                    reason = 'Wall time cap exceeded'
                if reason:
                    child.kill()
                    break
                time.sleep(.25)
        finally:
            if child is not None and child.poll() is None:
                child.kill()
            job.close()
            if child is not None:
                code = child.wait(timeout=15)
    report.update(state='COMPLETE' if code == 0 and reason is None else 'FAILED',
                  exit_code=code, stop_reason=reason, elapsed_seconds=time.monotonic() - started,
                  peak_resident_bytes=peak_rss, peak_commit_bytes=peak_private,
                  minimum_free_physical_observed=minimum_free, owned_job_closed=True)
    (a.out / 'completed.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report))
    return 0 if code == 0 and reason is None else 1


if __name__ == '__main__':
    raise SystemExit(main())
