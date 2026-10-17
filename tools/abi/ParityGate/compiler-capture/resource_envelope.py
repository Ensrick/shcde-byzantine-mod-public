"""Private reviewed benchmark envelope; actual fitting requires two exact GO hashes.

Python/stdlib/native bootstrap precedes capture. The canonical entry executes
captured bytes under read-sharing locks; its production source is not changed.
An external supervisor owns one gated Python child and its Windows job. Polling
resource observations are sampled; job commit and process finally peaks are OS
counters. No process-name search, game control, atlas decode, or DDS assembly.
"""
import argparse
import contextlib
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import types

sys.dont_write_bytecode = True
CAPS = {'totalSeconds': 1200, 'parentPeakCommitBytes': 1073741824,
        'parentPeakWorkingSetBytes': 1073741824, 'childPeakCommitBytes': 1073741824,
        'childPeakWorkingSetBytes': 1073741824, 'workerSeconds': 120,
        'workerCommitBytes': 1073741824}
OUTPUT_CAPS = {'retainedBytesCap': 2147483648, 'freeReserveBytes': 2147483648}
SCHEMA = 'troop_dds_private_benchmark_envelope_go/1'
CONTROL_ROOT = Path(__file__).absolute().parents[1]
kernel = ctypes.WinDLL('kernel32', use_last_error=True)


def require(value, message):
    if not value:
        raise ValueError(message)


def safe(value):
    path = Path(value)
    require('..' not in path.parts, 'Raw path traversal refused')
    path = Path(os.path.abspath(path))
    for item in (*reversed(path.parents), path):
        try:
            info = item.lstat()
        except FileNotFoundError:
            continue
        require(not item.is_symlink() and not getattr(info, 'st_file_attributes', 0) & 0x400,
                'Reparse ancestry refused')
    return path


def sha(path):
    with safe(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def checked(path, expected):
    path = safe(path)
    require(sha(path) == expected, 'Pinned file changed: ' + str(path))
    return path


def durable(path, value):
    with Path(path).open('w', encoding='utf-8', newline='\n') as stream:
        stream.write(json.dumps(value, indent=2, allow_nan=False) + '\n')
        stream.flush()
        os.fsync(stream.fileno())


@contextlib.contextmanager
def locks(paths):
    create = kernel.CreateFileW
    create.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                       wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
    create.restype = wintypes.HANDLE
    handles = []
    try:
        for path in sorted(set(paths)):
            handle = create(str(safe(path)), 0x80000000, 1, None, 3, 0x80, None)
            require(handle != ctypes.c_void_p(-1).value, 'Read-sharing lock refused: ' + str(path))
            handles.append(handle)
        yield
    finally:
        for handle in reversed(handles):
            kernel.CloseHandle(ctypes.c_void_p(handle))


class IO_COUNTERS(ctypes.Structure):
    _fields_ = [(name, ctypes.c_ulonglong) for name in
                ('ReadOperationCount', 'WriteOperationCount', 'OtherOperationCount',
                 'ReadTransferCount', 'WriteTransferCount', 'OtherTransferCount')]


class BASIC_LIMIT(ctypes.Structure):
    _fields_ = [('PerProcessUserTimeLimit', ctypes.c_longlong), ('PerJobUserTimeLimit', ctypes.c_longlong),
                ('LimitFlags', wintypes.DWORD), ('MinimumWorkingSetSize', ctypes.c_size_t),
                ('MaximumWorkingSetSize', ctypes.c_size_t), ('ActiveProcessLimit', wintypes.DWORD),
                ('Affinity', ctypes.c_size_t), ('PriorityClass', wintypes.DWORD),
                ('SchedulingClass', wintypes.DWORD)]


class EXTENDED_LIMIT(ctypes.Structure):
    _fields_ = [('BasicLimitInformation', BASIC_LIMIT), ('IoInfo', IO_COUNTERS),
                ('ProcessMemoryLimit', ctypes.c_size_t), ('JobMemoryLimit', ctypes.c_size_t),
                ('PeakProcessMemoryUsed', ctypes.c_size_t), ('PeakJobMemoryUsed', ctypes.c_size_t)]


class MEMORY(ctypes.Structure):
    _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD)] + [
        (name, ctypes.c_size_t) for name in ('PeakWorkingSetSize', 'WorkingSetSize',
         'QuotaPeakPagedPoolUsage', 'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage',
         'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage', 'PrivateUsage')]


