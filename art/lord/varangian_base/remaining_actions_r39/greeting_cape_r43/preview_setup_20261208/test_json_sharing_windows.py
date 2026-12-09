"""Actual Windows file-sharing regression; no worker, Job, fixture or Blender.

The held handles reproduce the producer/reader interleavings deterministically.
Only fresh tiny files in the explicit owned output are used.
"""
import argparse
import base64
import ctypes as C
from ctypes import wintypes as W
import hashlib
import importlib.util
import json
import msvcrt
import os
from pathlib import Path
import time
import subprocess
from unittest import mock

HERE = Path(__file__).resolve().parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--pwsh', type=Path, required=True)
    args = parser.parse_args()
    assert os.name == 'nt'
    out = args.out.resolve()
    repo = HERE.parents[5]
    owned = repo/'.codex-tmp/lord-greeting-preview-20261208'
    assert out.is_relative_to(owned) and out != owned and not out.exists()
    out.mkdir(parents=True)
    e = load('_actual_new_json_io', HERE/'envelope.py')
    old_path = HERE/'failed_natural1_sources/envelope.py'
    assert sha(old_path) == '6f9e362662b1d9b857d2ffcf7414245275f0ee63e77ea60a87c4651ff9c593d7'
    old = load('_actual_failed_natural1_json_io', old_path)
    kernel = C.WinDLL('kernel32', use_last_error=True)
    kernel.CreateFileW.argtypes = [W.LPCWSTR, W.DWORD, W.DWORD, C.c_void_p, W.DWORD, W.DWORD, W.HANDLE]
    kernel.CreateFileW.restype = W.HANDLE
    kernel.CloseHandle.argtypes = [W.HANDLE]; kernel.CloseHandle.restype = W.BOOL
    kernel.GetHandleInformation.argtypes = [W.HANDLE, C.POINTER(W.DWORD)]
    kernel.GetHandleInformation.restype = W.BOOL
    checks = []

    def invalid(handle):
        flags = W.DWORD(); C.set_last_error(0)
        try:
            assert not kernel.GetHandleInformation(handle, C.byref(flags)) and C.get_last_error() == 6
        except OSError as error:
            # This host reports a closed handle through STATUS_INVALID_HANDLE
            # rather than the ordinary false/ERROR_INVALID_HANDLE return.
            assert getattr(error, 'winerror', 0) & 0xffffffff == 0xc0000008

    replacement = out/'atomic_replace.json'
    old.write(replacement, {'version': 0, 'utc_ms': 1000})
    # Exact former production read-open policy held across the write operation.
    with replacement.open('rb'):
        try:
            old.write(replacement, {'version': 1, 'utc_ms': 1000})
        except OSError as error:
            checks.append({'case': 'OLD_HELD_READ_BLOCKS_ACTUAL_OLD_WRITE_RED',
                           'errno': error.errno, 'winerror': getattr(error, 'winerror', None)})
        else:
            raise AssertionError('Old no-share-delete handle unexpectedly allowed replacement')
    with e.open_shared_read(replacement) as held:
        e.write(replacement, {'version': 2, 'utc_ms': 1000})
        assert json.loads(held.read())['version'] == 0  # Old snapshot remains readable.
        assert e.read(replacement) == {'version': 2, 'utc_ms': 1000}
    checks.append({'case': 'NEW_HELD_SHARED_READ_ALLOWS_ACTUAL_WRITE_AND_READ_GREEN'})

    # Cross-process actual PS Publish, still only a tiny file-I/O test. It
    # extracts definitions, never the PS host body/Add-Type/Job entry.
    ps_target = out/'PS_CROSS.json'
    e.write(ps_target, {'version': 0})
    ps_code = r'''
$ErrorActionPreference='Stop'; Set-StrictMode -Version Latest
$tokens=$null; $errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($env:R43_JSON_TEST_SOURCE,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'Parse error'}
foreach($fn in $ast.FindAll({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst]},$true)){
    Invoke-Expression $fn.Extent.Text
}
$outPath=$env:R43_JSON_TEST_DIRECTORY; $nonce='a'*32; $request=@{fixture=$true}
Publish 'PS_CROSS.json' ([ordered]@{version=1})
'''
    environment = dict(os.environ, R43_JSON_TEST_SOURCE=str(HERE/'run_host.ps1'),
                       R43_JSON_TEST_DIRECTORY=str(out))
    with e.open_shared_read(ps_target) as held:
        run = subprocess.run([str(args.pwsh.resolve()), '-NoLogo', '-NoProfile', '-NonInteractive',
            '-EncodedCommand', base64.b64encode(ps_code.encode('utf-16-le')).decode('ascii')],
            env=environment, stdin=subprocess.DEVNULL, capture_output=True, timeout=5,
            creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        assert run.returncode == 0, run.stderr.decode('utf-8', errors='replace')
        assert json.loads(held.read())['version'] == 0
        assert e.read(ps_target)['version'] == 1
    checks.append({'case': 'ACTUAL_PS_PUBLISH_WITH_NEW_PYTHON_READER_HELD_GREEN',
                   'auxiliary_file_io_processes': 1, 'AddType_calls': 0, 'host_body_executed': False})

    heartbeat = out/'heartbeat.json'
    e.write(heartbeat, {'nonce': 'n', 'utc_ms': 1000})
    # A producer may transiently hold DELETE access during atomic replacement.
    # SHARE_ALL on this controlled handle permits a correctly shared reader.
    delete_handle = kernel.CreateFileW(str(heartbeat), 0x10000, 7, None, 3, 0, None)
    assert delete_handle and delete_handle != C.c_void_p(-1).value
    try:
        try:
            old.read(heartbeat)
        except OSError as error:
            checks.append({'case': 'OLD_ACTUAL_READ_WITH_DELETE_ACCESS_RED',
                           'errno': error.errno, 'winerror': getattr(error, 'winerror', None)})
        else:
            raise AssertionError('Old reader unexpectedly allowed existing DELETE access')
        assert e.read(heartbeat) == {'nonce': 'n', 'utc_ms': 1000}
        checks.append({'case': 'NEW_ACTUAL_READ_WITH_DELETE_ACCESS_GREEN'})
    finally:
        assert kernel.CloseHandle(delete_handle)
    invalid(delete_handle)

    # A failed stream read must close the real Windows handle.
    handles = []; original_open = e.open_shared_read
    class BrokenRead:
        def __init__(self, path):
            self.stream = original_open(path)
            handles.append(msvcrt.get_osfhandle(self.stream.fileno()))
        def __enter__(self): return self
        def read(self, count): raise OSError('Injected ReadFile/stream failure')
        def __exit__(self, *unused): self.stream.close()
    with mock.patch.object(e, 'open_shared_read', BrokenRead):
        try: e.read(heartbeat)
        except OSError: pass
        else: raise AssertionError('Injected read failure was accepted')
    invalid(handles[-1])
    checks.append({'case': 'INJECTED_STREAM_READ_FAILURE_CLOSES_ACTUAL_HANDLE'})

    transfer_handles = []
    def transfer_failure(handle, flags):
        transfer_handles.append(handle); raise OSError('Injected CRT transfer failure')
    with mock.patch.object(msvcrt, 'open_osfhandle', side_effect=transfer_failure):
        try: e.open_shared_read(heartbeat)
        except OSError: pass
        else: raise AssertionError('Injected CRT transfer failure was accepted')
    assert len(transfer_handles) == 1; invalid(transfer_handles[0])
    checks.append({'case': 'CRT_TRANSFER_FAILURE_CLOSES_UNTRANSFERRED_NATIVE_HANDLE'})

    # Failure after native-handle ownership transfers into a CRT descriptor.
    closed = []; original_close = os.close
    def observed_close(fd):
        closed.append(msvcrt.get_osfhandle(fd)); return original_close(fd)
    with (mock.patch.object(e.os, 'fdopen', side_effect=OSError('Injected fdopen failure')),
          mock.patch.object(e.os, 'close', side_effect=observed_close)):
        try: e.open_shared_read(heartbeat)
        except OSError: pass
        else: raise AssertionError('Injected fdopen failure was accepted')
    assert len(closed) == 1; invalid(closed[0])
    checks.append({'case': 'FDOPEN_FAILURE_CLOSES_TRANSFERRED_NATIVE_HANDLE'})

    # Deterministic clock: retries share one absolute budget and only32/33 retry.
    for code in (32, 33):
        now = [0.]; attempts = [0]
        def blocked():
            attempts[0] += 1; raise C.WinError(code)
        def advance(seconds): now[0] += seconds
        with (mock.patch.object(e.time, 'perf_counter', side_effect=lambda: now[0]),
              mock.patch.object(e.time, 'sleep', side_effect=advance)):
            try: e.sharing_retry(blocked, .25)
            except (ValueError, OSError): pass
            else: raise AssertionError('Persistent sharing violation accepted')
        assert attempts[0] > 1 and now[0] <= .25
        checks.append({'case': 'ONE_ABSOLUTE_250MS_RETRY_BUDGET', 'winerror': code,
                       'attempts': attempts[0], 'controlled_elapsed_seconds': now[0]})
    calls = [0]
    def denied(): calls[0] += 1; raise C.WinError(5)
    try: e.sharing_retry(denied, time.perf_counter()+.25)
    except OSError: pass
    else: raise AssertionError('Unknown access denial accepted')
    assert calls[0] == 1
    checks.append({'case': 'NONSHARING_ACCESS_DENIED_NOT_RETRIED'})
    try: e.fresh_heartbeat(e.read(heartbeat), 'n', 6001)
    except ValueError: pass
    else: raise AssertionError('I/O rejuvenated stale heartbeat')
    checks.append({'case': 'ORIGINAL_TIMESTAMP_RETAINED_STALE_HEARTBEAT_REFUSED'})

    receipt = {'schema': 'lord_r43_windows_json_sharing_regression/1',
               'status': 'PASS_ACTUAL_FILE_SHARING_AND_CONTROLLED_FAILURES_ONLY',
               'old_source_sha256': sha(old_path), 'new_source_sha256': sha(HERE/'envelope.py'),
               'checks': checks, 'worker_launches': 0, 'fixture_runs': 0, 'blender_launches': 0,
               'auxiliary_powershell_file_io_processes': 1,
               'coverage': 'Actual Win32 file sharing plus actual production JSON read/write. '
                           'Read/fdopen failures and retry clocks injected; real OS handles verified closed. '
                           'No Job, guardian lifecycle, cloth or complete natural fixture qualification.'}
    e.write(out/'REGRESSION.json', receipt)
    print(json.dumps({'receipt': str(out/'REGRESSION.json'), 'sha256': sha(out/'REGRESSION.json'),
                      'checks': len(checks), 'status': receipt['status']}))


if __name__ == '__main__':
    main()
