"""Execute one explicitly approved same-host measurement in a private bounded job.

This companion captures actual dynamic OrdinarySamples pins and handle returns.
It does not change measurement/worker code, install anything, or start the game.
"""
import argparse
import contextlib
import ctypes
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import types

CORE_SHA = 'de71e9476ed529487618bd758db7a856c168047829bba247faa1c30c7519f69a'
LIMITS = {'subjectSeconds': 1080, 'totalSeconds': 1200, 'closureReserveSeconds': 120,
          'processCommitBytes': 1073741824, 'jobCommitBytes': 2147483648}


def require(value, reason):
    if not value: raise RuntimeError(reason)


def sha(path):
    with Path(path).open('rb') as stream: return hashlib.file_digest(stream, 'sha256').hexdigest()


@contextlib.contextmanager
def source_lock(path):
    # Bootstrap only: the measurement class cannot be imported before its own
    # bytes are protected. The broader OrdinarySamples owner immediately takes
    # over before any measurement/input operation.
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32,
                                  ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
    kernel.CreateFileW.restype = ctypes.c_void_p
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]; kernel.CloseHandle.restype = ctypes.c_int
    handle = kernel.CreateFileW(str(Path(path).absolute()), 0x80000000, 1, None, 3, 0x80, None)
    require(handle not in (None, ctypes.c_void_p(-1).value), 'Bootstrap source read lock refused')
    first = None
    try: yield
    except BaseException as failure:
        first = failure; raise
    finally:
        if kernel.CloseHandle(handle) != 1:
            if first is None: raise RuntimeError('Bootstrap source handle close refused')
            first.add_note('Bootstrap source handle close refused')


def module(name, path, expected):
    with source_lock(path):
        raw = Path(path).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == expected, 'Frozen imported source differs')
        value = types.ModuleType(name); value.__file__ = str(path)
        sys.modules[name] = value
        exec(compile(raw, str(path), 'exec'), value.__dict__)
    return value


def write(path, value):
    with Path(path).open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(value, indent=2) + '\n')


def contract(path, digest):
    with source_lock(path):
        raw = Path(path).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == digest, 'Exact approved run specification required')
        go = json.loads(raw)
    require(go['schema'] == 'troop_same_host_measurement_run/1' and go['executionApproved'] is True
            and go['limits'] == LIMITS, 'Explicit approved exact run limits required')
    argv = go['argv']
    require(type(argv) is list and len(argv) >= 17 and all(type(x) is str for x in argv)
            and argv[0] == sys.executable and argv[1] == str(Path(__file__).with_name('measure.py'))
            and argv[2] == 'run' and argv.count('--same-dotnet-host') == 1
            and '--audit-all-once' not in argv, 'Exact selected-only same-host entry required')
    names = ['--baseline', '--converted', '--mapping', '--out', '--worker', '--hash-helper', '--dotnet', '--samples']
    require(all(argv.count(name) == 1 for name in names), 'One explicit value for each measurement argument required')
    if '--selection' in argv:
        require(argv.count('--selection') == 1, 'Single exact selected-pair file required'); names.append('--selection')
    values = {name: argv[argv.index(name) + 1] for name in names}
    require(len(argv) == 4 + len(names) * 2 and values['--samples'] in tuple(map(str, range(3, 8))), 'No undeclared final-run arguments')
    require(go['runtimeBindings']['worker']['path'] == values['--worker']
            and go['runtimeBindings']['runtimeHost']['path'] == values['--dotnet'], 'Actual runtime path differs')
    core_path = Path(go['resourceEnvelope']['path'])
    require(go['resourceEnvelope']['sha256'] == CORE_SHA, 'Reviewed owned-job core required')
    measure = module('final_measurement_source', Path(argv[1]), go['inputs'][argv[1]])
    root = Path(values['--out'])
    require(root.is_absolute() and not root.exists() and root.parent.is_dir(), 'Fresh absolute private output required')
    for name in names:
        if name != '--samples': measure.ordinary(Path(values[name]).parent if name == '--out' else values[name])
    # Source roots/runtime/calibration paths come from the explicit reviewed run.
    inputs = {str(Path(path).absolute()): digest for path, digest in go['inputs'].items()}
    required = {str(Path(__file__).absolute()), str(Path(path).absolute()), str(core_path.absolute()),
                *[str(Path(argv[1]).with_name(name)) for name in ('measure.py', 'Program.cs', 'ParserBench.csproj', 'PngPreparation.cs')],
                values['--worker'], str(Path(values['--worker']).with_suffix('.deps.json')),
                str(Path(values['--worker']).with_suffix('.runtimeconfig.json')), str(Path(values['--worker']).with_name('Pfim.dll')),
                values['--hash-helper'], values['--dotnet'], sys.executable,
                values['--mapping'], str(Path(values['--baseline']) / 'index.json'),
                *[row['path'] for row in go['runtimeBindings'].values()],
                *[row['path'] for row in go['decoderBindings'].values()],
                *[row['path'] for row in go['calibrationBindings'].values()]}
    if '--selection' in values: required.add(values['--selection'])
    # The GO cannot include its own hash without a cycle; it is independently held.
    required.remove(str(Path(path).absolute()))
    require(set(inputs) == required, 'Exact immutable execution input membership differs')
    for row in [*go['runtimeBindings'].values(), *go['decoderBindings'].values(), *go['calibrationBindings'].values()]:
        require(inputs.get(row['path']) == row['sha256'], 'Explicit dependency input pin differs')
    return go, measure, inputs, root