def memory(handle):
    row = MEMORY()
    row.cb = ctypes.sizeof(row)
    query = ctypes.WinDLL('psapi').GetProcessMemoryInfo
    query.argtypes = (wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD)
    query.restype = wintypes.BOOL
    if not query(wintypes.HANDLE(int(handle)), ctypes.byref(row), ctypes.sizeof(row)):
        return None
    return {'observedOsPeakWorkingSetBytes': row.PeakWorkingSetSize,
            'observedOsPeakCommitBytes': row.PeakPagefileUsage}


class OwnedJob:
    def __init__(self):
        kernel.CreateJobObjectW.argtypes = (ctypes.c_void_p, wintypes.LPCWSTR)
        kernel.CreateJobObjectW.restype = wintypes.HANDLE
        self.handle = kernel.CreateJobObjectW(None, None)
        require(self.handle, 'Private job creation failed')
        try:
            row = EXTENDED_LIMIT()
            row.BasicLimitInformation.LimitFlags = 0x2000 | 0x100 | 0x200
            row.ProcessMemoryLimit, row.JobMemoryLimit = 1073741824, 2147483648
            require(kernel.SetInformationJobObject(wintypes.HANDLE(self.handle), 9, ctypes.byref(row), ctypes.sizeof(row)),
                    'Private job resource limit refused')
        except BaseException:
            kernel.CloseHandle(wintypes.HANDLE(self.handle))
            self.handle = None
            raise

    def assign(self, child):
        require(kernel.AssignProcessToJobObject(wintypes.HANDLE(self.handle), wintypes.HANDLE(int(child._handle))),
                'Gated owned child job assignment failed')

    def peaks(self):
        row = EXTENDED_LIMIT()
        require(kernel.QueryInformationJobObject(wintypes.HANDLE(self.handle), 9, ctypes.byref(row), ctypes.sizeof(row), None),
                'Job finally counter unknown')
        return {'peakOwnedProcessCommitBytes': row.PeakProcessMemoryUsed,
                'peakOwnedJobCommitBytes': row.PeakJobMemoryUsed}

    def stop(self):
        require(kernel.TerminateJobObject(wintypes.HANDLE(self.handle), 1), 'Owned job stop failed')

    def close(self):
        kernel.CloseHandle(wintypes.HANDLE(self.handle))


def owned_bytes(roots):
    total = 0
    for root in roots:
        if root.exists():
            for path in root.rglob('*'):
                if path.is_file():
                    total += safe(path).stat().st_size
    return total


def admission_check(go, started, roots):
    require(time.monotonic() - started <= go['limits']['totalSeconds'], 'Total benchmark deadline exceeded')
    require(owned_bytes(roots) <= go['output']['retainedBytesCap'], 'Retained owned-output cap exceeded')
    for root in roots:
        require(shutil.disk_usage(root if root.exists() else root.parent).free >= go['output']['freeReserveBytes'],
                'Free-space reserve breached')


def resource_check(go, started, roots, parent, child=None):
    require(parent is not None, 'Parent OS counter unknown')
    limits = go['limits']
    require(parent['observedOsPeakCommitBytes'] <= limits['parentPeakCommitBytes'] and
            parent['observedOsPeakWorkingSetBytes'] <= limits['parentPeakWorkingSetBytes'], 'Parent peak cap exceeded')
    if child is not None:
        require(child['observedOsPeakCommitBytes'] <= limits['childPeakCommitBytes'] and
                child['observedOsPeakWorkingSetBytes'] <= limits['childPeakWorkingSetBytes'], 'Child peak cap exceeded')
    admission_check(go, started, roots)


