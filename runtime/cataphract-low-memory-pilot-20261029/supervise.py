"""One owned native pilot at a time, bounded resource monitoring, no desktop APIs."""
import argparse
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BLENDER = Path('C:/Program Files/Blender Foundation/Blender 4.4/blender.exe')
REVIEW = Path('C:/CodexArtReviews/byzantine-cataphract-low-memory-pilot-20261029')
EVIDENCE = ROOT / '_work/cataphract-full-variants-20261028/low_memory_pilot_20261029'
BANK = ROOT / '_work/cataphract-full-variants-20261028/bank_measured_pilot_1'


class Memory(ctypes.Structure):
    _fields_ = [('length', wintypes.DWORD), ('load', wintypes.DWORD)] + [
        (name, ctypes.c_ulonglong) for name in ['totalPhysical', 'availablePhysical', 'totalCommit',
                                             'availableCommit', 'totalVirtual', 'availableVirtual', 'extended']]


class Entry(ctypes.Structure):
    _fields_ = [('size', wintypes.DWORD), ('usage', wintypes.DWORD), ('pid', wintypes.DWORD),
                ('heap', ctypes.c_size_t), ('module', wintypes.DWORD), ('threads', wintypes.DWORD),
                ('parent', wintypes.DWORD), ('priority', wintypes.LONG), ('flags', wintypes.DWORD),
                ('name', wintypes.WCHAR * 260)]


class Counters(ctypes.Structure):
    _fields_ = [('size', wintypes.DWORD), ('faults', wintypes.DWORD)] + [
        (name, ctypes.c_size_t) for name in ['peak_ws', 'ws', 'peak_paged', 'paged', 'peak_nonpaged',
                                          'nonpaged', 'commit', 'peak_commit', 'private']]


class Windows:
    def __init__(self):
        self.k = ctypes.WinDLL('kernel32', use_last_error=True)
        self.k.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
        self.k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        self.k.Process32FirstW.argtypes = self.k.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(Entry)]
        self.k.CloseHandle.argtypes = [wintypes.HANDLE]
        self.k.SetProcessAffinityMask.argtypes = [wintypes.HANDLE, ctypes.c_size_t]
        self.ps = ctypes.WinDLL('psapi', use_last_error=True)
        self.ps.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]

    def memory(self):
        value = Memory()
        value.length = ctypes.sizeof(value)
        assert self.k.GlobalMemoryStatusEx(ctypes.byref(value))
        return value.availablePhysical, value.availableCommit

    def processes(self):
        handle = self.k.CreateToolhelp32Snapshot(2, 0)
        assert handle not in (None, ctypes.c_void_p(-1).value), 'Process census failed'
        rows = []
        try:
            value = Entry()
            value.size = ctypes.sizeof(value)
            ok = self.k.Process32FirstW(handle, ctypes.byref(value))
            assert ok, 'Process census unavailable'
            while ok:
                rows.append((value.pid, value.name))
                ok = self.k.Process32NextW(handle, ctypes.byref(value))
        finally:
            assert self.k.CloseHandle(handle)
        return rows

    def counters(self, child):
        value = Counters()
        value.size = ctypes.sizeof(value)
        assert ctypes.sizeof(value) == 80
        if not self.ps.GetProcessMemoryInfo(wintypes.HANDLE(int(child._handle)), ctypes.byref(value), value.size):
            if child.poll() is not None:
                return None
            raise OSError(ctypes.get_last_error(), 'Owned child counters unavailable')
        return {name: getattr(value, name) for name in ['ws', 'peak_ws', 'private', 'peak_commit']}


