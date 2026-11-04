"""Root-only Python/EX2 ABI proof; no Blender, GPU, assets or real-worker opt-in.

The child touches8MiB only after owned Job assignment and PREPARE. START then
releases that tiny helper to exit. Host observations are paired, non-atomic;
the raw observer checks the SAME native buffer, not an independent snapshot.
"""
import argparse
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ROOT = HERE.parents[1]
TOUCH_BYTES = 8*2**20
JOB_BYTES = 2**29
MAX_SECONDS = 60.
MAX_JSON = 64*2**10


def need(value, message):
    if not value: raise RuntimeError(message)


def write_json(path, value):
    raw = json.dumps(value, sort_keys=True, allow_nan=False).encode()
    need(len(raw) <= MAX_JSON, "Bounded probe JSON required")
    pending = path.with_name(path.name+'.pending')
    with pending.open('xb') as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    pending.rename(path)


def read_json(path):
    need(path.is_file() and 0 < path.stat().st_size <= MAX_JSON, "Bounded proof file required")
    with path.open('rb') as stream: raw = stream.read(MAX_JSON+1)
    need(len(raw) <= MAX_JSON, "Proof file grew beyond bound")
    def unique(rows):
        value = {}
        for key, child in rows:
            need(key not in value, "Duplicate proof JSON field"); value[key] = child
        return value
    return json.loads(raw, object_pairs_hook=unique,
        parse_constant=lambda value: need(False, "Nonfinite proof JSON"))


class SameBufferObserver:
    """Forward the real API unchanged, retaining at most four96-byte witnesses."""
    def __init__(self, bridge, process_handle):
        self.native = bridge.ps.GetProcessMemoryInfo
        self.handle, self.rows = process_handle, []

    def GetProcessMemoryInfo(self, handle, pointer, count):
        need(handle == self.handle and count == 96 and len(self.rows) < 4, "Exact owned EX2 observation required")
        ok = self.native(handle, pointer, count)
        if ok:
            raw = C.string_at(pointer, count)
            value = dict(cb=struct.unpack_from('<I', raw, 0)[0],
                working_set_bytes=struct.unpack_from('<Q', raw, 16)[0],
                private_commit_bytes=struct.unpack_from('<Q', raw, 72)[0],
                private_working_set_bytes=struct.unpack_from('<Q', raw, 80)[0],
                pagefile_commit_bytes=struct.unpack_from('<Q', raw, 56)[0],
                shared_commit_bytes=struct.unpack_from('<Q', raw, 88)[0])
            self.rows.append(dict(decoded=value, raw_hex=raw.hex(), sha256=hashlib.sha256(raw).hexdigest()))
        return ok

    def compare(self, index, counters):
        need(index < len(self.rows) and self.rows[index]['decoded'] == counters,
             "Production EX2 decode differs from its same native buffer")
        return dict(complete=True, same_buffer=True, independent_snapshot=False, **self.rows[index])