def contract(path, expected, args):
    path = checked(path, expected)
    go = json.loads(path.read_bytes())
    require(go.get('schema') == SCHEMA and go.get('executionApproved') is True and args.execute,
            'Explicit actual root GO and --execute required; no worker started')
    require(go['limits'] == CAPS and all(go['output'].get(k) == v for k, v in OUTPUT_CAPS.items()),
            'Reviewed resource limits differ')
    require(go['scope'] == {'cases': 7, 'expectedWorkers': 87, 'actualHigh256Measured': False,
                            'noOriginalPageDecode': True, 'noDDS': True}, 'Exact seven-case scope required')
    entry = checked(go['entry']['path'], go['entry']['sha256'])
    checked(__file__, go['envelopeSHA256'])
    inner_path = checked(go['innerGO']['path'], go['innerGO']['sha256'])
    inner = json.loads(inner_path.read_bytes())
    export = go['sourceExport']
    manifest_path = checked(export['manifestPath'], export['manifestSHA256'])
    manifest = json.loads(manifest_path.read_bytes())
    require(manifest.get('schema') == 'troop_dds_committed_source_export/1'
            and manifest['sourceCommit'] == export['commit'] == inner['sourceCommit']
            and len(export['commit']) == 40, 'Exact new committed export required')
    argv = go['argv']
    require(type(argv) is list and len(argv) == 18 and argv[0] == '--throughput' and '--execute' in argv,
            'Exact explicit throughput argv required')
    names = ('--work-root', '--old-source-dir', '--replay-audit', '--trial-cache', '--supplement-root', '--out', '--go', '--go-sha256')
    # One boolean and eight exact key/value pairs, plus execute, have18 items.
    require(len(argv) == 18 and argv[1] == '--execute' and tuple(argv[2::2]) == names,
            'Ambiguous or unexpected forwarded argv refused')
    values = dict(zip(names, argv[3::2]))
    work = safe(values['--work-root'])
    repository = work.parents[1]
    export_path = safe(export['path'])
    require(safe(repository / manifest['export']) == export_path and entry.parents[3] == export_path
            and inner['sourceExport'] == str(export_path), 'Export path/entry binding differs')
    output, journal = safe(go['output']['path']), safe(args.journal)
    require(output == safe(values['--out']) and journal == safe(go['output']['journalPath'])
            and output != journal and not output.exists() and not journal.exists()
            and output.is_relative_to(work / 'conversion/corpus-producer-controls')
            and journal.is_relative_to(CONTROL_ROOT), 'Fresh exact private output/journal required')
    require(checked(values['--go'], values['--go-sha256']) == inner_path, 'Forwarded inner GO differs')
    require(inner['schema'] == 'troop_dds_corpus_throughput_go/1' and inner['executionApproved'] is True,
            'Inner actual root GO required')
    for field in ('sourceHashes', 'inputPins', 'caseScopes', 'decoderFiles'):
        require(go[field] == inner[field], 'Outer/inner ' + field + ' differs')
    require(len(go['caseScopes']) == 7 and go['fitter']['binding'] == inner['fitter'], 'Case/fitter binding differs')
    five_names = {'corpus_engine.py', 'corpus_producer.py', 'corpus_producer_checks.py',
                  'corpus_producer_integration.py', 'CORPUS_PRODUCER.md'}
    require({Path(p).name for p in go['finalFiveSourceHashes']} == five_names, 'Final five source closure absent')
    source_pins = {str(safe(export_path / p)): h for p, h in manifest['sourceBindings'].items()}
    require(all(source_pins.get(p) == h for p, h in go['finalFiveSourceHashes'].items()), 'Five exported source hashes differ')
    binding = go['fitter']['binding']
    build_path = checked(binding['buildReceipt'], binding['buildReceiptSHA256'])
    build = json.loads(build_path.read_bytes())
    require(build['schema'] == 'troop_dds_fast_bc7_build/1' and build['passed'] is True
            and build['sourceBefore'] == build['sourceAfter'] and build['toolchainBefore'] == build['toolchainAfter']
            and build['sourceAndCompilerRuntimeStable'] is True and build['nugetDependencies'] == []
            and build_path.parent.name == 'build-8-export-bbe27370e7' and binding['runtimeVersion'] == '9.0.13',
            'Exact retained bbe worker build/runtime required')
    fitter_pins = {str(build_path): binding['buildReceiptSHA256']}
    for category in ('sourceBefore', 'toolchainBefore', 'artifacts'):
        fitter_pins.update({str(safe(p)): row['sha256'] for p, row in build[category].items()})
    require(fitter_pins == go['fitter']['inventory'] and fitter_pins[str(safe(binding['worker']))] == binding['binarySHA256']
            and str(safe(binding['dotnet'])) in fitter_pins, 'Complete worker inventory differs')
    pins = {}
    for group in ({str(path): expected, str(safe(__file__)): go['envelopeSHA256'],
                   str(inner_path): go['innerGO']['sha256'], str(manifest_path): export['manifestSHA256']},
                  source_pins, go['sourceHashes'], go['inputPins'], go['decoderFiles'], fitter_pins,
                  go['finalFiveSourceHashes']):
        for p, h in group.items():
            require(str(safe(p)) == p and (p not in pins or pins[p] == h), 'Closure alias/conflicting hash refused')
            pins[p] = h
    require(all(type(h) is str and len(h) == 64 for h in pins.values()), 'Malformed closure hash')
    for p, h in pins.items():
        checked(p, h)
    return go, values, pins


