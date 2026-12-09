"""One low-priority CPU child with memory, desktop reserve and time guards."""
import argparse
import ctypes as ct
from ctypes import wintypes as wt
import json
import os
from pathlib import Path
import subprocess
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


def launch_allowed(available_physical, available_commit):
    gb = 1024 ** 3
    return available_physical >= 18 * gb and available_commit >= 22 * gb


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--seconds', type=int, default=1200)
    p.add_argument('--preflight-only', action='store_true')
    p.add_argument('command', nargs=argparse.REMAINDER)
    a = p.parse_args()
    cmd = a.command[1:] if a.command[:1] == ['--'] else a.command
    assert (cmd or a.preflight_only) and 1 <= a.seconds <= 2400
    a.out.mkdir(parents=True, exist_ok=False)
    gb = 1024 ** 3
    start = memory()
    report = dict(command=cmd, max_child_bytes=6 * gb, minimum_free_physical=12 * gb,
                  minimum_free_commit=16 * gb, cpu_threads=2, seconds_limit=a.seconds,
                  initial_free_physical=start.free_phys, initial_free_commit=start.free_page,
                  required_launch_physical=18 * gb, required_launch_commit=22 * gb,
                  child_launched=False)
    if not launch_allowed(start.free_phys, start.free_page):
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
    environment.update(OMP_NUM_THREADS='2', OPENBLAS_NUM_THREADS='2', MKL_NUM_THREADS='2')
    started = time.monotonic()
    peak_rss = peak_private = 0
    reason = None
    with (a.out / 'producer.log').open('w', encoding='utf-8') as log:
        child = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=environment,
                                 creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        report.update(pid=child.pid, child_launched=True)
        (a.out / 'started.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        try:
            while child.poll() is None:
                counters = Counters()
                counters.cb = ct.sizeof(counters)
                assert ct.windll.psapi.GetProcessMemoryInfo(wt.HANDLE(int(child._handle)), ct.byref(counters), ct.sizeof(counters))
                peak_rss = max(peak_rss, counters.rss)
                peak_private = max(peak_private, counters.private)
                current = memory()
                if max(counters.rss, counters.private) > 6 * gb:
                    reason = 'Child memory cap exceeded'
                elif current.free_phys < 12 * gb or current.free_page < 16 * gb:
                    reason = 'Desktop memory reserve crossed'
                elif time.monotonic() - started > a.seconds:
                    reason = 'Wall time cap exceeded'
                if reason:
                    child.kill()
                    break
                time.sleep(.25)
        finally:
            if child.poll() is None:
                child.kill()
            code = child.wait()
    report.update(exit_code=code, stop_reason=reason, elapsed_seconds=time.monotonic() - started,
                  peak_resident_bytes=peak_rss, peak_private_bytes=peak_private)
    (a.out / 'completed.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report))
    return 0 if code == 0 and reason is None else 1


if __name__ == '__main__':
    raise SystemExit(main())
