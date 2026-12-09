"""One scoped 4x4 CPU render qualification under the desktop incident policy."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import supervise

ROOT, WORK = supervise.ROOT, supervise.WORK
HOLD = supervise.resource_safety.HOLD_PATH
HOLD_SHA = '099d19840ebb5b6b6cd23980d218a231be1462db90b318dcc9773573b0b55381'
WORKER = HERE / 'render_postprocess_probe.py'
WORKER_SHA = '01d63e8e8e15c0578b922fe4cf9c0f6ea0083084c7fcc40360d25878a17cc99d'
BLENDER_SHA = 'fd21f4b9f9e7ae317d5bb7f27eada83aab3952cb27e245d0e3f8ab810eb277b5'
OLD_RENDER = WORK / 'postprocess_api_20261105T065434Z' / 'CLOSED_AUDIT.json'
OLD_RENDER_SHA = '228ee1b9d6b3442fd5b5c955a32aa4a046448e122926af0b1efe014a06879e7a'
FREEZE = WORK / 'root' / 'NATIVE_FREEZE.json'
MARKERS = (FREEZE, ROOT / '_work/cataphract-dds-20261103/root/PILOT_FREEZE.json')
LOCK = WORK / 'root' / 'TINY_RENDER_STAGE.lock'
GIB = 2**30
OUTER_SECONDS = 45
CREATION_FLAGS = subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def file_sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def json_bytes(value):
    return (json.dumps(value, indent=2, allow_nan=False) + '\n').encode('utf8')


def replace_exact(path, before, after):
    temp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.pending')
    with temp.open('xb') as stream:
        stream.write(after)
        stream.flush()
        os.fsync(stream.fileno())
    need(path.read_bytes() == before, 'Concurrent authority edit. Retained pending bytes at ' + str(temp))
    os.replace(temp, path)


def preflight(probe, windows, *, budget):
    memory = probe.snapshot()
    rows = windows.processes()
    need(memory['scopeProcessCount'] >= 100 and len(rows) >= 100
         and abs(len(rows) - memory['scopeProcessCount']) <= 16, 'Full host process census is unavailable')
    conflicts = supervise.legacy.conflicts(rows)
    reason, reserves = supervise.resource_safety.DesktopReservePolicy().reason(
        memory, time.perf_counter(), resident=budget, budget=budget, admission=True)
    return dict(memory=memory, conflicts=conflicts, reason=reason, reserves=reserves)


def staged_hold(source, review_sha):
    relative = WORKER.relative_to(ROOT).as_posix()
    envelope = dict(schema='cat-tiny-cpu-work-envelope/1', stage='tiny-cpu-api',
        maxJobBytes=GIB//2, maxResidentBytes=GIB//4, maxTimeoutSeconds=30, blenderThreads=1,
        allowedWorkers=[dict(path=relative, sha256=WORKER_SHA)])
    value = dict(schema='cat-export-resource-safety-hold/1', active=False, authoritySource=source,
        recordedUtc=datetime.now(timezone.utc).isoformat(), priorHoldSha256=HOLD_SHA,
        safetyReviewSha256=review_sha, workEnvelope=envelope,
        incident='incidents/20261104-desktop-freeze/README.md',
        reason='One owned CPU 4x4 postprocess API fixture under the fixed tiny stage.')
    supervise.resource_safety.load_work_envelope(value).validate_pilot(relative, WORKER_SHA,
        budget=GIB//2, resident=GIB//4, timeout=30, blender_threads=1)
    return json_bytes(value)


def inputs(source):
    paths = [HERE/name for name in ('run_tiny_render_stage.py', 'render_postprocess_probe.py',
        'cycles_callback_probe.py', 'hybrid_batch_probe.py', 'assembly_probe.py',
        'material_probe.py', 'git_batch_reader.py', 'supervise.py', 'resource_safety.py',
        'work_envelope.py')]
    paths.extend((supervise.SPEED/'system_probe.py', supervise.SPEED/'profile_run.py',
                  supervise.support.LEGACY))
    pins = {}
    for path in paths:
        relative = path.relative_to(ROOT).as_posix()
        args = ['git','-C',str(ROOT),'show',source+':'+relative]
        committed = subprocess.check_output(args, timeout=5, creationflags=CREATION_FLAGS)
        raw = path.read_bytes()
        need(raw.replace(b'\r\n', b'\n') == committed and len(raw) <= 256*1024,
             'Source does not match the committed stage: ' + relative)
        pins[path] = sha(raw)
    need(pins[WORKER] == WORKER_SHA, 'Tiny render worker changed')
    blender = Path(supervise.support.BLENDER)
    need(file_sha(blender) == BLENDER_SHA, 'Exact Blender build changed')
    pins[blender] = BLENDER_SHA
    need(file_sha(OLD_RENDER) == OLD_RENDER_SHA, 'Historical closed qualification changed')
    pins[OLD_RENDER] = OLD_RENDER_SHA
    return pins


def closed_child(report, census):
    if not report:
        return False
    if report.get('pid') is None:
        return (report.get('state') == 'STOPPED_BY_GUARD' and not report.get('cleanupErrors')
                and ('jobBeforeLaunch' not in report or report.get('ownedJobCloseCompleted') is True))
    return (report.get('ownedJobCloseCompleted') is True
            and type(report.get('exitCode')) is int and report.get('cleanupErrors') == []
            and all(pid != report['pid'] for pid, _ in census))


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--preflight', action='store_true')
    parser.add_argument('--source')
    parser.add_argument('--review', type=Path)
    args = parser.parse_args()
    probe, windows = supervise.MemoryProbe(), supervise.legacy.Windows()
    if args.preflight:
        print(json.dumps(preflight(probe, windows, budget=3*GIB//4)))
        return 0
    source = args.source
    need(source is not None and len(source) == 40 and all(c in '0123456789abcdef' for c in source)
         and args.review is not None, 'Exact committed source and reviewed artifact required')
    review = args.review.read_bytes()
    verdict = json.loads(review)
    need(verdict['launcherSha256'] == file_sha(Path(__file__))
         and verdict['holdSha256'] == HOLD_SHA and verdict['stage'] == 'tiny-cpu-api'
         and verdict['approved'] is True, 'Independent review does not bind exact stage')
    need(verdict['workerSha256'] == WORKER_SHA
         and verdict['supervisorSha256'] == file_sha(HERE/'supervise.py'),
         'Independent review does not bind the executed worker and supervisor')
    original = HOLD.read_bytes()
    need(sha(original) == HOLD_SHA and json.loads(original)['active'] is True, 'Active incident changed')
    pins = inputs(source)
    released = staged_hold(source, sha(review))
    run = WORK / ('postprocess_api_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
    ctl = WORK / 'root' / run.name
    # The tiny fixture emits private EXR data and receipts, not an art review.
    # Run the maintained read-only storage implementation on this output volume.
    storage = ROOT.parent / '.storage-maintenance/ai_storage_maintenance.py'
    subprocess.run([sys.executable, '-B', str(storage), '--mode', 'FreeSpace',
        '--protect-path', str(run), '--required-gib', '0.05'],
        timeout=15, check=True, creationflags=CREATION_FLAGS)
    with LOCK.open('x', encoding='utf8') as lock:
        lock.write(str(os.getpid()))
        lock.flush()
        try:
            return run_stage(source, probe, windows, run, ctl, original, released, pins)
        finally:
            ownership = os.fstat(lock.fileno())
            lock.close()
            live = LOCK.stat()
            if (live.st_dev, live.st_ino) == (ownership.st_dev, ownership.st_ino):
                LOCK.unlink()


def run_stage(source, probe, windows, run, ctl, original, released, pins):
    markers_before = {path: path.read_bytes() for path in MARKERS}
    need(all(json.loads(raw)['state'] == 'CLOSED' for raw in markers_before.values()),
         'Unclosed native owner marker')
    for _ in range(3):
        entry = preflight(probe, windows, budget=3*GIB//4)
        need(not entry['conflicts'] and entry['reason'] is None, 'Stage deferred: ' + json.dumps(entry))
        time.sleep(.25)
    ctl.mkdir(exist_ok=False)
    temp = ctl / 'temp'
    temp.mkdir()
    (ctl/'HOLD_BEFORE.json').write_bytes(original)
    (ctl/'HOLD_SCOPED.json').write_bytes(released)
    env = dict(os.environ, TEMP=str(temp), TMP=str(temp), PYTHONDONTWRITEBYTECODE='1',
        OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',
        DOTNET_GENERATE_ASPNET_CERTIFICATE='false')
    cmd = [sys.executable, '-B', str(HERE/'supervise.py'), '--run-root', str(run), '--worker', str(WORKER),
           '--job-gib','0.5','--resident-gib','0.25','--blender-threads','1','--timeout','30',
           '--','--source-ref',source,'--out',str(run/'numeric')]
    (ctl/'LAUNCH.json').write_bytes(json_bytes(dict(argv=cmd, entry=entry, source=source,
        pins={str(path): digest for path, digest in pins.items()}, holdSha256=sha(released))))
    marker = dict(state='ACTIVE', run=str(run), sourceRef=source, timeoutSeconds=30,
                  ownerPid=os.getpid(), role='tiny-cpu-api')
    lease = json_bytes(marker)
    child = watchdog = None
    report = None
    reason = None
    restored = False
    launched = False
    owns_marker = False
    inspection_error = None
    started = time.perf_counter()
    try:
        renewal = preflight(probe, windows, budget=3*GIB//4)
        need(not renewal['conflicts'] and renewal['reason'] is None, 'Stage admission changed')
        need(all(path.read_bytes() == raw for path, raw in markers_before.items()),
             'Native owner markers changed at admission')
        replace_exact(FREEZE, markers_before[FREEZE], lease)
        owns_marker = True
        replace_exact(HOLD, original, released)
        with (ctl/'SUPERVISOR.log').open('xb') as log:
            child = subprocess.Popen(cmd, cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                stdout=log, stderr=subprocess.STDOUT, creationflags=CREATION_FLAGS)
            launched = True
            cancellation = supervise.resource_safety.OwnedJobCancellation(child.kill)
            watchdog = supervise.resource_safety.ProgressWatchdog(cancellation, started+OUTER_SECONDS,
                                                                 clock=time.perf_counter)
            watchdog.start()
            while child.poll() is None:
                usage = windows.counters(child)
                sample = probe.snapshot()
                reason, _ = supervise.resource_safety.DesktopReservePolicy().reason(sample, time.perf_counter())
                if sample['scopeProcessCount'] < 100 or (usage and max(usage.values()) > GIB//4):
                    reason = 'supervisor resource scope or usage out of bounds'
                if HOLD.read_bytes() != released or FREEZE.read_bytes() != lease:
                    reason = 'stage authority changed'
                if reason or watchdog.heartbeat():
                    reason = reason or watchdog.reason
                    cancellation.close()
                    break
                time.sleep(.1)
            child.wait(timeout=3)
    finally:
        closed = False
        try:
            if watchdog is not None:
                reason = reason or watchdog.reason
                try:
                    if not watchdog.stop():
                        inspection_error = 'Outer watchdog did not stop'
                except Exception as exc:
                    inspection_error = 'Outer watchdog stop failed: ' + repr(exc)
            if child is not None and child.poll() is None:
                child.kill()
                child.wait(timeout=3)
            receipt = run/'SUPERVISION.json'
            if receipt.is_file():
                report = json.loads(receipt.read_bytes())
            census = windows.processes()
            closed = (not launched or (len(census) >= 100 and closed_child(report, census)))
        except Exception as exc:
            inspection_error = '; '.join(filter(None, (inspection_error, repr(exc))))
        finally:
            if owns_marker and HOLD.read_bytes() == released:
                # Restore restrictive admission even after an interrupted
                # run. The open freeze independently records missing closure.
                replace_exact(HOLD, released, original)
                restored = HOLD.read_bytes() == original
        marker.update(state='CLOSED' if closed and HOLD.read_bytes() == original else 'INTERRUPTED_CLOSURE_PENDING',
                      closureVerified=closed, closedUtc=datetime.now(timezone.utc).isoformat())
        if owns_marker:
            replace_exact(FREEZE, lease, json_bytes(marker))
        if child is not None:
            child._handle.Close()
        changed = [str(path) for path, digest in pins.items() if file_sha(path) != digest]
        output = dict(run=str(run), supervisorExit=None if child is None else child.returncode,
            reason=reason, restored=restored, closureVerified=closed, changedInputs=changed,
            inspectionError=inspection_error, seconds=time.perf_counter()-started, actorLoaded=False, installed=False)
        (ctl/'OUTCOME.json').write_bytes(json_bytes(output))
        print(json.dumps(output), flush=True)
    need(restored and closed and not changed and not reason and not inspection_error and child.returncode == 0,
         'Scoped CPU render did not close successfully')
    result = json.loads((run/'numeric/RENDER_POSTPROCESS_CAPABILITY.json').read_bytes())
    need(result['complete'] is True and len(result['controls']) == 3, 'Tiny render result did not pass')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
