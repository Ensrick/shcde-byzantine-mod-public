"""Dated R43 CPU-cloth9GiB admission and guardian; never edits cloth code.

--check is read-only. --run uses the separately pinned resource-only9GiB
dispatcher, retaining all original cloth gates and16GiB both-commit admission.
The independent guardian receives a duplicate of THIS launch's original PS
Popen handle. It can terminate only that process object, closing its capped Job.
Fixture qualification is a different 128 MiB Job, never real-run admission.
"""
import argparse
import ctypes as C
from ctypes import wintypes as W
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import uuid

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[5]
R43 = OWN.parent
GIB = 2**30
HIDDEN = REPO / 'tools/selftest/HiddenDesktopProcess.cs'
HIDDEN_SHA = '62bac34b9e02f14ce3c706d88d02698a53b064e7a92898eb3c58ebe6f1e88408'
PROBE = REPO / 'runtime/cataphract-export-speed-20261029/system_probe.py'
PROBE_SHA = 'e230b8129d2e7c9284bfd61ff98996888238aaa7f6a01cda46f9939b0af97098'
LEGACY = R43 / 'retry_quiet_capacity.py'
LEGACY_SHA = '1798fec6de14c89cdb1057d5c39a45048c97f3c1aac0cbebe7cac8f887c6cd30'
CPU_DISPATCH = OWN / 'cpu_cloth_dispatch.py'
CPU_DISPATCH_SHA = '768f71618552110d53e9562707c878d0dcdfd16405936b51ce86dbb85a8c9cf6'
FREEZE_SHA = '355717075d1d51616560f67a4298c6b822838e0e68c052c8dc6fd906cb977372'
AUDIT_SCHEMA = 'lord_r43_cpu_saved_audit_9gib_launch/1'
MEDIA_SCHEMA = 'lord_r43_cpu_diagnostic_media_9gib_launch/1'
CPU_MEDIA = OWN/'next_stage_20261208/package_diagnostic_320_v2.py'
CPU_MEDIA_SHA = '7a81fbb97568998ab0da44366bcf6b548944b41a02ffb36850c99d689d596050'
DIAGNOSTIC_RENDER_SCHEMA = 'lord_r43_cpu_cycles_diagnostic_render_9gib_launch/1'
CPU_DIAGNOSTIC_RENDER = OWN/'next_stage_20261208/cpu_render_diagnostic_v2.py'
CPU_DIAGNOSTIC_RENDER_SHA = 'add54f6b78229fcd995c901ec1b0552985c9caf73e8e3bb4ee65c1a263f47478'
CPU_AUDIT = OWN/'next_stage_20261208/cpu_saved_audit.py'
CPU_AUDIT_SHA = '9efd180b03b6d963e7fe80dddc2cbd862f2da2226c0ab39e3491a92c6a9f251b'
PARENT_AUDIT = R43/'audit_exclusive.py'
PARENT_AUDIT_SHA = '338ae949795355506aaca54d7bf63f1c8ca97af4c81d5162cba4adf1a6e82ef7'
OWN_CODE = ('envelope.py', 'run_host.ps1', 'tiny_fixture.py')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'Duplicate JSON key')
        result[key] = value
    return result


def open_shared_read(path):
    """A snapshot reader must not deny the producer's atomic rename on Windows."""
    if os.name != 'nt':
        return Path(path).open('rb')
    import msvcrt
    kernel = C.WinDLL('kernel32', use_last_error=True)
    kernel.CreateFileW.argtypes = [W.LPCWSTR, W.DWORD, W.DWORD, C.c_void_p,
                                  W.DWORD, W.DWORD, W.HANDLE]
    kernel.CreateFileW.restype = W.HANDLE
    kernel.CloseHandle.argtypes = [W.HANDLE]; kernel.CloseHandle.restype = W.BOOL
    # GENERIC_READ, SHARE_READ|SHARE_WRITE|SHARE_DELETE, OPEN_EXISTING.
    handle = kernel.CreateFileW(str(Path(path)), 0x80000000, 7, None, 3, 0, None)
    if handle == C.c_void_p(-1).value:
        raise C.WinError(C.get_last_error(), 'Shared-delete JSON read open failed')
    try:
        descriptor = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    except BaseException:
        if not kernel.CloseHandle(handle):
            raise C.WinError(C.get_last_error(), 'JSON read handle close failed')
        raise
    # The descriptor owns the native handle from here on, including exceptions.
    try:
        return os.fdopen(descriptor, 'rb')
    except BaseException:
        os.close(descriptor)
        raise


def sharing_retry(operation, deadline, allow_missing=False):
    """One250ms budget; ENOENT is opt-in for dynamic handshakes only."""
    last_sharing_error = None
    while True:
        if time.perf_counter() >= deadline:
            if last_sharing_error is not None:
                raise last_sharing_error
            raise TimeoutError('JSON I/O exceeded250ms deadline')
        try:
            value = operation()
        except OSError as error:
            remaining = deadline-time.perf_counter()
            code = getattr(error, 'winerror', None)
            transient_missing = allow_missing and (code == 2 or code is None and error.errno == 2)
            if (code not in (32, 33) and not transient_missing) or remaining <= 0:
                raise
            last_sharing_error = error
            time.sleep(min(.01, remaining))
            continue
        if time.perf_counter() > deadline:
            raise TimeoutError('JSON I/O exceeded250ms deadline')
        return value


def read(path, limit=2*1024*1024, dynamic=False):
    deadline = time.perf_counter()+.25
    def once():
        with open_shared_read(path) as stream:
            data = stream.read(limit+1)
        require(len(data) <= limit, 'Oversized receipt/manifest')
        return json.loads(data, object_pairs_hook=unique_object,
                          parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))
    return sharing_retry(once, deadline, allow_missing=dynamic)


def read_handshake(path, limit=2*1024*1024):
    return read(path, limit, dynamic=True)


