"""SOURCE ONLY: outer gated OwnedJob for one exact declared-input capture trial."""
import argparse
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import time
import types

BASE = Path(__file__).absolute().parent
SOURCE_ROOT = BASE.parents[3]
WORK = Path(r"C:\Users\danjo\source\repos\shcde-byzantine-mod\_work\bc7-dds-20261012")
REPO = WORK.parents[1]
PLAN = WORK / 'pg2-compact-complete-source-preparation-1/tool-build/SOURCE_PLAN.json'
RUN = WORK / 'root-pg2-compact-compiler-capture-outer-1'
INNER = WORK / 'root-pg2-compact-compiler-input-capture-1'
RESULT = INNER / 'RESULT.json'
PY = Path('C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe')
PY_SHA = '7d938c92a08d6495421f2f1076ccd7198aec0b288471abc0a55e90b1150d96a1'
ENVELOPE = BASE / 'resource_envelope.py'
ENVELOPE_SHA = 'de71e9476ed529487618bd758db7a856c168047829bba247faa1c30c7519f69a'
CALLER = BASE / 'run_capture.py'
CALLER_SHA = 'bb3a470274d1778b7e8f4cc497014ca15ceb335dc9b22074a604162ce950895b'
LIMITS = {'workSeconds': 120, 'tailSeconds': 5, 'totalSeconds': 125,
          'processCommitBytes': 1073741824, 'jobCommitBytes': 1073741824,
          'logBytes': 262144, 'resultBytes': 16777216}


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def exact(row, maximum=262144):
    path = Path(row['path'])
    require(path.is_absolute() and 0 < row['bytes'] <= maximum, 'Finite captured input bound differs')
    with path.open('rb') as stream:
        raw = stream.read(row['bytes'] + 1)
    require(len(raw) == row['bytes'] and hashlib.sha256(raw).hexdigest() == row['sha256'],
            'Exact finite captured input differs')
    return raw


def put(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False) + '\n').encode('utf8')
    require(len(raw) <= 262144, 'Outer receipt exceeds256KiB')
    with Path(path).open('xb') as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())


def error_text(error, maximum=2048):
    try:
        return (type(error).__name__ + ': ' + str(error))[:maximum]
    except BaseException:
        return '<error formatting failed>'


