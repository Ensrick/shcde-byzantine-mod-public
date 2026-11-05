"""Bounded phase profiler supervisor; Root runs storage preflight before launch.

Only the created Blender subtree is assigned to our new kill-on-close Job.
No existing process, Job, bank, installer or producer is changed. GPU telemetry
is deliberately separate; these samples do not attribute global commit charges.
"""
import argparse
import ctypes as C
from ctypes import wintypes as W
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

import system_probe

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LEGACY = ROOT / 'runtime/cataphract-low-memory-pilot-20261029/supervise.py'
EVIDENCE_ROOT = ROOT / '_work/cataphract-full-variants-20261028/speed_audit_20261029'
REVIEW_ROOT = Path('C:/CodexArtReviews')
BLENDER = Path('C:/Program Files/Blender Foundation/Blender 4.4/blender.exe')
PROBE_REF = '21fb409a618dd63d56b748f79fcb40d089436976'
BASE_REF = 'e9210c0c928fecb132ffac1bead78d7116cf19d7'
GIB = 2**30


def save(path, value):
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    temporary.replace(path)


def committed_input(path, ref):
    relative = path.relative_to(ROOT).as_posix()
    canonical = subprocess.check_output(['git', '-C', str(ROOT), 'show', ref+':'+relative])
    raw = path.read_bytes()
    if raw.replace(b'\r\n', b'\n') != canonical:
        raise RuntimeError('Uncommitted/source-drift profiler input: '+relative)
    return dict(path=str(path), source_ref=ref, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                gitLfSha256=hashlib.sha256(canonical).hexdigest())


def source_pins(profiler_ref):
    own_ref = subprocess.check_output(['git', '-C', str(ROOT), 'log', '-1', '--format=%H', '--',
                                       Path(__file__).resolve().relative_to(ROOT).as_posix()], text=True).strip()
    return [committed_input(path, ref) for path, ref in (
        (Path(__file__).resolve(), own_ref), (HERE/'profile_phase.py', profiler_ref),
        (HERE/'system_probe.py', PROBE_REF), (LEGACY, BASE_REF))]


def reserve_reasons(sample):
    return [field for field in ('availablePhysical', 'processAvailableCommit', 'systemAvailableCommit')
            if sample[field] < 4*GIB]


def admission_ready(sample, conflicts):
    return (sample['scopeProcessCount'] >= 100 and not conflicts and
            sample['availablePhysical'] >= 10*GIB and
            sample['processAvailableCommit'] >= 13*GIB and sample['systemAvailableCommit'] >= 13*GIB)


def latest_stage(path, previous):
    try:
        if path.stat().st_size > 64*1024:
            return previous, 'Live-stage record exceeded64KiB'
        value = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(value, dict):
            return previous, 'Live-stage record is not an object'
        return value, None
    except FileNotFoundError:
        return previous, 'not-yet-published'
    except (OSError, ValueError) as error:
        # Profiler publishes this tiny file during native calls; a concurrent
        # partial read is diagnostic, never a reason to alter a native result.
        return previous, type(error).__name__


class OwnedJob:
    """An unnamed Job containing only the new Blender/helper and descendants."""
    def __init__(self):
        self.api = C.WinDLL('kernel32', use_last_error=True)
        self.api.CreateJobObjectW.argtypes = [C.c_void_p, W.LPCWSTR]
        self.api.CreateJobObjectW.restype = W.HANDLE
        self.api.SetInformationJobObject.argtypes = [W.HANDLE, C.c_int, C.c_void_p, W.DWORD]
        self.api.SetInformationJobObject.restype = W.BOOL
        self.api.AssignProcessToJobObject.argtypes = [W.HANDLE, W.HANDLE]
        self.api.AssignProcessToJobObject.restype = W.BOOL
        self.api.CloseHandle.argtypes = [W.HANDLE]
        self.api.CloseHandle.restype = W.BOOL
        self.handle = self.api.CreateJobObjectW(None, None)
        if not self.handle:
            raise OSError(C.get_last_error(), 'Create owned profiling Job')
        limits = system_probe.ExtendedLimit()
        limits.BasicLimitInformation.LimitFlags = 0x2000  # KILL_ON_JOB_CLOSE only.
        if not self.api.SetInformationJobObject(self.handle, 9, C.byref(limits), C.sizeof(limits)):
            error = C.get_last_error()
            self.close()
            raise OSError(error, 'Configure owned kill-on-close Job')

    def assign(self, child):
        if not self.api.AssignProcessToJobObject(self.handle, W.HANDLE(int(child._handle))):
            raise OSError(C.get_last_error(), 'Assign only created Blender to owned Job')

    def close(self):
        if self.handle:
            handle, self.handle = self.handle, None
            if not self.api.CloseHandle(handle):
                raise OSError(C.get_last_error(), 'Close owned profiling Job')