def write(path, value):
    deadline = time.perf_counter()+.25
    path = Path(path)
    temporary = path.with_name(path.name + '.tmp')
    data = json.dumps(value, indent=2, allow_nan=False)+'\n'
    def once():
        temporary.write_text(data, encoding='utf-8')
        if os.name == 'nt' and path.exists():
            # MoveFileEx(REPLACE_EXISTING), used by Path.replace, can reject an
            # open destination even with SHARE_DELETE. ReplaceFile supports it.
            kernel = C.WinDLL('kernel32', use_last_error=True)
            kernel.ReplaceFileW.argtypes = [W.LPCWSTR, W.LPCWSTR, W.LPCWSTR,
                                           W.DWORD, C.c_void_p, C.c_void_p]
            kernel.ReplaceFileW.restype = W.BOOL
            if not kernel.ReplaceFileW(str(path), str(temporary), None, 0, None, None):
                raise C.WinError(C.get_last_error(), 'Atomic existing JSON replacement failed')
        else:
            temporary.replace(path)  # Initial publication: no destination yet.
    sharing_retry(once, deadline)


def utc_ms():
    return time.time_ns() // 1_000_000


def absolute(value):
    require(isinstance(value, str) and Path(value).is_absolute(), 'Absolute path required')
    return Path(value).resolve()


def verify_files(mapping):
    require(type(mapping) is dict and bool(mapping), 'Nonempty exact input map required')
    for path, expected in mapping.items():
        require(re.fullmatch('[0-9a-f]{64}', expected or '') is not None,
                'Invalid input SHA256')
        require(digest(absolute(path)) == expected, 'Input changed: '+path)


def validate_manifest(value, fixture=False):
    audit = not fixture and value.get('schema') == AUDIT_SCHEMA
    render = not fixture and value.get('schema') == DIAGNOSTIC_RENDER_SCHEMA
    media = not fixture and value.get('schema') == MEDIA_SCHEMA
    fields = {'schema', 'input_files', 'python_path', 'pwsh_path', 'output_root',
              'scope_process_minimum'}
    if not fixture:
        fields |= {'freeze_path', 'freeze_sha256'}
    if audit:
        fields |= {'solve_freeze_path', 'solve_freeze_sha256', 'candidate_path', 'candidate_sha256', 'audit_out'}
    if render:
        fields |= {'blender_path','blender_sha256','scene_path','scene_sha256','plan_path','plan_sha256',
                   'render_grant','work_seconds','output_budget_bytes','audit_receipt_path','audit_receipt_sha256'}
    if media:
        fields |= {'media_render_receipt_path','media_render_receipt_sha256','audit_receipt_path',
                   'audit_receipt_sha256','media_output','media_receipt','media_work_seconds'}
    metadata = {'scope_evidence', 'review_output', 'preserved_appearance', 'stage',
                'rendering_authorized_by_this_packet'}
    require(fields <= set(value) <= fields | metadata, 'Launch manifest fields differ')
    if 'rendering_authorized_by_this_packet' in value:
        require(value['rendering_authorized_by_this_packet'] is render,
                'This envelope does not authorize rendering')
    if 'stage' in value:
        require(value['stage'] == ('tiny lifecycle fixture only' if fixture else 'CPU saved audit only' if audit else 'CPU Cycles diagnostic render only' if render else 'CPU diagnostic media only' if media else 'CPU cloth solve only'),
                'This envelope has no render/GPU role')
    require(value['schema'] == ('lord_r43_tiny_fixture_launch/1' if fixture
                               else AUDIT_SCHEMA if audit else DIAGNOSTIC_RENDER_SCHEMA if render else MEDIA_SCHEMA if media else 'lord_r43_cpu_cloth_9gib_launch/1'), 'Launch schema differs')
    require(type(value['scope_process_minimum']) is int
            and value['scope_process_minimum'] >= 341, 'Dated full-host process floor341 required')
    mapping = value['input_files']
    require(type(mapping) is dict and 2 <= len(mapping) <= 256, 'Finite input map required')
    must = {str(HIDDEN): HIDDEN_SHA, str(PROBE): PROBE_SHA}
    for name in OWN_CODE:
        must[str(OWN/name)] = digest(OWN/name)
    python = absolute(value['python_path']); pwsh = absolute(value['pwsh_path'])
    require(python.name.casefold() == 'python.exe', 'Bound Python executable required')
    require(os.path.samefile(python, sys.executable), 'Run with the SHA-bound Python executable')
    require(pwsh.name.casefold() == 'pwsh.exe', 'PowerShell7 pwsh executable required')
    for executable in (python, pwsh):
        require(str(executable) in mapping, 'Executable absent from input map')
    if not fixture:
        freeze = absolute(value['freeze_path'])
        require(freeze == Path('D:/CodexArtWork/Lord_Greeting_Cape_R43/cloth_tailored_r2/FREEZE.json'),
                'Exact original R43 case required')
        require(value['freeze_sha256'] == FREEZE_SHA, 'Original tailored freeze required')
        must[str(freeze)] = FREEZE_SHA
        must[str(LEGACY)] = LEGACY_SHA
        must[str(CPU_DISPATCH)] = CPU_DISPATCH_SHA
    if audit:
        case = absolute(value['freeze_path']).parent
        solve = absolute(value['solve_freeze_path'])
        require(solve == case/'dispatch_solve/SOLVE_FREEZE.json', 'Exact completed solve freeze required')
        candidate = absolute(value['candidate_path'])
        audit_out = absolute(value['audit_out'])
        require(audit_out.is_relative_to(case) and audit_out != case, 'Audit output must stay in exact case')
        for key in ('solve_freeze_sha256', 'candidate_sha256'):
            require(isinstance(value[key], str) and re.fullmatch('[0-9a-f]{64}', value[key]), 'Exact audit authority SHA required')
        must[str(solve)] = value['solve_freeze_sha256']
        must[str(candidate)] = value['candidate_sha256']
        must[str(CPU_AUDIT)] = CPU_AUDIT_SHA
        must[str(PARENT_AUDIT)] = PARENT_AUDIT_SHA
        must[str(R43.parent/'cloth_pipeline/saved_audit_v8/run_saved_audit_v8.py')] = 'c24c0b37380eb9330af551f4e922f8668bc3726c57b3b554d575938b3d4ccf74'
    if render:
        blender = absolute(value['blender_path'])
        require(blender.name.casefold() == 'blender.exe', 'Pinned Blender executable required')
        for key in ('blender_sha256','scene_sha256','plan_sha256','audit_receipt_sha256'):
            require(isinstance(value[key],str) and re.fullmatch('[0-9a-f]{64}',value[key]), 'Render authority SHA required:'+key)
        for field, hash_field in (('blender_path','blender_sha256'),('scene_path','scene_sha256'),
                                  ('plan_path','plan_sha256'),('audit_receipt_path','audit_receipt_sha256')):
            must[str(absolute(value[field]))] = value[hash_field]
        must[str(CPU_DIAGNOSTIC_RENDER)] = CPU_DIAGNOSTIC_RENDER_SHA
        must[str(OWN/'next_stage_20261208/cpu_render_diagnostic_v1.py')] = '8bf975903a0482c2778e826abf18c924eaf37207b6eb9cf91d31dcff4e9c6a11'
        must[str(OWN/'next_stage_20261208/cpu_render_v2.py')] = '74b15e92d9d64f04100159b9f3dbd97334ac49805972151df6c42e627970a2b7'
        must[str(OWN/'next_stage_20261208/cpu_render.py')] = 'de46b06cc1f8cf3af84d9583024b07c1d9e537c2b0768238141443f1b581e74b'
        must[str(R43.parent/'greeting_r42/render.py')] = 'c3ec381486e3e8cc4bab8ddee35da582d6ae72fd84bce7876016b8d7d8212cea'
        must[str(R43.parent/'greeting_r42/prepare_render.py')] = '773325b7f6a6fb43e1da0c7657c491ff25383e6228b0212da8370b6358ce79c7'
    if media:
        for field, hash_field in (('media_render_receipt_path','media_render_receipt_sha256'),
                                  ('audit_receipt_path','audit_receipt_sha256')):
            require(isinstance(value[hash_field],str) and re.fullmatch('[0-9a-f]{64}',value[hash_field]),
                    'Media authority SHA required:'+hash_field)
            must[str(absolute(value[field]))] = value[hash_field]
        must[str(CPU_MEDIA)] = CPU_MEDIA_SHA
        must[str(REPO/'art/lord/varangian_base/remaining_actions_r39/media/common.py')] = '3c8d39bd978a9afe1b086f3cfd60127ce90f3f1cca81a48091615afc64a9f908'
        must[str(REPO/'art/lord/varangian_base/remaining_actions_r39/media/pixel_guard.py')] = 'bae47456d070bc0e9dda9096696fe2f44ccaa84217f9c6a90b7713972349fede'
        must[str(REPO/'art/lord/varangian_base/remaining_actions_r39/greeting_r42/package_v2.py')] = 'bb0134c170a5ade5fa98d41b09f18ec3782d4cc8928d49d3a355ce1669c30c20'
        local = Path(os.environ['LOCALAPPDATA'])
        must[str(local/'Programs/Python/Python313/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe')] = '2ce797a0f88d7f067180338fb227f7b1928ea727bd9a4d7a1d022f7c52af71a3'
        must[str(local/'Programs/youtube-dl-gui/resources/app.asar.unpacked/binaries/ffprobe.exe')] = 'ae5db42a4b7d7fa719a325082e447adb5df674a69935117eb9dff2292a1f23ec'
    for path, expected in must.items():
        require(mapping.get(path) == expected, 'Required source/input pin missing: '+path)
    absolute(value['output_root'])
    verify_files(mapping)
    if render:
        validate_cpu_diagnostic_render_authority(value, mapping)
    if media:
        validate_diagnostic_media_authority(value,mapping)
    return value