def subject(spec, digest):
    go, measure, inputs, root = contract(spec, digest)
    original = measure.OrdinarySamples
    captured = {}
    class CapturedSamples(original):
        def __init__(self):
            super().__init__()
            try:
                self.bind(spec, digest)
                for path, fingerprint in inputs.items(): self.bind(path, fingerprint)
            except BaseException as first:
                try: original.close(self)
                except BaseException as cleanup: first.add_note('Partial capture cleanup: ' + str(cleanup))
                raise
        def close(self):
            if self.closed: return
            captured['sourceInputsBefore'] = {str(path): pin[0] for path, pin in self.pins.items()}
            first = None
            try: captured['sourceInputsAfter'] = {str(path): measure.sha(path) for path in self.pins}
            except BaseException as failure: first = failure
            try: super().close()
            except BaseException as cleanup:
                if first is None: first = cleanup
                else: first.add_note('Dynamic capture cleanup: ' + str(cleanup))
            finally:
                captured['closeReturns'] = list(self.close_returns)
                captured['allImmutableReadHandlesClosed'] = not self.handles and all(type(x) is int and x == 1 for x in self.close_returns)
            if first is not None: raise first
    measure.OrdinarySamples = CapturedSamples
    sys.argv = go['argv'][1:]
    result = 0; error = None
    try: measure.main()
    except BaseException as failure:
        result = 1; error = type(failure).__name__ + ': ' + str(failure)
    finally:
        if root.is_dir(): write(root / 'subject-closure.json', dict(captured, exitCode=result, error=error))
    return result


