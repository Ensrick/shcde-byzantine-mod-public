"""Bounded one-action Blender worker, with no window or persistent environment changes."""
import argparse
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import subprocess
import time

GIB = 1024 ** 3


class Memory(ctypes.Structure):
    _fields_ = [('size', wintypes.DWORD), ('load', wintypes.DWORD)] + [
        (key, ctypes.c_ulonglong) for key in ('physical', 'free', 'commit', 'commit_free', 'virtual', 'virtual_free', 'extra')]


class ProcessMemory(ctypes.Structure):
    _fields_ = [('size', wintypes.DWORD), ('faults', wintypes.DWORD)] + [
        (key, ctypes.c_size_t) for key in ('peak_ws', 'ws', 'peak_paged', 'paged', 'peak_nonpaged', 'nonpaged', 'page', 'peak_page', 'private')]


def memory():
    value = Memory()
    value.size = ctypes.sizeof(value)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(value)):
        raise ctypes.WinError()
    return value


def child_memory(child):
    value = ProcessMemory()
    value.size = ctypes.sizeof(value)
    if not ctypes.windll.psapi.GetProcessMemoryInfo(wintypes.HANDLE(int(child._handle)), ctypes.byref(value), value.size):
        if child.poll() is not None:
            return value
        raise ctypes.WinError()
    return value


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--blender', type=Path, required=True)
    parser.add_argument('--log', type=Path, required=True)
    parser.add_argument('--seconds', type=int, required=True, choices=(120, 900, 2400))
    parser.add_argument('args', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    initial = memory()
    if initial.free < 8 * GIB or initial.commit_free < 12 * GIB:
        raise SystemExit(f'Render admission refused: RAM {initial.free/GIB:.2f} GiB, commit {initial.commit_free/GIB:.2f} GiB')
    script = Path(__file__).with_name('export_native.py')
    command = [str(args.blender), '--background', '--factory-startup', '--disable-autoexec', '-t', '1',
               '--python-exit-code', '1', '--python', str(script), *args.args]
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1')
    start = time.monotonic()
    peak = 0
    lowest_ram, lowest_commit = initial.free, initial.commit_free
    with args.log.open('xb') as log:
        child = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, env=env,
                                 creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        try:
            while child.poll() is None:
                capacity, used = memory(), child_memory(child)
                lowest_ram, lowest_commit = min(lowest_ram, capacity.free), min(lowest_commit, capacity.commit_free)
                peak = max(peak, used.peak_ws, used.peak_page)
                if capacity.free < 5 * GIB or capacity.commit_free < 8 * GIB or peak > 4 * GIB:
                    raise RuntimeError(f'Memory floor or owned-worker cap reached: free RAM {capacity.free/GIB:.2f} GiB, '
                                       f'commit {capacity.commit_free/GIB:.2f} GiB, peak {peak/GIB:.2f} GiB')
                if time.monotonic() - start >= args.seconds:
                    raise TimeoutError('Owned-worker time limit reached')
                time.sleep(.25)
        finally:
            if child.poll() is None:
                child.terminate()
                child.wait(timeout=20)
            metrics = dict(exit_code=child.returncode, seconds=round(time.monotonic() - start, 2),
                           worker_peak_bytes=peak, lowest_ram_bytes=lowest_ram, lowest_commit_bytes=lowest_commit)
            args.log.with_suffix('.metrics.json').write_text(json.dumps(metrics, indent=2) + '\n', encoding='utf8')
            print(json.dumps(metrics), flush=True)
    raise SystemExit(child.returncode)


if __name__ == '__main__':
    main()