def validate_cpu_diagnostic_render_authority(value, mapping):
    private = (REPO/'.codex-tmp/lord-greeting-preview-20261208').resolve()
    plan_path = absolute(value['plan_path'])
    require(plan_path.is_relative_to(private) and plan_path != private, 'Private C render PLAN required')
    require(value['render_grant'] == 'R43_CPU_RENDER_DIAGNOSTIC_V2_20261208_1'
            and type(value['work_seconds']) is int and value['work_seconds'] == 1200
            and type(value['output_budget_bytes']) is int and value['output_budget_bytes'] == 805306368,
            'Only the fixed CPU1200s/0.75GiB render role is permitted')
    scene = absolute(value['scene_path'])
    require(scene == Path('D:/CodexArtBackups/lord-varangian/greeting_cape_r43/greeting_cape_r43_tailored2/Lord_R39_greeting_cape_r43_tailored2_Cape.blend')
            and value['scene_sha256'] == '8e1960dc2c5a9082f4732444a6d16a108472dc0257c674a85c1a9fedc6381779',
            'Exact completed8e render scene required')
    audit_path = absolute(value['audit_receipt_path'])
    require(value['audit_receipt_sha256'] == 'e7088b198af35579512ca2e07f1fbc29da578e2a7f55efef5aa8ecf2de8ec057', 'Exact actual rejected audit SHA required')
    audit = read(audit_path)
    require(audit.get('status') == 'REJECT: actual measured contact(s); no promotion'
            and audit.get('candidate_sha256') == value['scene_sha256'], 'Exact rejected saved audit required for WIP diagnostic only')
    for key, expected in (('actual_saved_integer_contact_frames',433),('actual_self_frames',433),
            ('raw_replay_half_and_integer_samples',865),('total_body_crossings',294),('total_nonadjacent_self_crossings',1229)):
        require(type(audit.get(key)) is int and audit[key] == expected, 'Saved audit render prerequisite differs:'+key)
    plan = read(plan_path)
    require(plan.get('schema') == 'lord_r43_cpu_cycles_diagnostic_render_plan/2'
            and plan.get('status') == 'FROZEN_DIAGNOSTIC_CONTACT_REJECT'
            and plan.get('role') == 'cpu_cycles_diagnostic_bank'
            and plan.get('resource_grant') == value['render_grant']
            and plan.get('max_work_seconds') == 1200 and plan.get('outer_wall_seconds') == 1500
            and plan.get('output_budget_bytes') == 805306368,
            'CPU render PLAN role/grant/deadline/budget differs')
    require(absolute(plan['scene']) == scene and plan['scene_sha256'] == value['scene_sha256']
            and absolute(plan['audit_receipt']) == audit_path
            and plan.get('audit_receipt_sha256') == 'e7088b198af35579512ca2e07f1fbc29da578e2a7f55efef5aa8ecf2de8ec057', 'PLAN actual scene/audit binding differs')
    require(plan.get('diagnostic_only') is True
            and all(plan.get(key) is False for key in ('author_approved','export_allowed','install_allowed')),
            'WIP diagnostic forbids approval, export and installation')
    receipt = absolute(plan['receipt']); output = absolute(plan['output'])
    require(receipt.is_relative_to(private) and receipt != private and receipt != plan_path,
            'Private C render receipt required')
    require(output.parent == Path('C:/CodexArtReviews') and output.name.startswith('lord-greeting-'),
            'Fresh direct C review frame bank required')
    require(plan.get('dimensions') == [320,384], 'Exact fast diagnostic dimensions required')
    progress = absolute(plan['progress'])
    require(progress.is_relative_to(private) and progress not in (private,plan_path,receipt),
            'Strict private diagnostic timing path required')
    require(plan.get('frames') == list(range(0,433,2))
            and plan.get('views') == {'front_quarter':[3,-4,.1],'rear_quarter':[-3,4,.1],'right_side':[-4,0,.1]},
            'Original complete camera/frame plan required')
    require(type(plan.get('dependencies')) is dict and bool(plan['dependencies']), 'Frozen render dependency closure required')
    for path, digest_value in plan['dependencies'].items():
        require(mapping.get(path) == digest_value, 'PLAN dependency omitted from launch closure:'+path)