def child_main(args):
    require(sys.stdin.readline().strip() == args.go_sha256, 'Owned child start token absent')
    # Parent already verified exact outputs fresh; the child writes only its journal.
    go = json.loads(checked(args.go, args.go_sha256).read_bytes())
    entry = checked(go['entry']['path'], go['entry']['sha256'])
    pins = json.loads((safe(args.journal) / 'ALL_INPUTS_BEFORE.json').read_bytes())
    result, failure, closure = None, None, False
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    parent_handle = kernel.GetCurrentProcess()
    started = time.monotonic()
    try:
        with locks(pins):
            for p, h in pins.items():
                checked(p, h)
            data = entry.read_bytes()
            module = types.ModuleType('private_captured_throughput_entry')
            module.__file__ = str(entry)
            sys.modules[module.__name__] = module
            exec(compile(data, str(entry), 'exec'), module.__dict__)
            values = dict(zip(go['argv'][2::2], go['argv'][3::2]))
            captured = module.capture_sources(Path(values['--old-source-dir']))
            require({p: row['sha256'] for p, row in captured.items()} == go['sourceHashes'], 'Captured source map differs')
            deps = module.decoder_files_before_import()
            require(deps == go['decoderFiles'], 'Decoder inventory differs before imports')
            module._captured_entry = (captured, deps)
            module._codec, module._selector, module._pipeline = module.bootstrap(captured, deps)
            original = module._pipeline.process_memory
            def guarded(handle):
                row = original(handle)
                owned = isinstance(handle, subprocess.Popen)
                try:
                    require(row is not None, 'Canonical OS counter unknown')
                    resource_check(go, started, (safe(go['output']['path']), safe(args.journal)),
                                   memory(parent_handle), row if owned else None)
                    return row
                except BaseException:
                    if owned and handle.poll() is None:
                        handle.kill()
                        handle.wait(timeout=5)
                    raise
            module._pipeline.process_memory = guarded
            values = {key[2:].replace('-', '_'): value for key, value in values.items()}
            for key in ('work_root', 'old_source_dir', 'replay_audit', 'trial_cache', 'supplement_root', 'out', 'go'):
                values[key] = Path(values[key])
            namespace = argparse.Namespace(**values, throughput=True, execute=True, interrupt_control=None)
            result = module.throughput(namespace, captured, deps)
            for p, h in pins.items():
                checked(p, h)
            require(module._selector.dependency_inventory()['files'] and module.decoder_files_before_import() == deps,
                    'End decoder closure differs')
            durable(safe(args.journal) / 'ALL_INPUTS_AFTER.json', {p: sha(p) for p in pins})
            closure = True
    except BaseException as error:
        failure = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        peak = memory(parent_handle)
        durable(safe(args.journal) / 'CHILD_RESULT.json', {'passed': failure is None and result == 0 and closure and peak is not None,
            'failure': failure, 'closureComplete': closure, 'finallyOsPeak': peak,
            'capturedEntryBeforeSourceExecution': True, 'bootstrapBoundary': 'Initial Python/stdlib/native loading precedes capture.'})