def run_probe(supervisor, command, source_guard, source_sha, *, bridge_factory, spawn=subprocess.Popen):
    """Actual supervisor methods; injected OS/process boundaries are for tests."""
    s = supervisor
    result = dict(schema='cat-prestart-accounting-abi-probe/1', complete=False, errors=[], cleanup_errors=[],
        native_abi_qualified=False, real_worker_opt_in_enabled=False, commit_credit_bytes=0,
        touched_bytes=TOUCH_BYTES, hard_job_bytes=JOB_BYTES, reserve_bytes=4*2**30,
        observation_scope='Paired non-atomic host observations; raw witness uses the same EX2 buffer',
        child_command=command, child_natural_exit=False, owned_output_directory=False)
    child = job = observer = None; files = []
    cancellation = None
    s.deadline = s.clock()+MAX_SECONDS
    try:
        need(s.budget == s.resident == JOB_BYTES and s.physical_prestart_credit is True,
             "Exact0.5GiB proof cap/resident policy required")
        result['source_before'] = source_guard()
        need(result['source_before'].get('complete') is True, "Initial committed source proof required")
        s.run.mkdir(parents=True, exist_ok=False)
        result['owned_output_directory'] = True
        topology = s.probe.startup['cpuTopology']['twoPhysicalCoreTrialMask']
        need(topology['physicalCoreCount'] == 2 and topology['allLogicalProcessorsPresent'],
             "Unchanged two-physical-core affinity contract required")
        result['initial_host'] = s.probe.snapshot()
        reason = s.reason(result['initial_host'], admission=True)
        need(reason is None, 'Initial full admission refused: '+str(reason))
        flags = subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS
        parent_job = s.probe.startup['currentJob']
        if parent_job['inAnyJob']:
            need(parent_job.get('memoryLimitsKnown') and parent_job.get('limitFlags', 0)&0x800,
                 "Calling Job cannot release a new owned proof helper")
            flags |= subprocess.CREATE_BREAKAWAY_FROM_JOB
        job = s.job_factory(JOB_BYTES); result['job_before_launch'] = job.usage()
        reason = s.reason(s.probe.snapshot(), admission=True)
        need(reason is None, 'Prelaunch full admission refused: '+str(reason))
        for name in ('stdout.log', 'stderr.log'): files.append((s.run/name).open('xb'))
        env = dict(os.environ, PYTHONHASHSEED='0', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='2',
            DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false', DOTNET_GENERATE_ASPNET_CERTIFICATE='false')
        child = spawn(command, cwd=ROOT, env=env, stdin=subprocess.DEVNULL, stdout=files[0], stderr=files[1], creationflags=flags)
        result['pid'] = child.pid; job.assign(child)
        need(s.windows.k.SetProcessAffinityMask(int(child._handle), 20480), "Owned helper affinity failed")
        write_json(s.run/'PREPARE', dict(schema='cat-prestart-abi-prepare/1', pid=child.pid,
            parent_pid=os.getpid(), touched_bytes=TOUCH_BYTES, source_sha256=source_sha))
        def wait_until(path):
            polls = 0
            while not path.exists():
                need(child.poll() is None, "Owned helper exited before its expected receipt")
                need(polls < 1200, "Bounded helper wait exhausted")
                reason = s.reason(s.probe.snapshot(), child.pid)
                need(reason is None, 'Unchanged running guard refused: '+str(reason))
                s.sleep(.05); polls += 1
        wait_until(s.run/'READY.json')
        ready = read_json(s.run/'READY.json')
        need(ready == dict(pid=child.pid, parent_pid=os.getpid(), touched_bytes=TOUCH_BYTES,
            touch_checksum=TOUCH_BYTES//4096), "Exact post-PREPARE touch receipt required")
        result['ready'] = ready
        bridge = bridge_factory(); observer = SameBufferObserver(bridge, int(child._handle)); bridge.ps = observer
        before = bridge.memory(int(child._handle)); result['before_ex2'] = observer.compare(0, before)
        from prestart_accounting import read_owned_prestart
        s.prestart_reader = lambda *args, **options: read_owned_prestart(*args, **options, bridge=bridge)
        decision = s.prestart_admission(child, job, s.run/'START'); result['prestart_admission'] = decision
        need(decision['proof']['complete'] is True and decision['fallbackReason'] is None,
             "Actual supported owned preSTART proof required; fallback is not ABI qualification")
        result['reader_ex2'] = observer.compare(1, decision['proof']['current_counters'])
        after = bridge.memory(int(child._handle)); result['after_ex2'] = observer.compare(2, after)
        need(len(observer.rows) == 3 and decision['physicalCreditBytes'] == result['reader_ex2']['decoded']['private_working_set_bytes']
             and decision['commitCreditBytes'] == 0
             and decision['physicalRequirementBytes'] == JOB_BYTES-decision['physicalCreditBytes']+4*2**30
             and decision['commitRequirementBytes'] == JOB_BYTES+4*2**30,
             "Actual remaining physical arithmetic or full commit requirement differs")
        host = decision['hostSample']
        result['paired_decisions'] = dict(full=s.reason(host, child.pid, admission=True),
            credited=s.reason(host, child.pid, admission=True, physical_credit=decision['physicalCreditBytes']))
        need(result['paired_decisions']['credited'] is None, "Actual credited admission refused")
        need(s.reason(s.probe.snapshot(), child.pid) is None, "Unchanged reserve/scope/conflict guard refused before release")
        result['source_before_release'] = source_guard()
        need(result['source_before_release'].get('complete') is True, "Committed sources changed before release")
        write_json(s.run/'START', dict(schema='cat-prestart-abi-release/1', pid=child.pid,
            parent_pid=os.getpid(), purpose='Exit tiny proof helper; no asset work'))
        wait_until(s.run/'CHILD.json')
        done = read_json(s.run/'CHILD.json')
        need(done == dict(pid=child.pid, parent_pid=os.getpid(), touched_bytes=TOUCH_BYTES,
            touch_checksum=TOUCH_BYTES//4096, complete=True), "Exact child completion receipt required")
        need(child.wait(timeout=5) == 0, "Owned helper did not exit naturally with zero")
        result['child_natural_exit'] = True; result['child_receipt'] = done
    except BaseException as error:
        if isinstance(error, Exception):
            result['errors'].append(repr(error)); result['traceback'] = traceback.format_exc()[-8192:]
        else: cancellation = error
    finally:
        def cleanup_error(label, error):
            nonlocal cancellation
            if isinstance(error, Exception):
                result['cleanup_errors'].append(label+': '+repr(error))
                if cancellation is not None: cancellation.add_note(label+': '+repr(error))
            elif cancellation is None: cancellation = error
            else: cancellation.add_note(label+': '+repr(error))
        if job is not None:
            try: result['job_final'] = job.usage()
            except BaseException as error: cleanup_error('Job telemetry', error)
            try: job.close()
            except BaseException as error: cleanup_error('Job close', error)
        if child is not None:
            try:
                if child.poll() is None: child.terminate()
                result['child_exit_code'] = child.wait(timeout=10)
            except BaseException as error: cleanup_error('Owned helper', error)
        for stream in files:
            try: stream.close()
            except BaseException as error: cleanup_error('Owned log', error)
        try:
            result['source_after_close'] = source_guard()
            need(result['source_after_close'].get('complete') is True, "Final committed source proof failed")
        except BaseException as error: cleanup_error('Sources', error)
    if cancellation is not None: raise cancellation
    result['complete'] = not result['errors'] and not result['cleanup_errors'] and result['child_natural_exit']
    result['native_abi_qualified'] = result['complete']
    return result


def child_main(control):
    work = (ROOT/'_work/cataphract-fast-export-20261102').resolve()
    need(control.is_dir() and control != work and control.is_relative_to(work), "Owned WORK child control directory required")
    deadline = time.monotonic()+MAX_SECONDS
    def await_file(name):
        path = control/name
        while not path.exists():
            need(time.monotonic() < deadline, "Tiny helper control deadline reached"); time.sleep(.02)
        return read_json(path)
    prepare = await_file('PREPARE')
    need(prepare.get('schema') == 'cat-prestart-abi-prepare/1' and prepare.get('pid') == os.getpid()
         and prepare.get('parent_pid') == os.getppid() and prepare.get('touched_bytes') == TOUCH_BYTES,
         "Owned PREPARE control required before touching memory")
    need(Path(__file__).stat().st_size <= MAX_JSON and hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
         == prepare.get('source_sha256'), "Tiny helper source differs from parent pin")
    blob = bytearray(TOUCH_BYTES)
    for offset in range(0, TOUCH_BYTES, 4096): blob[offset] = 1
    receipt = dict(pid=os.getpid(), parent_pid=os.getppid(), touched_bytes=len(blob), touch_checksum=sum(blob[::4096]))
    write_json(control/'READY.json', receipt)
    release = await_file('START')
    need(release.get('schema') == 'cat-prestart-abi-release/1' and release.get('pid') == os.getpid()
         and release.get('parent_pid') == os.getppid(), "Owned START release required")
    write_json(control/'CHILD.json', dict(receipt, complete=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--child', action='store_true'); parser.add_argument('--control', type=Path)
    parser.add_argument('--out', type=Path); parser.add_argument('--source-ref')
    args = parser.parse_args()
    if args.child:
        need(args.control is not None and args.out is None and args.source_ref is None, "Exact child control required")
        child_main(args.control.resolve()); return
    need(args.out is not None and args.source_ref is not None and args.control is None, "Root output/source pin required")
    from hybrid_batch_probe import pin_sources
    import supervise
    from prestart_accounting import NativeReadBridge
    paths = [Path(__file__).resolve(), HERE/'prestart_accounting.py', HERE/'supervise.py', HERE/'hybrid_batch_probe.py',
        supervise.SPEED/'profile_run.py', supervise.SPEED/'system_probe.py', supervise.support.LEGACY]
    expected = pin_sources(args.source_ref, paths=paths)
    def guard():
        need(pin_sources(args.source_ref, paths=paths) == expected, "Pinned proof sources changed")
        return dict(complete=True, source_ref=args.source_ref, source_files=expected)
    out = args.out.resolve()
    need(out != supervise.WORK.resolve() and out.is_relative_to(supervise.WORK.resolve()), "Fresh owned proof output required")
    s = supervise.PilotSupervisor(out, Path(__file__).resolve(), job_gib=.5, resident_gib=.5,
        timeout=MAX_SECONDS, physical_prestart_credit=True)
    s.probe, s.windows = supervise.MemoryProbe(), supervise.legacy.Windows()
    command = [sys.executable, '-I', '-B', str(Path(__file__).resolve()), '--child', '--control', str(out)]
    value = run_probe(s, command, guard, expected[Path(__file__).resolve().relative_to(ROOT).as_posix()]['sha256'],
        bridge_factory=NativeReadBridge)
    if value['owned_output_directory']: write_json(out/'ABI_PROOF.json', value)
    need(value['complete'], 'Owned ABI proof failed; real-worker opt-in remains unqualified')


if __name__ == '__main__': main()
