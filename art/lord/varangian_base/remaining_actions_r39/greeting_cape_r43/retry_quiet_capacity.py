"""Resource-only fresh solve: zero Blender processes and16GiB held60s.

Run with the same --freeze/--stage solve/--resource-grant flags as the frozen
V3 dispatcher. --self-check runs bounded source/gate tests without a Windows
inventory, Popen, Blender, file writes or queue. No existing wrapper is edited.
Native wall1500s, solve work1200s, live reserve2GiB, twoCPU/BelowNormal stay exact.
The1800s prequeue may refuse; entry conditions do not reserve future capacity.
"""
import argparse
import ast
import ctypes
from ctypes import wintypes
import hashlib
import json
from pathlib import Path
import sys
import time

OWN = Path(__file__).resolve().parent
CASE = Path('D:/CodexArtWork/Lord_Greeting_Cape_R43/cloth_tailored_r2')
FREEZE_SHA = '355717075d1d51616560f67a4298c6b822838e0e68c052c8dc6fd906cb977372'
AFTER_MOVE = CASE.parent / 'resource_failure_exclusive_r2/AFTER_MOVE.json'
AFTER_MOVE_SHA = '89aeb0a09fc2d8cb003cbe874154f1e47c207a408d9fd942f478fba2774c860f'
FAILURE = CASE / 'dispatch_solve_memory_refused_exclusive_20261016/COMPLETED.json'
FAILURE_SHA = 'bb3f5f327c7458579330cc39690e1be966f287835b405d3f4e4ebc7a92849315'
FAILED_SOLVE = FAILURE.with_name('SOLVE_FREEZE.json')
FAILED_SOLVE_SHA = '74f1357348337727d15d2ec066c0180c8b7b8f60a483407fb39b1f8a753aeab1'
FAILED_LAUNCH = CASE / 'EXCLUSIVE_SOLVE_LAUNCH_memory_refused_20261016.json'
FAILED_LAUNCH_SHA = '4233a1201fbc770691269076e42fde9b28895d98290b48e8d6d381bf1eda99f8'


def require(value, message):
    if not value:
        raise ValueError(message)


class ProcessEntry32(ctypes.Structure):
    _fields_ = [('dwSize', wintypes.DWORD), ('cntUsage', wintypes.DWORD),
                ('th32ProcessID', wintypes.DWORD), ('th32DefaultHeapID', ctypes.c_size_t),
                ('th32ModuleID', wintypes.DWORD), ('cntThreads', wintypes.DWORD),
                ('th32ParentProcessID', wintypes.DWORD), ('pcPriClassBase', wintypes.LONG),
                ('dwFlags', wintypes.DWORD), ('szExeFile', wintypes.WCHAR * 260)]


def blender_inventory():
    """Read-only Toolhelp process snapshot; never open/control process handles."""
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    kernel.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(ProcessEntry32)]
    kernel.Process32FirstW.restype = wintypes.BOOL
    kernel.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(ProcessEntry32)]
    kernel.Process32NextW.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    snapshot = kernel.CreateToolhelp32Snapshot(2, 0)  # TH32CS_SNAPPROCESS
    if snapshot == ctypes.c_void_p(-1).value or not snapshot:
        raise ctypes.WinError(ctypes.get_last_error(), 'Read-only process snapshot failed')
    try:
        entry = ProcessEntry32(); entry.dwSize = ctypes.sizeof(entry)
        okay = kernel.Process32FirstW(snapshot, ctypes.byref(entry)); result = []
        while okay:
            name = entry.szExeFile
            if name.casefold() == 'blender.exe':
                result.append(dict(pid=int(entry.th32ProcessID), executable=name,
                                   parent_pid=int(entry.th32ParentProcessID)))
            okay = kernel.Process32NextW(snapshot, ctypes.byref(entry))
        error = ctypes.get_last_error()
        if error != 18:  # ERROR_NO_MORE_FILES is the only normal enumeration end.
            raise ctypes.WinError(error, 'Read-only process enumeration incomplete')
        return sorted(result, key=lambda row: row['pid'])
    finally:
        if not kernel.CloseHandle(snapshot):
            raise ctypes.WinError(ctypes.get_last_error(), 'Own snapshot handle close failed')


def quiet_ready(available_gib, processes):
    require(type(available_gib) in (int, float) and 0 <= available_gib < float('inf'),
            'Finite actual available RAM observation required')
    require(isinstance(processes, list), 'Complete process inventory list required')
    return available_gib >= 16. and not processes


def fresh_launch_guard(api, gate_start, record, inventory, verify, clock=time.monotonic):
    """Called inside the original retained-handle factory immediately pre-Popen."""
    verify()  # May hash large files: perform it BEFORE the fresh capacity read.
    processes = inventory()  # Errors propagate; an unknown inventory is not quiet.
    available = api.ram()
    require(quiet_ready(available, processes) and clock()-gate_start < 1800,
            'Fresh zero-Blender/16GiB/1800s gate refused before child')
    record['actual_pre_popen_available_gib'] = available
    record['actual_pre_popen_other_blender_processes'] = processes