def validate_diagnostic_media_authority(value, mapping):
    private = (REPO/'.codex-tmp/lord-greeting-preview-20261208').resolve()
    render_path = absolute(value['media_render_receipt_path'])
    receipt = absolute(value['media_receipt'])
    audit_path = absolute(value['audit_receipt_path'])
    output = absolute(value['media_output'])
    require(render_path == private/'DIAGNOSTIC_RENDER_V2.json'
            and receipt == private/'DIAGNOSTIC_MEDIA_V2.json', 'Exact private diagnostic media receipts required')
    require(output.name == 'media' and output.parent.parent == Path('C:/CodexArtReviews')
            and output.parent.name.startswith('lord-greeting-') and output.drive.upper() == 'C:',
            'Diagnostic media output must stay in the current C review')
    require(type(value['media_work_seconds']) is int and value['media_work_seconds'] == 180,
            'Diagnostic media has a180s worker bound')
    require(value['audit_receipt_sha256'] == 'e7088b198af35579512ca2e07f1fbc29da578e2a7f55efef5aa8ecf2de8ec057', 'Exact actual rejected audit SHA required')
    audit, render_receipt = read(audit_path), read(render_path)
    require(audit.get('status') == 'REJECT: actual measured contact(s); no promotion'
            and render_receipt.get('audit_status') == audit['status'], 'Retain actual rejected audit verdict')
    require(render_receipt.get('status') == 'COMPLETE_WIP_CONTACT_AUDIT_FAILED_CPU_RENDER_BANK'
            and render_receipt.get('diagnostic_only') is True
            and all(render_receipt.get(key) is False for key in ('author_approved','export_allowed','install_allowed')),
            'Only explicit rejected diagnostic render can be packaged')
    require(render_receipt.get('scene_sha256') == audit.get('candidate_sha256')
            == '8e1960dc2c5a9082f4732444a6d16a108472dc0257c674a85c1a9fedc6381779', 'Exact8e diagnostic scene required')
    require(absolute(render_receipt['audit_receipt_path']) == audit_path
            and render_receipt.get('audit_receipt_sha256') == value['audit_receipt_sha256'],
            'Actual rejected audit identity differs')
    for key, expected in (('total_body_crossings',294),('total_nonadjacent_self_crossings',1229)):
        require(type(audit.get(key)) is int and audit[key] == expected
                and type(render_receipt.get(key)) is int and render_receipt[key] == expected,
                'Exact measured diagnostic contact count differs:'+key)
    for key, expected in (('actual_saved_integer_contact_frames',433),('actual_self_frames',433),
                          ('raw_replay_half_and_integer_samples',865)):
        require(type(audit.get(key)) is int and audit[key] == expected, 'Actual audit scope differs:'+key)
    rows = render_receipt.get('records')
    require(type(rows) is list and len(rows) == 651 and render_receipt.get('dimensions') == [320,384],
            'Full actual651 frame render bank required')
    expected = [(view,index,frame) for view in ('front_quarter','rear_quarter','right_side')
                for index,frame in enumerate(range(0,433,2))]
    for row, (view,index,frame) in zip(rows, expected):
        require(row.get('view') == view and type(row.get('index')) is int and row['index'] == index
                and type(row.get('frame')) is int and row['frame'] == frame
                and absolute(row['file']) == output.parent/view/(str(index).zfill(4)+'.png')
                and isinstance(row.get('sha256'),str) and re.fullmatch('[0-9a-f]{64}',row['sha256']),
                'Actual diagnostic frame identity/path/clock differs')