def supervise(args):
    journal = safe(args.journal)
    require(not journal.exists() and journal != CONTROL_ROOT and journal.is_relative_to(CONTROL_ROOT),
            'Fresh private supervisor journal required')
    journal.mkdir(parents=True, exist_ok=False)
    child, job, failure, closure, pins, assigned, go = None, None, None, False, {}, False, None
    started = time.monotonic()
    child_peak, supervisor_peak, job_peak = None, None, None
    try:
        # Freshness check includes journal, so validate against the pre-creation state.
        journal.rmdir()
        go, values, pins = contract(args.go, args.go_sha256, args)
        journal.mkdir()
        durable(journal / 'ALL_INPUTS_BEFORE.json', pins)
        with locks(pins):
            for p, h in pins.items():
                checked(p, h)
            job = OwnedJob()
            runner = "import hashlib,sys;from pathlib import Path;p=Path(sys.argv[1]);b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==sys.argv[2];sys.argv=[str(p)]+sys.argv[3:];exec(compile(b,str(p),'exec'),{'__name__':'__main__','__file__':str(p)})"
            command = [sys.executable, '-B', '-c', runner, str(safe(__file__)), go['envelopeSHA256'], '--owned-child',
                       '--go', str(safe(args.go)), '--go-sha256', args.go_sha256, '--journal', str(journal), '--execute']
            with (journal / 'OWNED_CHILD.log').open('w', encoding='utf-8') as log:
                child = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=log, stderr=subprocess.STDOUT,
                                         env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1'))
                job.assign(child)
                assigned = True
                child.stdin.write((args.go_sha256 + '\n').encode())
                child.stdin.close()
                while child.poll() is None:
                    row = memory(child._handle)
                    require(row is not None, 'Owned integration child OS counter unknown')
                    try:
                        resource_check(go, started, (safe(go['output']['path']), journal), row)
                        kernel.GetCurrentProcess.restype = wintypes.HANDLE
                        resource_check(go, started, (safe(go['output']['path']), journal), memory(kernel.GetCurrentProcess()))
                    except BaseException:
                        job.stop()
                        child.wait(timeout=5)
                        raise
                    time.sleep(.1)
                require(child.returncode == 0, 'Owned integration child failed')
            # The Popen HANDLE remains owned here, after process exit. This is a
            # latched kernel peak, including the child's own final footer work.
            resource_check(go, started, (safe(go['output']['path']), journal), memory(child._handle))
            child_receipt = json.loads((journal / 'CHILD_RESULT.json').read_bytes())
            integration_receipt = json.loads((safe(go['output']['path']) / 'RESULT.json').read_bytes())
            require(child_receipt['passed'] and child_receipt['closureComplete']
                    and integration_receipt['passed'] and integration_receipt['closureComplete']
                    and len(integration_receipt['cases']) == 7, 'Complete seven-case child receipt required')
            workers = sum(len(v.get('allChildFinallyOsPeaks', [])) for c in integration_receipt['cases'] for v in c['variants'])
            require(workers == 87 and all(x['known'] and x['finalOsPeak'] is not None
                    for c in integration_receipt['cases'] for v in c['variants'] for x in v['allChildFinallyOsPeaks']),
                    'All87 worker finally counters required')
            for p, h in pins.items():
                checked(p, h)
            durable(journal / 'ALL_INPUTS_AFTER.json', {p: sha(p) for p in pins})
            closure = True
    except BaseException as error:
        failure = type(error).__name__ + ': ' + str(error)
    finally:
        if child is not None and child.poll() is None:
            try:
                if job is not None and assigned:
                    job.stop()
                else:
                    child.kill()
                child.wait(timeout=5)
            except BaseException as error:
                failure = failure or type(error).__name__ + ': ' + str(error)
        child_peak = memory(child._handle) if child is not None else None
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        supervisor_peak = memory(kernel.GetCurrentProcess())
        if job is not None:
            try:
                job_peak = job.peaks()
            except BaseException as error:
                failure = failure or type(error).__name__ + ': ' + str(error)
            finally:
                job.close()
        if not journal.exists():
            journal.mkdir()
        final_closure = {}
        for p, expected in pins.items():
            try:
                actual = sha(p)
                final_closure[p] = {'sha256': actual, 'expectedSHA256': expected, 'matches': actual == expected}
            except BaseException as error:
                final_closure[p] = {'expectedSHA256': expected, 'error': type(error).__name__ + ': ' + str(error)}
        if pins:
            durable(journal / 'INPUT_CLOSURE_FINALLY.json', final_closure)
            if not all(row.get('matches') is True for row in final_closure.values()):
                failure = failure or 'Finally source/input/decoder/runtime closure differs or unknown'
                closure = False
        if go is not None:
            try:
                require(job_peak is not None, 'Owned job finally counter unknown')
                roots = (safe(go['output']['path']), journal)
                resource_check(go, started, roots, child_peak)
                resource_check(go, started, roots, supervisor_peak)
            except BaseException as error:
                failure = failure or type(error).__name__ + ': ' + str(error)
                closure = False
        receipt = {'schema': 'private_benchmark_envelope_result/1',
            'passed': failure is None and closure and child_peak is not None and supervisor_peak is not None and job_peak is not None,
            'failure': failure, 'closureComplete': closure, 'elapsedSeconds': time.monotonic() - started,
            'integrationFinallyOsPeak': child_peak, 'supervisorBeforeFooterOsPeak': supervisor_peak, 'ownedJobOsPeak': job_peak,
            'pollMilliseconds': 100, 'sampled': ['freeReserve', 'retainedOutputBytes', 'workingSet'],
            'deadlineBoundary': 'External owned job stop checked every100ms; scheduling/termination/reporting may exceed nominal1200s.',
            'bootstrapBoundary': 'Initial interpreter/stdlib/native loading precedes capture. Captured entry executes under read-sharing locks.',
            'memoryBoundary': 'Integration kernel peak queried through still-owned HANDLE after child exit. Supervisor counter precedes its own footer; supervisor post-footer/process-exit peak is UNKNOWN and is not benchmark integration evidence.',
            'actualHigh256Measured': False}
        durable(journal / 'ENVELOPE_RESULT.json', receipt)
        if go is not None:
            try:
                # No post-footer memory query is claimed. These observations
                # close the byte/free/time admission after final evidence writes.
                admission_check(go, started, (safe(go['output']['path']), journal))
            except BaseException as error:
                failure = failure or type(error).__name__ + ': ' + str(error)
                closure = False
                receipt.update(passed=False, failure=failure, closureComplete=False,
                               finalAdmissionPassed=False, elapsedSeconds=time.monotonic() - started)
                durable(journal / 'ENVELOPE_RESULT.json', receipt)
    return 1 if failure is not None or not closure else 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--go', required=True, type=Path)
    parser.add_argument('--go-sha256', required=True)
    parser.add_argument('--journal', required=True, type=Path)
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--owned-child', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    raise SystemExit(child_main(args) if args.owned_child else supervise(args))