def failure_evidence(c):
    mapping = {str(AFTER_MOVE): AFTER_MOVE_SHA, str(FAILURE): FAILURE_SHA,
               str(FAILED_SOLVE): FAILED_SOLVE_SHA, str(FAILED_LAUNCH): FAILED_LAUNCH_SHA}
    c.verify_files(mapping)  # Missing or edited failure proof refuses before queue.
    failed, preserved = c.read(FAILURE), c.read(AFTER_MOVE)
    require(failed['caller_exit_code'] == failed['exit_code'] == 1
            and 'below2GiB' in failed['termination']
            and failed['parent_freeze_sha256'] == FREEZE_SHA
            and failed['freeze_sha256'] == FAILED_SOLVE_SHA
            and failed['source_hash_unchanged'] is True and failed['freeze_snapshot_unchanged'] is True,
            'Exact second preserved memory failure required')
    require(preserved['status'] == 'ALL_SECOND_FAILED_BYTES_PRESERVED'
            and preserved['source_or_prepared_input_changed'] is False
            and preserved['fresh_simulation_required'] is True,
            'Complete preserved failed directories and fresh-solve requirement missing')
    for row in preserved['mapping']:
        for relative, digest in row['files'].items():
            path = Path(row['archive']) / relative
            mapping[str(path)] = digest
    mapping[preserved['launch_proof']['archive']] = preserved['launch_proof']['sha256']
    c.verify_files(mapping)
    return mapping


def resource_source(text):
    """Only startup capacity/process observations change in the existing V7 host."""
    changes = {
        "'entry_gib': 6.": "'entry_gib': 16.",
        "'stable_seconds': 15.": "'stable_seconds': 60.",
        "'gate_seconds': 300.": "'gate_seconds': 1800.",
        'now - gate_start < 300': 'now - gate_start < 1800',
        'now - stable_start >= 15': 'now - stable_start >= 60',
        'now = time.monotonic(); ram = api.ram()':
            'now = time.monotonic(); running_blenders = QUIET_INVENTORY(); ram = api.ram()',
        'if ram >= 6:': 'if QUIET_READY(ram, running_blenders):',
        "'continuous_entry_seconds': 0. if stable_start is None else now - stable_start":
            "'continuous_entry_seconds': 0. if stable_start is None else now - stable_start,\n"
            "                                                       'other_blender_processes': running_blenders",
        'Stable6GiB memory gate did not open; no native launch':
            'Quiet zero-Blender/16GiB/60s gate did not open; no native launch',
        "                fresh=api.ram()\n"
        "                c.require(fresh>=6. and time.monotonic()-gate_start<300, 'Fresh6GiB/300s gate refused before child')\n"
        "                record['actual_pre_popen_available_gib']=fresh":
            '                QUIET_LAUNCH_GUARD(api, gate_start, record)',
    }
    for before, after in changes.items():
        require(text.count(before) == 1, 'Frozen resource host anchor differs:' + before[:100])
        text = text.replace(before, after)
    return text


def self_check():
    """Controlled boundaries only; actual Windows inventory/Popen are NOT called."""
    sys.path.insert(0, str(OWN / 'cloth_adapter_v3'))
    from case_common import host_source, PIPE
    text = resource_source(host_source(PIPE / 'dispatch_v7/dispatch_v7.py'))
    compile(text, '<quiet-capacity-host>', 'exec')
    require(not quiet_ready(64., [dict(pid=7, executable='blender.exe')]), 'Other Blender must refuse')
    require(not quiet_ready(15.999, []), 'Low memory must refuse')
    require(quiet_ready(16., []), 'Exact16GiB/empty inventory should be eligible')
    require('now - stable_start >= 60' in text and 'now - gate_start < 1800' in text,
            'Actual sustained/prequeue constants differ')
    calls = []; record = {}
    class API:
        def ram(self): return 32.
    def absent_failure(): raise FileNotFoundError('Synthetic missing preserved failure')
    def inventory_error(): raise OSError('Synthetic unreadable process snapshot')
    def refused(inventory, verify, available=32., elapsed=61.):
        class ResourceAPI:
            def ram(self): return available
        try:
            fresh_launch_guard(ResourceAPI(), 0., {}, inventory, verify, clock=lambda: elapsed)
        except (ValueError, OSError):
            return
        raise AssertionError('Unsafe synthetic launch boundary was accepted')
    refused(lambda: [dict(pid=7, executable='blender.exe')], lambda: None)
    refused(lambda: [], lambda: None, available=15.999)
    refused(lambda: [], absent_failure)
    refused(inventory_error, lambda: None)
    refused(lambda: [], lambda: None, elapsed=1800.)
    fresh_launch_guard(API(), 0., record, lambda: [], lambda: calls.append('verified'), clock=lambda: 61.)
    require(calls == ['verified'] and record['actual_pre_popen_other_blender_processes'] == [],
            'Actual fresh guard controlled positive boundary failed')
    class MissingProof:
        def verify_files(self, mapping): raise FileNotFoundError('Synthetic missing archived proof')
    try:
        failure_evidence(MissingProof())
    except FileNotFoundError:
        pass
    else:
        raise AssertionError('Missing failure proof passed actual retry precondition')
    for unchanged in ("'wall_seconds': 1500.", 'total_wall_bound_seconds=1500',
                      "'reserve_gib': 2.", "'-t', '2'", 'subprocess.BELOW_NORMAL_PRIORITY_CLASS'):
        require(unchanged in text, 'Protected native/resource condition missing:' + unchanged)
    return dict(status='PASS BOUNDED SOURCE/GATE SELF CHECK ONLY',
        wrapper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        actual_transformed_host_sha256=hashlib.sha256(text.encode()).hexdigest(),
        refused=['other_blender', 'low_memory', 'missing_failure_proof', 'inventory_error', 'expired1800s'],
        exact16gib_empty_process_boundary=True, actual_sustained_seconds=60,
        native_wall_seconds=1500, solve_work_seconds=1200, live_reserve_gib=2, cpu_threads=2,
        Popen_calls=0, actual_process_inventories=0, native_launches=0,
        limits='Synthetic capacity/failure boundaries and actual transformed source compilation. Actual60s sampling/Toolhelp/native/cloth completion not run.')