def load_probe():
    require(digest(PROBE) == PROBE_SHA, 'MemoryProbe source changed')
    spec = importlib.util.spec_from_file_location('_r43_exact_memory_probe', PROBE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.MemoryProbe()


class ProcessEntry(C.Structure):
    _fields_ = [('dwSize', W.DWORD), ('usage', W.DWORD), ('pid', W.DWORD),
                ('heap', C.c_size_t), ('module', W.DWORD), ('threads', W.DWORD),
                ('parent', W.DWORD), ('priority', W.LONG), ('flags', W.DWORD),
                ('exe', W.WCHAR*260)]


def inventory():
    """Whole read-only Toolhelp census; only ERROR_NO_MORE_FILES is success."""
    k = C.WinDLL('kernel32', use_last_error=True)
    k.CreateToolhelp32Snapshot.argtypes = [W.DWORD, W.DWORD]
    k.CreateToolhelp32Snapshot.restype = W.HANDLE
    for name in ('Process32FirstW', 'Process32NextW'):
        fn = getattr(k, name); fn.argtypes = [W.HANDLE, C.POINTER(ProcessEntry)]
        fn.restype = W.BOOL
    k.CloseHandle.argtypes = [W.HANDLE]; k.CloseHandle.restype = W.BOOL
    began = time.perf_counter(); handle = k.CreateToolhelp32Snapshot(2, 0)
    require(handle and handle != C.c_void_p(-1).value, 'Process census unavailable')
    try:
        row = ProcessEntry(); row.dwSize = C.sizeof(row); names = []
        more = k.Process32FirstW(handle, C.byref(row))
        while more:
            names.append((int(row.pid), row.exe))
            more = k.Process32NextW(handle, C.byref(row))
        require(C.get_last_error() == 18, 'Incomplete process census')
        require(time.perf_counter()-began <= .5, 'Slow process census')
        return {'count': len(names), 'blenders': [dict(pid=p, exe=n) for p, n in names
                                                  if n.casefold() == 'blender.exe']}
    finally:
        require(k.CloseHandle(handle), 'Own census handle close failed')


def validate_sample(sample, census, minimum, now):
    require(type(minimum) is int and minimum >= 341, 'Dated full-host scope floor cannot be lowered')
    require(sample.get('schema') == 'cat-native-memory-probe/1', 'Memory sample schema')
    keys = ('availablePhysical', 'totalPhysical', 'processAvailableCommit',
            'processCommitLimit', 'systemAvailableCommit', 'systemCommitTotal',
            'systemCommitLimit', 'scopeProcessCount', 'performancePhysicalTotal',
            'performanceAvailablePhysical')
    require(all(type(sample.get(k)) is int and sample[k] >= 0 for k in keys),
            'Unknown memory counters')
    query = sample.get('querySeconds'); observed = sample.get('monotonicSeconds')
    require(all(type(x) in (int, float) and math.isfinite(x) for x in (query, observed, now)),
            'Unknown telemetry clock')
    require(0 <= query <= .5 and query <= now-observed <= 1., 'Stale/slow memory sample')
    require(0 < sample['availablePhysical'] <= sample['totalPhysical']
            and 0 < sample['processAvailableCommit'] <= sample['processCommitLimit']
            and 0 < sample['systemAvailableCommit'] <= sample['systemCommitLimit']
            and sample['systemCommitTotal']+sample['systemAvailableCommit'] == sample['systemCommitLimit'],
            'Incoherent memory accounting')
    require(abs(sample['totalPhysical']-sample['performancePhysicalTotal']) <= 16*1024**2
            and abs(sample['availablePhysical']-sample['performanceAvailablePhysical'])
                <= max(64*1024**2, sample['totalPhysical']//50), 'Physical counters disagree')
    require(type(census) is dict and type(census.get('count')) is int
            and type(census.get('blenders')) is list
            and census['count'] >= minimum and sample['scopeProcessCount'] >= minimum
            and abs(census['count']-sample['scopeProcessCount'])
                <= max(8, sample['scopeProcessCount']//20), 'Full-host visibility unproved')


def eligible(sample, census, *, fixture=False):
    physical, commit = (4*GIB, 6*GIB) if fixture else (9*GIB, 16*GIB)
    return (sample['availablePhysical'] >= physical
            and sample['processAvailableCommit'] >= commit
            and sample['systemAvailableCommit'] >= commit
            and (fixture or not census['blenders']))


def observe(probe, minimum):
    sample = probe.snapshot(); census = inventory()
    validate_sample(sample, census, minimum, time.perf_counter())
    return sample, census


class Handles:
    """Mutations name retained process handles; no PID-based termination API."""
    def __init__(self):
        self.k = C.WinDLL('kernel32', use_last_error=True)
        signatures = {
            'GetCurrentProcess': ([], W.HANDLE),
            'DuplicateHandle': ([W.HANDLE, W.HANDLE, W.HANDLE, C.POINTER(W.HANDLE), W.DWORD, W.BOOL, W.DWORD], W.BOOL),
            'CloseHandle': ([W.HANDLE], W.BOOL),
            'WaitForSingleObject': ([W.HANDLE, W.DWORD], W.DWORD),
            'TerminateProcess': ([W.HANDLE, W.UINT], W.BOOL),
            'GetProcessId': ([W.HANDLE], W.DWORD),
            'GetPriorityClass': ([W.HANDLE], W.DWORD),
            'GetProcessTimes': ([W.HANDLE]+[C.POINTER(W.FILETIME)]*4, W.BOOL),
            'QueryFullProcessImageNameW': ([W.HANDLE, W.DWORD, W.LPWSTR, C.POINTER(W.DWORD)], W.BOOL),
            'OpenProcess': ([W.DWORD, W.BOOL, W.DWORD], W.HANDLE),
        }
        for name, (args, result) in signatures.items():
            fn = getattr(self.k, name); fn.argtypes = args; fn.restype = result

    def duplicate(self, original):
        value = W.HANDLE(); current = self.k.GetCurrentProcess()
        require(self.k.DuplicateHandle(current, original, current, C.byref(value), 0, True, 2),
                'Original Popen handle duplication failed')
        return value.value

    def close(self, handle):
        require(self.k.CloseHandle(handle), 'Own retained handle close failed')

    def signaled(self, handle):
        status = self.k.WaitForSingleObject(handle, 0)
        require(status in (0, 258), 'Retained process wait failed')
        return status == 0

    def stop(self, handle):
        require(self.k.TerminateProcess(handle, 124), 'Retained PSHost termination failed')

    def identity(self, handle):
        pid = self.k.GetProcessId(handle); require(pid > 0, 'Retained process identity unknown')
        size = W.DWORD(32768); name = C.create_unicode_buffer(size.value)
        require(self.k.QueryFullProcessImageNameW(handle, 0, name, C.byref(size)), 'Executable identity unknown')
        stamps = [W.FILETIME() for _ in range(4)]
        require(self.k.GetProcessTimes(handle, *[C.byref(x) for x in stamps]), 'Creation time unknown')
        stamp = stamps[0]
        return {'pid': int(pid), 'exe': str(Path(name.value).resolve()),
                'creation_filetime': (stamp.dwHighDateTime << 32) | stamp.dwLowDateTime}

    def open_read(self, expected):
        handle = self.k.OpenProcess(0x1000 | 0x100000, False, expected['pid'])
        require(handle, 'Fixture read-only exit-observation handle unavailable')
        try:
            require(self.identity(handle) == expected, 'Fixture identity changed before observation')
            return handle
        except BaseException:
            self.close(handle); raise


def heartbeat(path, nonce):
    write(path, {'nonce': nonce, 'utc_ms': utc_ms()})


def fresh_heartbeat(row, nonce, now_ms):
    require(row.get('nonce') == nonce and type(row.get('utc_ms')) is int
            and -1000 <= now_ms-row['utc_ms'] <= 5000, 'Controller heartbeat stale/unknown')


def build_command(manifest, out, nonce, fixture=None):
    """Only the immutable quiet solver or the three exact sleeping fixtures."""
    require(re.fullmatch('[0-9a-f]{32}', nonce or '') is not None, 'Exact launch nonce required')
    command = {'exe': manifest['python_path'], 'cwd': str(REPO), 'arguments': ['-I', '-B']}
    if fixture is not None:
        require(fixture in ('natural', 'cancel', 'stale'), 'Exact tiny fixture case required')
        command['arguments'] += [str(OWN/'tiny_fixture.py'), '--out', str(out/'fixture'),
                                  '--nonce', nonce, '--case', fixture]
    elif manifest['schema'] == MEDIA_SCHEMA:
        command['arguments'] += [str(CPU_MEDIA),'--render',manifest['media_render_receipt_path'],
            '--audit',manifest['audit_receipt_path'],'--out',manifest['media_output'],
            '--receipt',manifest['media_receipt']]
    elif manifest['schema'] == DIAGNOSTIC_RENDER_SCHEMA:
        command = {'exe': manifest['blender_path'], 'cwd': str(REPO), 'arguments':
            ['--factory-startup','-b',manifest['scene_path'],'-t','2','--python-exit-code','1',
             '--python',str(CPU_DIAGNOSTIC_RENDER),'--','--plan',manifest['plan_path'],
             '--expected-plan-sha256',manifest['plan_sha256'],'--resource-grant',manifest['render_grant']]}
    elif manifest['schema'] == AUDIT_SCHEMA:
        command['arguments'] += [str(CPU_AUDIT), '--solve-freeze', manifest['solve_freeze_path'],
                                  '--out', manifest['audit_out'], '--resource-grant', 'R43_AUDIT9_'+nonce]
    else:
        command['arguments'] += [str(CPU_DISPATCH), '--freeze', manifest['freeze_path'], '--stage', 'solve',
                                  '--resource-grant', 'R43_ENVELOPE_'+nonce]
    return command


def guardian(packet_path, inherited, expected_pid):
    """Independent process; no heavy operation and no foreign process authority."""
    packet = read(packet_path); out = Path(packet['out']); nonce = packet['nonce']
    api = Handles(); result = {'nonce': nonce, 'scope': 'Duplicated original PS Popen handle only',
                               'terminated_ps_host': False}
    bound = False
    try:
        # The controller and guarded host verify the full input closure. Keep
        # guardian readiness independent of large asset hashing.
        verify_files({str(p): packet['inputs'][str(p)] for p in
                      (Path(__file__).resolve(), OWN/'run_host.ps1', Path(packet['pwsh_path']))})
        identity = api.identity(inherited)
        require(identity['pid'] == expected_pid
                and Path(identity['exe']) == Path(packet['pwsh_path']), 'Guardian PSHost identity differs')
        require(api.k.GetPriorityClass(inherited) == 0x4000, 'PSHost BelowNormal readback differs')
        bound = True
        fresh_heartbeat(read_handshake(packet['controller_heartbeat'], 65536), nonce, utc_ms())
        write(out/'GUARDIAN_READY.json', {'nonce': nonce, 'utc_ms': utc_ms(), 'ready': True,
                                          'ps_host_identity': identity, 'priority_readback': 'BelowNormal'})
        reason = None
        while not api.signaled(inherited):
            if time.perf_counter()-packet['launch_monotonic'] >= packet['guardian_wall_seconds']:
                reason = 'guardian_wall_bound'
            try:
                fresh_heartbeat(read_handshake(packet['controller_heartbeat'], 65536), nonce, utc_ms())
            except Exception as error:
                reason = 'controller_heartbeat_fault: '+str(error)
                result['heartbeat_fault'] = {'type': type(error).__name__, 'detail': repr(error),
                                             'winerror': getattr(error, 'winerror', None),
                                             'errno': getattr(error, 'errno', None)}
            cancel = out/'CANCEL_REQUEST.json'
            if cancel.exists():
                request = read_handshake(cancel, 65536)
                require(request.get('nonce') == nonce, 'Unknown cancellation request')
                reason = request.get('reason', 'owned_controller_cancellation')
            if reason:
                api.stop(inherited); result.update(terminated_ps_host=True, reason=reason)
                require(api.k.WaitForSingleObject(inherited, 2000) == 0, 'PSHost exit not proven')
                break
            time.sleep(.1)
        result['ps_host_exit_proven'] = api.signaled(inherited)
        return 0
    except BaseException as error:
        result['failure'] = repr(error)
        if bound and not api.signaled(inherited):
            api.stop(inherited); result['terminated_ps_host'] = True
            result['ps_host_exit_proven'] = api.k.WaitForSingleObject(inherited, 2000) == 0
        return 1
    finally:
        write(out/'GUARDIAN_RESULT.json', result)
        api.close(inherited)


def launch(manifest, manifest_path, manifest_sha, out, fixture=None):
    require(not out.exists(), 'Fresh owned output directory required')
    require(out.is_relative_to(absolute(manifest['output_root']))
            and out != absolute(manifest['output_root']), 'Output outside exact owned root')
    verify_files(manifest['input_files'])
    require(digest(manifest_path) == manifest_sha, 'Launch manifest changed')
    probe = load_probe(); sample, census = observe(probe, manifest['scope_process_minimum'])
    require(eligible(sample, census, fixture=bool(fixture)), 'Fresh admission refused')
    out.mkdir(parents=True); nonce = uuid.uuid4().hex
    command = build_command(manifest, out, nonce, fixture)
    render = not fixture and manifest['schema'] == DIAGNOSTIC_RENDER_SCHEMA
    media = not fixture and manifest['schema'] == MEDIA_SCHEMA
    packet = {'schema': 'lord_r43_ps_host/1', 'nonce': nonce, 'out': str(out),
              'guardian_ready': str(out/'GUARDIAN_READY.json'),
              'controller_heartbeat': str(out/'CONTROLLER_HEARTBEAT.json'),
              'command': command, 'inputs': manifest['input_files'],
              'manifest_path': str(manifest_path), 'manifest_sha256': manifest_sha,
              'fixture_case': fixture,
              'hidden_desktop_source': str(HIDDEN), 'pwsh_path': manifest['pwsh_path'],
              'job_bytes': 128*1024**2 if fixture else 3*GIB,
              'physical_floor_bytes': 4*GIB, 'commit_floor_bytes': 6*GIB,
              'child_wall_seconds': 12 if fixture else 300 if media else 1500 if render else 1600,
              'guardian_wall_seconds': 15 if fixture else 1650,
              'fixture': bool(fixture), 'launch_monotonic': time.perf_counter()}
    packet_path = out/'REQUEST.json'; write(packet_path, packet)
    heartbeat(packet['controller_heartbeat'], nonce)
    result = {'schema': 'lord_r43_envelope_result/1', 'nonce': nonce, 'fixture': fixture,
              'real_job_admitted': False, 'real_admission_gate_passed': not bool(fixture),
              'status': 'NOT_COMPLETED',
              'manifest_sha256': manifest_sha, 'request_sha256': digest(packet_path),
              'admission': {'sample': sample, 'census': census}, 'probe_startup': probe.startup}
    api = Handles(); host = guard = None; duplicate = None; observed = []
    env = dict(os.environ)
    for key in ('BYZ_SELFTEST_GRAPHICS', 'BYZ_SELFTEST_RUN', 'BYZ_SELFTEST_DESKTOP', 'PYTHONPATH', 'PYTHONHOME'):
        env.pop(key, None)
    env.update(OMP_NUM_THREADS='2', OPENBLAS_NUM_THREADS='2', MKL_NUM_THREADS='2')
    if render or media:
        env.update(NUMEXPR_NUM_THREADS='2', CUDA_VISIBLE_DEVICES='-1', HIP_VISIBLE_DEVICES='-1', ROCR_VISIBLE_DEVICES='-1')
    flags = subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS
    try:
        with (out/'host.stdout.log').open('xb') as stdout, (out/'host.stderr.log').open('xb') as stderr:
            host = subprocess.Popen([manifest['pwsh_path'], '-NoLogo', '-NoProfile', '-NonInteractive',
                '-ExecutionPolicy', 'Bypass', '-File', str(OWN/'run_host.ps1'), '-Packet', str(packet_path)],
                cwd=REPO, env=env, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, creationflags=flags)
        duplicate = api.duplicate(int(host._handle))
        startup = subprocess.STARTUPINFO(); startup.lpAttributeList = {'handle_list': [duplicate]}
        with (out/'guardian.stdout.log').open('xb') as stdout, (out/'guardian.stderr.log').open('xb') as stderr:
            guard = subprocess.Popen([manifest['python_path'], '-I', '-B', str(Path(__file__).resolve()),
                '--_guardian', str(packet_path), str(duplicate), str(host.pid)], cwd=REPO, env=env,
                stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, creationflags=flags,
                startupinfo=startup, close_fds=True)
        api.close(duplicate); duplicate = None
        last_trace = 0.; stale_started = False; cancelled = False
        admission_ticket = None
        with (out/'HOST_MEMORY.jsonl').open('x', encoding='utf-8') as trace:
            while host.poll() is None:
                now = time.perf_counter()
                if not stale_started:
                    heartbeat(packet['controller_heartbeat'], nonce)
                if guard.poll() is not None and host.poll() is None:
                    raise RuntimeError('Guardian exited while PSHost still alive')
                if now-last_trace >= .5:
                    current, current_census = observe(probe, manifest['scope_process_minimum'])
                    require(eligible(current, {'blenders': []}, fixture=True), 'Runtime4GiB/6GiB reserve refused')
                    trace.write(json.dumps({'sample': current, 'census': current_census}, allow_nan=False)+'\n')
                    trace.flush(); last_trace = now
                request_path = out/'HOST_ADMISSION_REQUEST.json'
                if not fixture and request_path.exists():
                    request = read_handshake(request_path, 65536)
                    require(request.get('nonce') == nonce
                            and request.get('packet_sha256') == result['request_sha256']
                            and re.fullmatch('[0-9a-f]{32}', request.get('ticket', '')),
                            'Unknown post-compile admission request')
                    if request['ticket'] != admission_ticket:
                        # All host compilation and asset hashes precede this
                        # request. No hashing/compilation follows this fresh read.
                        final_sample, final_census = observe(probe, manifest['scope_process_minimum'])
                        response = {'nonce': nonce, 'utc_ms': utc_ms(), 'ticket': request['ticket'],
                                    'packet_sha256': result['request_sha256'],
                                    'eligible': eligible(final_sample, final_census),
                                    'sample': final_sample, 'census': final_census}
                        write(out/'HOST_ADMISSION_READY.json', response)
                        admission_ticket = request['ticket']
                        result['post_compile_admission'] = response
                if fixture and not observed:
                    paths = [out/'fixture/FIXTURE_STARTED.json', out/'fixture/leaf/FIXTURE_STARTED.json']
                    if all(p.exists() for p in paths):
                        for path in paths:
                            row = read_handshake(path, 65536); require(row['nonce'] == nonce, 'Fixture nonce mismatch')
                            require(Path(row['identity']['exe']) == Path(manifest['python_path']), 'Fixture executable differs')
                            observed.append(api.open_read(row['identity']))
                if fixture in ('cancel', 'stale') and len(observed) == 2 and not cancelled:
                    if fixture == 'cancel':
                        write(out/'CANCEL_REQUEST.json', {'nonce': nonce, 'utc_ms': utc_ms(),
                                                         'reason': 'fixture_owned_cancellation'})
                    else:
                        stale_started = True
                    cancelled = True
                time.sleep(.1)
        host.wait(timeout=2); guard.wait(timeout=3)
        guardian_result = read_handshake(out/'GUARDIAN_RESULT.json', 65536)
        require(guard.returncode == 0 and not guardian_result.get('failure')
                and guardian_result['ps_host_exit_proven'], 'Guardian clean exit proof missing')
        if fixture in ('cancel', 'stale'):
            require(cancelled and guardian_result['terminated_ps_host'] and len(observed) == 2,
                    'Fixture cancellation did not reach owned Job')
            expected_reason = ('fixture_owned_cancellation' if fixture == 'cancel'
                               else 'controller_heartbeat_fault:')
            require(str(guardian_result.get('reason', '')).startswith(expected_reason),
                    'Fixture stopped for a different cause')
            require(all(api.k.WaitForSingleObject(h, 2000) == 0 for h in observed),
                    'Fixture/descendant exit not proven after Job close')
            measurement = read_handshake(out/'HOST_HEARTBEAT.json', 65536)
            require(measurement['nonce'] == nonce and measurement['job_bytes'] == 128*1024**2
                    and 0 < measurement['peak_job_commit_bytes'] <= 128*1024**2,
                    'Measured128MiB fixture Job evidence missing')
            result.update(status='QUALIFIED_TINY_OWNED_CANCELLATION_ONLY',
                          retained_fixture_processes_exited=2, fixture_job_measurement=measurement)
        else:
            host_result = read_handshake(out/'HOST_RESULT.json')
            require(host.returncode == guard.returncode == 0 and host_result['exit_code'] == 0
                    and host_result['status'] == 'PASS' and host_result['exit_proven'] is True
                    and host_result['disposed'] is True and host_result['packet_unchanged'] is True
                    and host_result['inputs_unchanged'] is True
                    and not host_result['WatchdogReason'], 'Host/Job not completed cleanly')
            require(host_result['job_bytes'] == packet['job_bytes']
                    and 0 < host_result['peak_job_commit_bytes'] <= packet['job_bytes'],
                    'Actual Job peak/cap unknown')
            result.update(status='QUALIFIED_TINY_NATURAL_EXIT_ONLY' if fixture
                          else ('WIP_CONTACT_AUDIT_FAILED_DIAGNOSTIC_MEDIA_DISPATCH_COMPLETED; NO_PROMOTION' if media else
                                'WIP_CONTACT_AUDIT_FAILED_DIAGNOSTIC_RENDER_DISPATCH_COMPLETED; NO_PROMOTION' if render else
                                'SAVED_AUDIT_DISPATCH_COMPLETED; MEDIA_AUTHOR_PENDING' if manifest['schema'] == AUDIT_SCHEMA
                                else 'LEGACY_DISPATCH_COMPLETED; SAVED_AUDIT_AND_MEDIA_PENDING'),
                          real_job_admitted=not bool(fixture), host=host_result)
        require(digest(packet_path) == result['request_sha256'], 'Request changed during execution')
        verify_files(manifest['input_files'])
        return 0
    except BaseException as error:
        result.update(status='REFUSED', failure=repr(error))
        return 1
    finally:
        # Cleanup authority is each original Popen object, never a PID from disk.
        errors = []
        try:
            if host is not None and host.poll() is None:
                host.kill(); result['cleanup_ps_host_terminated'] = True
                host.wait(timeout=3)
        except BaseException as error:
            errors.append('PSHost cleanup: '+repr(error))
        try:
            if guard is not None and guard.poll() is None:
                try: guard.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    guard.kill(); guard.wait(timeout=3); result['guardian_cleanup_terminated'] = True
        except BaseException as error:
            errors.append('Guardian cleanup: '+repr(error))
        for handle in observed + ([] if duplicate is None else [duplicate]):
            try: api.close(handle)
            except BaseException as error: errors.append('Own handle close: '+repr(error))
        result.update(host_exit_code=None if host is None else host.returncode,
                      guardian_exit_code=None if guard is None else guard.returncode, cleanup_errors=errors)
        if errors:
            result['status'] = 'REFUSED_CLEANUP_UNPROVEN'
        write(out/'RESULTS.json', result)
        if errors:
            raise RuntimeError('Owned cleanup not proven; see RESULTS.json')


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ['--_guardian']:
        require(len(argv) == 4, 'Exact internal guardian arguments required')
        return guardian(Path(argv[1]), int(argv[2]), int(argv[3]))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', required=True, type=Path)
    parser.add_argument('--manifest-sha256', required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true'); mode.add_argument('--run', action='store_true')
    mode.add_argument('--fixture', choices=('natural', 'cancel', 'stale'))
    parser.add_argument('--out', type=Path)
    parser.add_argument('--wait-max', type=float, default=90.)
    args = parser.parse_args(argv)
    require(os.name == 'nt' and C.sizeof(C.c_void_p) == 8, '64-bit Windows required')
    require(math.isfinite(args.wait_max) and 0 <= args.wait_max <= 90., 'Wait bound must be0..90s')
    require(digest(args.manifest) == args.manifest_sha256, 'Manifest SHA mismatch')
    manifest = validate_manifest(read(args.manifest), fixture=bool(args.fixture))
    probe = load_probe(); started = time.perf_counter(); stable = None
    while True:
        sample, census = observe(probe, manifest['scope_process_minimum'])
        now = time.perf_counter(); ready = eligible(sample, census, fixture=bool(args.fixture))
        stable = (now if stable is None else stable) if ready else None
        if args.check:
            print(json.dumps({'status': 'ELIGIBLE_SNAPSHOT_ONLY' if ready else 'BLOCKED',
                              'real_job_admitted': False, 'stable60s_checked': False,
                              'sample': sample, 'census': census, 'probe_startup': probe.startup}, indent=2))
            return 0 if ready else 2
        if ready and (args.fixture or now-stable >= 60.):
            break
        require(now-started < args.wait_max, 'Admission wait expired; no PSHost/native launch')
        time.sleep(.25)
    require(args.out is not None, 'Fresh --out is required')
    return launch(manifest, args.manifest.resolve(), args.manifest_sha256,
                  args.out.resolve(), args.fixture)


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as error:
        print(json.dumps({'status': 'REFUSED', 'failure': repr(error)}, allow_nan=False), file=sys.stderr)
        raise SystemExit(1)