GPU_COUNTER_SCRIPT = r'''$ErrorActionPreference = 'Stop'
Get-Counter -Counter '\GPU Adapter Memory(*)\Total Committed','\GPU Adapter Memory(*)\Shared Usage','\GPU Adapter Memory(*)\Dedicated Usage' -SampleInterval 1 -MaxSamples 1200 | ForEach-Object {
    $counterSet = $_
    [pscustomobject]@{
        utc = $counterSet.Timestamp.ToUniversalTime().ToString('o')
        samples = @($counterSet.CounterSamples | ForEach-Object {
            [pscustomobject]@{path=$_.Path; instance=$_.InstanceName; bytes=$_.CookedValue; status=$_.Status}
        })
    } | ConvertTo-Json -Depth 4 -Compress
}
'''


def gpu_sidecar(supervision, job, environment):
    """One persistent read-only counter helper; never one process per sample."""
    script = supervision/'gpu_counter.ps1'
    script.write_text(GPU_COUNTER_SCRIPT, encoding='utf-8')
    command = ['C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe', '-NoLogo', '-NoProfile',
               '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', str(script)]
    with (supervision/'gpu_memory.jsonl').open('xb') as stdout, (supervision/'gpu_memory.stderr').open('xb') as stderr:
        helper = subprocess.Popen(command, cwd=ROOT, env=environment, stdin=subprocess.DEVNULL,
            stdout=stdout, stderr=stderr,
            creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        try:
            job.assign(helper)
        except BaseException:
            helper.terminate(); helper.wait(timeout=30)
            raise
    return helper, dict(pid=helper.pid, argv=command, scriptSha256=hashlib.sha256(script.read_bytes()).hexdigest(),
                        intervalSeconds=1, maximumSamples=1200, scope='GPU adapter counters; charges are not added to system commit')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source-ref', required=True)
    parser.add_argument('--action', choices=['lance_walk'], default='lance_walk')
    parser.add_argument('--phases', choices=['96,97'], default='96,97')
    parser.add_argument('--affinity', type=int, choices=[49152, 20480], default=49152)
    parser.add_argument('--exr-codec', choices=['ZIP', 'NONE'], default='ZIP')
    parser.add_argument('--capture-policy', choices=['original', 'bulk', 'efficient'], default='original')
    parser.add_argument('--shadow-policy', choices=['original', 'grouped-union'], default='original')
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--evidence', required=True, type=Path)
    parser.add_argument('--admission-timeout', type=int, default=180)
    args = parser.parse_args()
    if not re.fullmatch('[0-9a-f]{40}', args.source_ref) or not 4 <= args.admission_timeout <= 600:
        raise RuntimeError('Exact committed profiler source and bounded admission required')
    output, evidence = args.out.resolve(), args.evidence.resolve()
    if (not output.is_relative_to(REVIEW_ROOT.resolve()) or output == REVIEW_ROOT.resolve() or
        not evidence.is_relative_to(EVIDENCE_ROOT.resolve()) or evidence == EVIDENCE_ROOT.resolve()):
        raise RuntimeError('Use a new owned review and speed-evidence subdirectory')
    supervision = evidence.with_name(evidence.name+'.supervision')
    if any(path.exists() for path in (output, evidence, supervision)):
        raise RuntimeError('Preserve prior review/evidence/supervision outputs')
    supervision.mkdir(parents=True, exist_ok=False)
    record = dict(schema='cat-native-speed-supervision/1', state='PREFLIGHT', startedUtc=datetime.now(timezone.utc).isoformat(),
                  supervisorPid=os.getpid(), action=args.action, phases=[96,97], affinity=args.affinity,
                  output=str(output), evidence=str(evidence), supervision=str(supervision), samples=0,
                  reason=None, error=None, exit_code=None, rendererLaunched=False, installed=False,
                  floorsBytes=dict(physical=4*GIB, processCommit=4*GIB, systemCommit=4*GIB),
                  admissionBytes=dict(physical=10*GIB, processCommit=13*GIB, systemCommit=13*GIB),
                  sampleIntervalSeconds=.1, deadlineSeconds=1200,
                  counterScope='Child counters are Blender parent; global/caller budgets and namespace counts are separately reported')
    child, helper, job, before, stage = None, None, None, None, dict(stage='not-yet-published')
    try:
        before = source_pins(args.source_ref)
        if Path(system_probe.__file__).resolve() != HERE/'system_probe.py':
            raise RuntimeError('Memory probe module precedence mismatch')
        spec = importlib.util.spec_from_file_location('cat_speed_legacy_windows', LEGACY)
        legacy = importlib.util.module_from_spec(spec); spec.loader.exec_module(legacy)
        api, probe = legacy.Windows(), system_probe.MemoryProbe()
        record['executed'] = before
        save(supervision/'STARTUP.json', probe.startup)
        topology = system_probe.affinity_description(args.affinity, probe.startup['cpuTopology']['cores'])
        if not topology['allLogicalProcessorsPresent']:
            raise RuntimeError('Requested group-zero processor affinity unavailable')
        record['affinityTopology'] = topology
        first = probe.snapshot()
        if first['scopeProcessCount'] < 100:
            raise RuntimeError('Unrestricted host scope required: process count below100; no renderer launched')
        record['initialMemory'] = first
        began_wait, stable = time.monotonic(), 0
        with (supervision/'admission.jsonl').open('x', encoding='utf-8') as samples:
            while True:
                sample = probe.snapshot(); busy = legacy.conflicts(api.processes())
                stable = stable+1 if admission_ready(sample, busy) else 0
                samples.write(json.dumps(dict(memory=sample, conflicts=busy, stableSamples=stable))+'\n'); samples.flush()
                if stable == 3:
                    break
                if (supervision/'STOP').exists() or time.monotonic()-began_wait >= args.admission_timeout:
                    raise RuntimeError('STOP or physical/caller/system admission unavailable; no renderer launched')
                time.sleep(2)
        if source_pins(args.source_ref) != before:
            raise RuntimeError('Committed input changed during admission')
        environment = dict(os.environ, PYTHONHASHSEED='0', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='2',
                           DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false', DOTNET_GENERATE_ASPNET_CERTIFICATE='false')
        command = [str(BLENDER), '--background', '--factory-startup', '-t', '2', '--python-exit-code', '1',
                   '--python', str(HERE/'profile_phase.py'), '--', '--action', args.action, '--phases', args.phases,
                   '--out', str(output), '--evidence', str(evidence), '--source-ref', args.source_ref,
                   '--exr-codec', args.exr_codec, '--capture-policy', args.capture_policy,
                   '--shadow-policy', args.shadow_policy]
        record.update(argv=command, state='LAUNCHING')
        save(supervision/'SUPERVISION.json', record)
        with (supervision/'stdout.log').open('xb') as stdout, (supervision/'stderr.log').open('xb') as stderr:
            job = OwnedJob()
            helper, record['gpuSidecar'] = gpu_sidecar(supervision, job, environment)
            child = subprocess.Popen(command, cwd=ROOT, env=environment, stdin=subprocess.DEVNULL,
                stdout=stdout, stderr=stderr,
                creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            record.update(rendererLaunched=True, pid=child.pid, state='RUNNING')
            job.assign(child)
            if not api.k.SetProcessAffinityMask(W.HANDLE(int(child._handle)), args.affinity):
                raise OSError(C.get_last_error(), 'Set only owned Blender affinity')
            record['ownedJobKillOnClose'] = True
            began, next_census = time.monotonic(), 0.
            save(supervision/'SUPERVISION.json', record)
            print('START owned phase profile '+json.dumps(dict(pid=child.pid, supervision=str(supervision))), flush=True)
            with (supervision/'samples.jsonl').open('x', encoding='utf-8') as samples:
                while child.poll() is None:
                    tick = time.monotonic(); sample = probe.snapshot(); counters = api.counters(child)
                    if counters is None:
                        break
                    stage, stage_error = latest_stage(evidence/'LIVE_STAGE.json', stage)
                    samples.write(json.dumps(dict(seconds=tick-began, memory=sample, child=counters,
                                                   liveStage=stage, stageReadStatus=stage_error))+'\n'); samples.flush()
                    record['samples'] += 1
                    for key in ('availablePhysical', 'processAvailableCommit', 'systemAvailableCommit'):
                        record['minimum_'+key] = min(record.get('minimum_'+key, sample[key]), sample[key])
                    for key in ('peak_ws', 'private', 'peak_commit'):
                        record['maximum_'+key] = max(record.get('maximum_'+key, 0), counters[key])
                    reached = reserve_reasons(sample)
                    if reached:
                        record.update(reason='memory-reserve', reachedReserveFields=reached)
                    elif sample['scopeProcessCount'] < 100:
                        record['reason'] = 'host-scope-lost'
                    elif tick-began >= 1200:
                        record['reason'] = 'native-deadline'
                    elif (supervision/'STOP').exists() or (evidence/'STOP').exists():
                        record['reason'] = 'stop-requested'
                    if tick >= next_census:
                        busy = legacy.conflicts(api.processes(), child.pid)
                        if busy and not record['reason']:
                            record.update(reason='game-or-other-renderer', conflicts=busy)
                        if shutil.disk_usage('C:/').free < 100.25*GIB and not record['reason']:
                            record['reason'] = 'working-disk-reserve'
                        next_census = tick+1
                    if record['reason']:
                        break
                    time.sleep(max(0., .1-(time.monotonic()-tick)))
    except BaseException as error:
        record['error'] = repr(error)
        record['reason'] = record['reason'] or 'supervisor-error'
    finally:
        cleanup_errors = []
        if job is not None:
            try:
                job.close()  # Only assigned owned Blender and descendants.
            except BaseException as error:
                cleanup_errors.append(repr(error))
        if child is not None:
            if child.poll() is None:
                try:
                    child.terminate()  # Fallback only for this Popen handle.
                except OSError as error:
                    cleanup_errors.append(repr(error))
            try:
                record['exit_code'] = child.wait(timeout=30)
            except BaseException as error:
                cleanup_errors.append(repr(error))
        if helper is not None:
            if helper.poll() is None:
                try:
                    helper.terminate()
                except OSError as error:
                    cleanup_errors.append(repr(error))
            try:
                record['gpuSidecar']['exit_code'] = helper.wait(timeout=30)
            except BaseException as error:
                cleanup_errors.append(repr(error))
        if before is not None:
            try:
                record['executedUnchanged'] = source_pins(args.source_ref) == before
                if not record['executedUnchanged']:
                    record['reason'] = record['reason'] or 'source-input-changed'
            except BaseException as error:
                cleanup_errors.append(repr(error))
        if cleanup_errors:
            record['cleanupErrors'] = cleanup_errors
            record['reason'] = record['reason'] or 'cleanup-failure'
        if record['exit_code'] == 0 and not ((evidence/'manifest.json').exists() and (evidence/'CLOSED.json').exists()):
            record['reason'] = record['reason'] or 'missing-closed-profile-evidence'
        record.update(state='CLOSED' if record['exit_code'] == 0 and not record['reason'] else 'STOPPED_OR_FAILED',
                      finishedUtc=datetime.now(timezone.utc).isoformat(),
                      closedProfileManifest=(evidence/'manifest.json').exists())
        save(supervision/'SUPERVISION.json', record)
        print(json.dumps(dict(state=record['state'], reason=record['reason'], exit_code=record['exit_code'],
                              supervision=str(supervision))), flush=True)
    return 0 if record['state'] == 'CLOSED' else 1


if __name__ == '__main__':
    sys.exit(main())