def execute(spec, digest):
    start = time.monotonic()
    go, measure, inputs, root = contract(spec, digest)
    owner = measure.OrdinarySamples(); child = None; job = None; core = None; error = None; exit_code = 1
    job_close = None; job_peaks = None; process_samples = []; before = {}; after = {}; immutable_out = None
    journal = root.with_name(root.name + '-execution.json')
    require(not journal.exists(), 'Fresh execution receipt required')
    try:
        owner.bind(spec, digest)
        for path, fingerprint in inputs.items(): owner.bind(path, fingerprint)
        before = {str(path): pin[0] for path, pin in owner.pins.items()}
        core = module('final_measurement_owned_job', Path(go['resourceEnvelope']['path']), CORE_SHA)
        job = core.OwnedJob()
        # This process blocks on stdin; no subject/import/decode begins before assignment.
        child = subprocess.Popen([sys.executable, '-B', str(Path(__file__).absolute()), '--subject', spec, digest],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW)
        job.assign(child)
        child.stdin.write(b'go\n'); child.stdin.close(); child.stdin = None
        core.kernel.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
        core.kernel.OpenProcess.restype = ctypes.c_void_p
        class IDS(ctypes.Structure):
            _fields_ = [('assigned', ctypes.c_uint32), ('count', ctypes.c_uint32), ('ids', ctypes.c_size_t * 64)]
        while child.poll() is None:
            require(time.monotonic() - start <= LIMITS['subjectSeconds'], 'Subject deadline exceeded')
            ids = IDS()
            require(core.kernel.QueryInformationJobObject(core.wintypes.HANDLE(job.handle), 3, ctypes.byref(ids), ctypes.sizeof(ids), None)
                    and ids.count <= 64, 'Owned process inventory unavailable')
            for pid in ids.ids[:ids.count]:
                handle = core.kernel.OpenProcess(0x1010, False, pid)
                if not handle: continue  # Short-lived terminating query can disappear; hard job limits still hold.
                try:
                    counters = core.memory(handle)
                    require(counters is not None and max(counters.values()) <= LIMITS['processCommitBytes'], 'Observed process peak cap exceeded/unknown')
                    process_samples.append({'pid': int(pid), **counters})
                finally: require(core.kernel.CloseHandle(core.wintypes.HANDLE(handle)) == 1, 'Process query handle close failed')
            time.sleep(.1)
        stdout, stderr = child.communicate(timeout=10)
        exit_code = child.returncode
        job_peaks = job.peaks()
        require(exit_code == 0 and job_peaks['peakOwnedProcessCommitBytes'] <= LIMITS['processCommitBytes']
                and job_peaks['peakOwnedJobCommitBytes'] <= LIMITS['jobCommitBytes'], 'Measurement exit or final job peak refused')
        write(root / 'controller-stdio.json', {'stdout': stdout.decode('utf-8'), 'stderr': stderr.decode('utf-8')})
        immutable_out = measure.OrdinarySamples()
        artifacts = {p.name: p for p in root.iterdir() if p.is_file() and
                     (p.name.startswith(('page-', 'audit-')) and p.suffix in ('.log', '.json'))}
        for path in [*artifacts.values(), root / 'result.json', root / 'subject-closure.json', root / 'controller-stdio.json']: immutable_out.bind(path)
        closure = json.loads((root / 'subject-closure.json').read_bytes())
        require(closure['exitCode'] == 0 and closure['sourceInputsBefore'] == closure['sourceInputsAfter']
                and closure['allImmutableReadHandlesClosed'] is True, 'Actual dynamic source/sample closure refused')
        result = json.loads((root / 'result.json').read_bytes())
        require(result['same_dotnet_host']['enabled'] is True, 'Actual same-host result required')
        raw = {name: {'sha256': sha(path), 'bytes': path.stat().st_size} for name, path in artifacts.items()}
        result_sha = sha(root / 'result.json')
        companion = {name: {'sha256': sha(path), 'bytes': path.stat().st_size} for name, path in (
                     ('subjectClosure', root / 'subject-closure.json'), ('controllerStdio', root / 'controller-stdio.json'),
                     ('runSpecification', Path(spec)))}
        for row in result['same_dotnet_host']['disk_samples']:
            require(all(closure['sourceInputsBefore'].get(row[key]) == row['sha256'] for key in ('source', 'sample')), 'Actual selected dynamic input missing')
    except BaseException as failure:
        error = type(failure).__name__ + ': ' + str(failure); exit_code = 1
    finally:
        def failed_cleanup(failure):
            nonlocal error, exit_code
            error = (error + '; ' if error else '') + 'cleanup: ' + str(failure); exit_code = 1
        if child is not None and child.poll() is None:
            # Assignment failure leaves only our gate-blocked Popen outside the
            # job. EOF releases it without starting the subject. Termination is
            # restricted to this exact owned Popen if graceful exit fails.
            try:
                if child.stdin is not None: child.stdin.close(); child.stdin = None
            except BaseException as failure: failed_cleanup(failure)
            try:
                if job is not None: job.stop()
            except BaseException as failure: failed_cleanup(failure)
            try: child.wait(timeout=15)
            except BaseException as failure:
                failed_cleanup(failure)
                try: child.terminate()
                except BaseException as secondary: failed_cleanup(secondary)
                try: child.wait(timeout=15)
                except BaseException as secondary: failed_cleanup(secondary)
        if job is not None:
            try:
                job_close = core.kernel.CloseHandle(core.wintypes.HANDLE(job.handle))
                require(job_close == 1, 'Owned job handle close refused')
            except BaseException as failure: failed_cleanup(failure)
            finally: job.handle = None
        try:
            after = {str(path): measure.sha(path) for path in owner.pins}
            require(after == before and time.monotonic() - start <= LIMITS['totalSeconds'], 'Outer input settlement or total deadline refused')
        except BaseException as failure: failed_cleanup(failure)
        try: owner.close()
        except BaseException as failure: failed_cleanup(failure)
        try:
            if immutable_out is not None: immutable_out.close()
        except BaseException as failure: failed_cleanup(failure)
    receipt = {'schema': 'troop_same_host_measurement_execution/1', 'exitCode': exit_code, 'error': error,
        'argv': go['argv'], 'limits': LIMITS, 'elapsedSeconds': time.monotonic() - start,
        'producerSourceSHA256': inputs[str(Path(__file__).absolute())], 'resourceEnvelopeSHA256': CORE_SHA, 'jobHandleCloseReturn': job_close,
        'jobPeaks': job_peaks, 'sampledProcessPeaks': process_samples, 'outerInputsBefore': before, 'outerInputsAfter': after,
        'outerCloseReturns': owner.close_returns, 'runtimeBindings': go['runtimeBindings'],
        'measurementSource': {'path': go['argv'][1], 'sha256': inputs[go['argv'][1]]},
        'gameStartedOrControlled': False, 'samplingBoundary': '100ms owned-job queries; terminating process may disappear; hard commit caps always enforced'}
    if exit_code == 0:
        receipt.update(closure, exitCode=0, resultSHA256=result_sha, rawArtifacts=raw, **companion,
                       outputHandlesClosed=immutable_out.closed and not immutable_out.handles,
                       outputCloseReturns=immutable_out.close_returns)
    write(journal, receipt)
    return exit_code


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == '--subject':
        require(sys.stdin.readline() == 'go\n', 'Owned assignment gate missing')
        raise SystemExit(subject(sys.argv[2], sys.argv[3]))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--go', required=True); parser.add_argument('--go-sha256', required=True)
    parser.add_argument('--execute', action='store_true'); args = parser.parse_args()
    require(args.execute, 'Explicit execute required')
    raise SystemExit(execute(str(Path(args.go).absolute()), args.go_sha256))