def main():
    args = argparse.ArgumentParser()
    args.add_argument('--execute', action='store_true')
    args.add_argument('--go', required=True)
    args.add_argument('--go-sha256', required=True)
    options = args.parse_args()
    require(os.name == 'nt' and options.execute, 'Explicit root Windows execution required')
    require(Path(__file__).absolute()==SOURCE_ROOT/'tools/abi/ParityGate/compiler-capture/run_outer.py',
            'Exact exported repository-layout outer caller required')
    go_path = Path(options.go).absolute()
    with go_path.open('rb') as stream:
        raw_go = stream.read(65537)
    require(len(raw_go) <= 65536 and hashlib.sha256(raw_go).hexdigest() == options.go_sha256,
            'Exact external outer root GO required')
    go = json.loads(raw_go)
    require(go['schema'] == 'compiler_capture_outer_go/1' and go['executionApproved'] is True
            and go['limits'] == LIMITS and Path(go['sourcePlan']['path']) == PLAN
            and Path(go['driver']['path']) == Path(__file__).absolute(), 'Outer GO roles/limits differ')
    exact(go['driver'])
    plan = json.loads(exact(go['sourcePlan'], 65536))
    require(plan['schema'] == 'compiler_capture_outer_source_plan/1'
            and Path(plan['outerRoot']) == RUN and Path(plan['innerRoot']) == INNER
            and Path(plan['innerResult']) == RESULT
            and set(plan['sources']) == {'captureCaller','nativeKernel','envelope','captureTargets','capturePlan'},
            'Exact capture source roles/output paths required')
    sources = plan['sources']
    require(Path(sources['envelope']['path']) == ENVELOPE and sources['envelope']['sha256'] == ENVELOPE_SHA
            and Path(sources['captureCaller']['path']) == CALLER
            and sources['captureCaller']['sha256'] == CALLER_SHA
            and sources['captureCaller']['bytes'] == 53077, 'Only sealed caller/envelope allowed')
    inner_approval = json.loads(exact(go['innerApproval'], 2097152))
    require(inner_approval['executionApproved'] is True and Path(inner_approval['root']) == INNER
            and inner_approval['selfSource'] == sources['captureCaller']
            and inner_approval['nativeKernel'] == sources['nativeKernel']
            and inner_approval['outerOwnedJobRequired'] is True,
            'Separate exact approved inner capture roles required')
    # The exercised de71 module is captured before it supplies its own Win32 locks.
    # Its captured bytes, every listed source, native Python and approvals are
    # rechecked under those locks before a gated child can run captured code.
    envelope_raw = exact(sources['envelope'])
    core = types.ModuleType('captured_compiler_outer_envelope')
    core.__file__ = str(ENVELOPE)
    exec(compile(envelope_raw, str(ENVELOPE), 'exec'), core.__dict__)
    kernel = core.kernel
    pins = {str(Path(row['path'])): row['sha256'] for row in sources.values()}
    pins.update({str(PY): PY_SHA, str(PLAN): go['sourcePlan']['sha256'],
                 str(go_path): options.go_sha256, str(Path(__file__).absolute()): go['driver']['sha256'],
                 str(Path(go['innerApproval']['path'])): go['innerApproval']['sha256']})
    require(len(pins) == 10, 'Exact bootstrap input alias/count differs')
    for row in sources.values():
        exact(row)
    require(not RUN.exists() and not INNER.exists(), 'Separate outer and inner roots must both be fresh')
    core.safe(BASE); core.safe(RUN); core.safe(INNER)
    RUN.mkdir()
    start = time.monotonic()
    child = job = None
    assigned = zero = False
    failure = None
    secondary = []
    secondary_record_failed = False
    work_completed_seconds = None
    peaks = None
    pins_before = pins_after = None
    close_rows = []
    close_record_failed = False
    close_scope = 'bootstrap-source'
    log = RUN / 'OWNED_CAPTURE.log'
    def cleanup_failure(scope, error):
        nonlocal secondary_record_failed
        try:
            if len(secondary) < 64:
                secondary.append({'scope':scope, 'error':error_text(error, 512)})
            else:
                secondary_record_failed = True
        except BaseException:
            secondary_record_failed = True
    def snapshot():
        answer = {}
        for path, expected in pins.items():
            p = core.safe(path)
            with p.open('rb') as stream:
                before = os.fstat(stream.fileno())
                digest = hashlib.file_digest(stream, 'sha256').hexdigest()
                after = os.fstat(stream.fileno())
            def identity(info):
                return [info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns,
                        info.st_nlink, getattr(info,'st_file_attributes',0)]
            require(stat.S_ISREG(before.st_mode) and identity(before) == identity(after)
                    and digest == expected, 'Held bootstrap ordinary-byte/identity drift')
            answer[path] = {'sha256':digest, 'identity':identity(before)}
        return answer
    class Accounting(ctypes.Structure):
        _fields_ = [(n, ctypes.c_longlong) for n in ('u','k','pu','pk')] + [
            (n, wintypes.DWORD) for n in ('faults','total','active','terminated')]
    def count():
        value = Accounting()
        require(kernel.QueryInformationJobObject(wintypes.HANDLE(job.handle), 1,
                ctypes.byref(value), ctypes.sizeof(value), None), 'Exact owned Job active count unknown')
        return value.active
    # Preserve de71 locks/OwnedJob implementations. The wrapper makes their raw
    # CloseHandle results observable and nonthrowing so one close/record failure
    # cannot skip the remaining handles. Any failure prevents acceptance.
    actual_close = kernel.CloseHandle
    def close_recorded(handle):
        nonlocal close_record_failed
        value = None
        try:
            value = actual_close(handle)
        except BaseException as error:
            close_record_failed = True
            cleanup_failure('CloseHandle.'+close_scope, error)
        try:
            if len(close_rows) < 32:
                close_rows.append({'scope':close_scope,
                                   'raw':value if type(value) in (int,bool,type(None)) else None,
                                   'typedOne':type(value) is int and value == 1})
            else:
                close_record_failed = True
        except BaseException:
            close_record_failed = True
        if type(value) is not int or value != 1:
            close_record_failed = True
        return value
    gate = ('import sys,hashlib; p,h,t=sys.argv[1:4]; a=sys.argv[4:]; '
            'assert sys.stdin.readline().strip()==t; b=open(p,"rb").read(131073); '
            'assert len(b)<=131072 and hashlib.sha256(b).hexdigest()==h; '
            'sys.argv=[p,*a]; exec(compile(b,p,"exec"),{"__name__":"__main__","__file__":p})')
    argv = [str(PY), '-I', '-S', '-B', '-c', gate, sources['captureCaller']['path'], CALLER_SHA,
            options.go_sha256, '--approval', go['innerApproval']['path'],
            '--approval-sha256', go['innerApproval']['sha256']]
    kernel.CloseHandle = close_recorded
    try:
        with core.locks(pins):
            try:
                pins_before = snapshot()
                require(not INNER.exists(), 'Inner root appeared before gated launch')
                close_scope = 'job-create'
                job = core.OwnedJob()
                limit = core.EXTENDED_LIMIT()
                limit.BasicLimitInformation.LimitFlags = 0x2000 | 0x100 | 0x200
                limit.ProcessMemoryLimit = limit.JobMemoryLimit = LIMITS['processCommitBytes']
                require(kernel.SetInformationJobObject(wintypes.HANDLE(job.handle), 9,
                        ctypes.byref(limit), ctypes.sizeof(limit)), 'Exact1GiB process/Job limits refused')
                close_scope = 'bootstrap-source'
                with log.open('xb') as stream:
                    child = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=stream, stderr=subprocess.STDOUT,
                        cwd=str(REPO), env=dict(os.environ), creationflags=0x08000000)
                    job.assign(child); assigned = True
                    child.stdin.write((options.go_sha256+'\n').encode()); child.stdin.close()
                    while child.poll() is None:
                        require(time.monotonic()-start < LIMITS['workSeconds'], 'Outer capture work deadline exceeded')
                        require(log.stat().st_size <= LIMITS['logBytes'], 'Outer capture log cap exceeded')
                        require(not RESULT.exists() or RESULT.stat().st_size <= LIMITS['resultBytes'],
                                'Inner capture RESULT exceeds16MiB')
                        time.sleep(.02)
                work_completed_seconds = time.monotonic()-start
                require(work_completed_seconds <= LIMITS['workSeconds'], 'Closed outer work deadline exceeded')
                require(child.returncode == 0, 'Exact capture child failed')
                require(log.stat().st_size <= LIMITS['logBytes'], 'Closed outer capture log cap exceeded')
            except BaseException as error:
                failure = error_text(error)
            finally:
                # Only this gated Popen and the exact private Job are controlled.
                if child is not None and child.stdin is not None and not child.stdin.closed:
                    try: child.stdin.close()
                    except BaseException as error: cleanup_failure('gate.close',error)
                if failure is not None:
                    if assigned:
                        try: job.stop()
                        except BaseException as error: cleanup_failure('ownedJob.stop',error)
                    elif child is not None:
                        try:
                            if child.poll() is None: child.kill()
                        except BaseException as error: cleanup_failure('unassignedOwnedChild.kill',error)
                tail = min(start+LIMITS['totalSeconds'], time.monotonic()+LIMITS['tailSeconds'])
                if child is not None:
                    try: child.wait(timeout=max(.001,tail-time.monotonic()))
                    except BaseException as error: cleanup_failure('ownedChild.reap',error)
                if job is not None:
                    try:
                        while count() and time.monotonic() < tail:
                            time.sleep(.02)
                        zero = count() == 0
                        require(zero, 'Owned capture Job did not quiesce')
                        peaks = job.peaks()
                    except BaseException as error:
                        cleanup_failure('ownedJob.finally',error)
                        try: job.stop()
                        except BaseException as stop_error: cleanup_failure('ownedJob.finalStop',stop_error)
                    finally:
                        close_scope = 'job'
                        try: job.close()
                        except BaseException as error: cleanup_failure('ownedJob.close',error)
                if child is not None and child.returncode is not None:
                    close_scope = 'process'
                    try:
                        detached = child._handle.Detach()
                        close_recorded(wintypes.HANDLE(detached))
                    except BaseException as error: cleanup_failure('ownedProcess.close',error)
                close_scope = 'bootstrap-source'
                try: pins_after = snapshot()
                except BaseException as error: cleanup_failure('bootstrap.finalReadback',error)
    except BaseException as error:
        if failure is None:
            failure = error_text(error)
        else:
            cleanup_failure('bootstrap.context',error)
    finally:
        kernel.CloseHandle = actual_close
    result = result_ref = None
    try:
        core.safe(RESULT)
        with RESULT.open('rb') as stream:
            data = stream.read(LIMITS['resultBytes']+1)
        require(len(data) <= LIMITS['resultBytes'], 'Closed inner RESULT exceeds16MiB')
        result = json.loads(data)
        require(type(result) is dict and type(result.get('closure')) is dict, 'Inner result/closure shape differs')
        result_ref = {'path':str(RESULT),'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
    except BaseException as error:
        if failure is None:
            failure = error_text(error)
        else:
            cleanup_failure('closedInnerResult',error)
    elapsed = time.monotonic()-start
    closed_log_within_cap = False
    try:
        closed_log_within_cap = log.is_file() and log.stat().st_size <= LIMITS['logBytes']
    except BaseException as error:
        if failure is None:
            failure = error_text(error)
        else:
            cleanup_failure('closedOuterLog',error)
    source_closes = [r for r in close_rows if r['scope']=='bootstrap-source']
    job_closes = [r for r in close_rows if r['scope']=='job']
    process_closes = [r for r in close_rows if r['scope']=='process']
    passed = (failure is None and not secondary and not secondary_record_failed and not close_record_failed
              and assigned and zero and pins_before is not None and pins_before == pins_after
              and work_completed_seconds is not None and work_completed_seconds <= LIMITS['workSeconds']
              and elapsed <= LIMITS['totalSeconds'] and closed_log_within_cap
              and peaks is not None and set(peaks)=={'peakOwnedProcessCommitBytes','peakOwnedJobCommitBytes'}
              and all(type(v) is int and 0 < v <= 1073741824 for v in peaks.values())
              and len(source_closes)==len(pins) and len(job_closes)==1 and len(process_closes)==1
              and len(close_rows)==len(pins)+2 and all(r['typedOne'] for r in close_rows)
              and child is not None and child.returncode==0 and result is not None
              and result.get('componentPassed') is True and result.get('declaredCompilerInputClosurePassed') is True
              and result.get('closure',{}).get('passed') is True)
    report = {'schema':'compiler_capture_outer_actual/1','passed':bool(passed),'failure':failure,
        'secondaryCleanup':secondary,'secondaryRecordingFailed':secondary_record_failed,
        'closeRecordingFailed':close_record_failed,'elapsedSeconds':elapsed,'workCompletedSeconds':work_completed_seconds,
        'closedLogWithinCap':closed_log_within_cap,'argv':argv,'limits':LIMITS,'pinsBefore':pins_before,'pinsAfter':pins_after,
        'ownedJobAssignedBeforeGateRelease':assigned,'ownedJobActiveZero':zero,'ownedJobPeaks':peaks,
        'closeRawResults':close_rows,'childExitCode':None if child is None else child.returncode,
        'innerResult':result_ref,'innerDeclaredInputClosurePassed':result is not None and result.get('declaredCompilerInputClosurePassed') is True,
        'outerGO':{'path':str(go_path),'sha256':options.go_sha256,'bytes':len(raw_go)},'innerApproval':go['innerApproval'],
        'bootstrapScope':'Only the ten explicit bootstrap files; de71 captured-source/Win32 locks bootstrap precedes held verification.',
        'actualLoadedModuleOrOSLoaderClosureProven':False,'wholeSDKOrGeneratorClosureProven':False,
        'DDSRuntimeOrFull338OrInstallAcceptance':False}
    put(RUN/'ROOT_EXECUTION.json',report)
    print(json.dumps({'passed':bool(passed),'rootExecution':str(RUN/'ROOT_EXECUTION.json')}))
    require(passed,'Outer declared-input capture trial did not pass')


if __name__ == '__main__':
    main()