def main():
    if '--self-check' in sys.argv[1:]:
        print(json.dumps(self_check(), indent=2)); return 0
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('--freeze', type=Path, required=True)
    parser.add_argument('--stage', choices=('solve',), required=True)
    args, _ = parser.parse_known_args()
    sys.path.insert(0, str(OWN / 'cloth_adapter_v3'))
    from case_common import install, case_from_freeze, load, host_source, PIPE, MONITOR, OWN as ADAPTER
    case = case_from_freeze(args.freeze)
    require(case == CASE.resolve() and args.freeze.resolve() == (case / 'FREEZE.json').resolve(),
            'Exact existing R43 tailored case/parent freeze required')
    c = install(case); require(c.sha(args.freeze) == FREEZE_SHA, 'Exact prepared parent freeze changed')
    parent = c.read(args.freeze); c.validate_freeze(parent)
    require(not (case / 'dispatch_solve').exists() and not Path(parent['native_out']).exists(),
            'Previous native and dispatch output must be archived; fresh solve only')
    evidence = failure_evidence(c)
    old_solve = c.read(FAILED_SOLVE); c.validate_freeze(old_solve); c.validate_prepared(old_solve)
    evidence.update(old_solve['prepared_sha256'])
    evidence[str(args.freeze.resolve())] = FREEZE_SHA
    evidence[str(Path(__file__).resolve())] = c.sha(__file__)
    source = PIPE / 'dispatch_v7/dispatch_v7.py'; text = resource_source(host_source(source))
    proof = dict(status='RESOURCE_ONLY_QUIET_CAPACITY_RETRY_INPUT', wrapper_sha256=c.sha(__file__),
        parent_freeze_sha256=FREEZE_SHA, failure_receipt_sha256=FAILURE_SHA,
        preserved_archive_sha256=AFTER_MOVE_SHA, actual_host_source_sha256=hashlib.sha256(text.encode()).hexdigest(),
        original_host_source_sha256=c.sha(source), evidence_sha256=evidence,
        entry_ram_gib=16, entry_sustained_seconds=60, require_zero_other_blender_processes=True,
        inventory='Read-only Toolhelp32 process snapshot; fail closed on any inventory error',
        pre_native_wait_bound_seconds=1800, native_wall_seconds=1500, native_solve_work_seconds=1200,
        live_reserve_gib=2, cpu_threads=2, priority='BelowNormal', other_jobs_controlled=False,
        body_geometry_clock_physics_native_stage_sources_changed=False,
        scope='Fresh full solve from exact same initial input; no checkpoint resume. Capacity can change after launch; original live reserve monitor remains authoritative.')
    proof_path = case / 'QUIET_CAPACITY_SOLVE_LAUNCH.json'
    require(not proof_path.exists(), 'Unique quiet-capacity launch proof already exists; preserve it')
    c.write(proof_path, proof); evidence[str(proof_path)] = c.sha(proof_path)
    def verify(): c.verify_files(evidence)
    def guard(api, gate_start, record):
        return fresh_launch_guard(api, gate_start, record, blender_inventory, verify)
    load('owned_process', MONITOR)
    module = load('_r43_quiet_capacity_retry_dispatch', source, text)
    require(module.c is c, 'Resource-only wrapper lost frozen native contract')
    module.OWN = ADAPTER; module.R43_MONITOR_PATH = MONITOR
    module.QUIET_READY = quiet_ready; module.QUIET_INVENTORY = blender_inventory; module.QUIET_LAUNCH_GUARD = guard
    return module.main()


if __name__ == '__main__':
    raise SystemExit(main())