def conflicts(rows, owned=None):
    return [(pid, name) for pid, name in rows if pid != owned and
            (name.lower() == 'blender.exe' or name.lower().startswith(('stronghold crusader', 'shcde')))]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source-ref')
    parser.add_argument('--action', choices=['lance_walk', 'mace_walk'])
    parser.add_argument('--policy', choices=['prototype', 'cache-only'], default='prototype')
    parser.add_argument('--probe', action='store_true')
    parser.add_argument('--wait-seconds', type=int, default=900)
    args = parser.parse_args()
    api = Windows()
    physical, commit = api.memory()
    if args.probe:
        print(json.dumps({'physicalGiB': physical / 2**30, 'commitGiB': commit / 2**30,
                          'competingProcesses': conflicts(api.processes())}))
        return
    assert args.action and args.source_ref and 0 <= args.wait_seconds <= 1800
    scope = EVIDENCE / 'cache_only' if args.policy == 'cache-only' else EVIDENCE
    review_scope = REVIEW / 'cache_only' if args.policy == 'cache-only' else REVIEW / 'candidate'
    script = HERE / ('cache_pilot.py' if args.policy == 'cache-only' else 'pilot.py')
    minimum_physical, minimum_commit = (10, 12.5) if args.policy == 'cache-only' else (8.5, 12)
    scope.mkdir(parents=True, exist_ok=True)
    destination = scope / args.action
    assert not destination.exists(), 'Preserve prior pilot evidence'
    deadline = time.monotonic() + args.wait_seconds
    stable = 0
    while True:
        physical, commit = api.memory()
        busy = conflicts(api.processes())
        stable = stable + 1 if not busy and physical >= minimum_physical * 2**30 and commit >= minimum_commit * 2**30 else 0
        if stable >= 3:
            break
        if time.monotonic() >= deadline:
            raise RuntimeError('Pilot not launched: GPU/game busy or real resource admission unavailable')
        time.sleep(2)
    environment = dict(os.environ, PYTHONHASHSEED='0', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='2',
                       DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false', DOTNET_GENERATE_ASPNET_CERTIFICATE='false')
    command = [str(BLENDER), '--background', '--factory-startup', '-t', '2', '--python-exit-code', '1',
               '--python', str(script), '--', '--action', args.action, '--source-ref', args.source_ref,
               '--bank', str(BANK), '--out', str(review_scope / args.action), '--evidence', str(destination)]
    start = time.monotonic()
    job = {'source_ref': args.source_ref, 'action': args.action, 'policy': args.policy, 'argv': command, 'started': time.time(),
           'initialPhysicalBytes': physical, 'initialCommitBytes': commit, 'samples': 0,
           'minimumPhysicalBytes': physical, 'minimumCommitBytes': commit, 'peakResidentBytes': 0,
           'peakPrivateBytes': 0, 'peakCommitBytes': 0, 'failure': None}
    with (scope / (args.action + '.log')).open('xb') as stdout, (scope / (args.action + '.err')).open('xb') as stderr:
        child = subprocess.Popen(command, cwd=ROOT, env=environment, stdin=subprocess.DEVNULL, stdout=stdout,
                                 stderr=stderr, creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        job['pid'] = child.pid
        print('START owned pilot ' + json.dumps(job), flush=True)
        try:
            assert api.k.SetProcessAffinityMask(wintypes.HANDLE(int(child._handle)), 49152 if os.cpu_count() >= 16 else 3)
            with (scope / (args.action + '.samples.jsonl')).open('x', encoding='utf-8') as samples:
                while child.poll() is None:
                    physical, commit = api.memory()
                    counters = api.counters(child)
                    if counters is None:
                        break
                    sample = {'seconds': time.monotonic() - start, 'physical': physical, 'availableCommit': commit, **counters}
                    samples.write(json.dumps(sample) + '\n')
                    samples.flush()
                    job['samples'] += 1
                    job['minimumPhysicalBytes'] = min(job['minimumPhysicalBytes'], physical)
                    job['minimumCommitBytes'] = min(job['minimumCommitBytes'], commit)
                    job['peakResidentBytes'] = max(job['peakResidentBytes'], counters['peak_ws'])
                    job['peakPrivateBytes'] = max(job['peakPrivateBytes'], counters['private'])
                    job['peakCommitBytes'] = max(job['peakCommitBytes'], counters['peak_commit'])
                    if physical < 4 * 2**30 or commit < 4 * 2**30:
                        raise RuntimeError('Original physical/commit reserve reached')
                    if conflicts(api.processes(), child.pid):
                        raise RuntimeError('Other renderer/game started; yield owned pilot')
                    if (EVIDENCE / 'STOP').exists() or (scope / 'STOP').exists() or time.monotonic() - start > 900:
                        raise RuntimeError('Owned pilot stop/deadline reached')
                    if __import__('shutil').disk_usage('C:/').free < 100.25 * 2**30:
                        raise RuntimeError('C working reserve reached')
                    if job['samples'] % 10 == 0:
                        allocated = sum(((path.stat().st_size + 4095) // 4096) * 4096 for path in REVIEW.rglob('*') if path.is_file())
                        if allocated >= 1024**3:
                            raise RuntimeError('Pilot review allocation cap reached')
                    time.sleep(.5)
        except BaseException as error:
            job['failure'] = repr(error)
            if child.poll() is None:
                child.terminate()
            raise
        finally:
            if child.poll() is None:
                child.terminate()
            job.update(exit_code=child.wait(timeout=30), elapsedSeconds=time.monotonic() - start, finished=time.time())
            with (scope / (args.action + '.job.json')).open('x', encoding='utf-8') as stream:
                json.dump(job, stream, indent=2)
    assert job['exit_code'] == 0 and not job['failure'], 'Pilot failed; preserve evidence'
    print('CLOSED owned pilot ' + json.dumps(job), flush=True)


if __name__ == '__main__':
    main()
