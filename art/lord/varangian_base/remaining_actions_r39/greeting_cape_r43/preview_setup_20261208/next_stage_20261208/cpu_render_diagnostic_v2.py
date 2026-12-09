"""PROPOSED future root-role Blender worker; never launch a process here.

DIAGNOSTIC ONLY: the actual full saved audit rejected294 body and1229 self
crossings. Render only under a new root diagnostic role after storage admission;
no promotion, export, installation or acceptance follows from these frames.
Native CLI: -- --plan PRIVATE_PLAN --expected-plan-sha256 SHA --resource-grant ID
V2 uses private C: PLAN/evidence, the fixed manifest grant, and1200s work/1500s outer bounds.
The current solve/audit roles do not authorize this worker; outerNonce remains
a separately fresh launcher identity and is never substituted for the grant.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import time
import uuid


OWN = Path(__file__).resolve().parent
SETUP = OWN.parent
R43 = SETUP.parent
R42 = R43.parent / 'greeting_r42'
REPO = R43.parents[4]
RENDERER = R42 / 'render.py'
RENDERER_SHA = 'c3ec381486e3e8cc4bab8ddee35da582d6ae72fd84bce7876016b8d7d8212cea'
PREPARE = R42 / 'prepare_render.py'
PREPARE_SHA = '773325b7f6a6fb43e1da0c7657c491ff25383e6228b0212da8370b6358ce79c7'
DISPATCH = SETUP / 'cpu_cloth_dispatch.py'
DISPATCH_SHA = '768f71618552110d53e9562707c878d0dcdfd16405936b51ce86dbb85a8c9cf6'
PRIVATE = (REPO / '.codex-tmp/lord-greeting-preview-20261208').resolve()
SOURCE_WORKER = OWN / 'cpu_render.py'
SOURCE_WORKER_SHA = 'de46b06cc1f8cf3af84d9583024b07c1d9e537c2b0768238141443f1b581e74b'
SCENE_SHA = '8e1960dc2c5a9082f4732444a6d16a108472dc0257c674a85c1a9fedc6381779'
BODY_SHA = '6d442b4e4a01992939c1c065efba8d5774eff2333c9b9bd7c1037b35a2f0b1bf'
GRANT = 'R43_CPU_RENDER_DIAGNOSTIC_V2_20261208_1'
V1_WORKER = OWN / 'cpu_render_diagnostic_v1.py'
V1_WORKER_SHA = '8bf975903a0482c2778e826abf18c924eaf37207b6eb9cf91d31dcff4e9c6a11'
PARENT_WORKER = OWN / 'cpu_render_v2.py'
PARENT_WORKER_SHA = '74b15e92d9d64f04100159b9f3dbd97334ac49805972151df6c42e627970a2b7'
AUDIT_SHA = 'e7088b198af35579512ca2e07f1fbc29da578e2a7f55efef5aa8ecf2de8ec057'
AUDIT_STATUS = 'REJECT: actual measured contact(s); no promotion'
DIAGNOSTIC_SCOPE = 'WIP DIAGNOSTIC ONLY: full saved contact audit REJECTED294 body/1229 nonadjacent self crossings. Preview is not corrected, accepted, exportable or installable.'
WORK_SECONDS = 1200
OUTER_SECONDS = 1500
OUTPUT_CAP_BYTES = 805306368
MAX_PNG_BYTES = 480 * 576 * 4 + 65536
DIRECTORY_RESERVE_BYTES = 4 * 1024 * 1024
REVIEWS = Path('C:/CodexArtReviews').resolve()
VIEWS = {'front_quarter': [3, -4, .1], 'rear_quarter': [-3, 4, .1], 'right_side': [-4, 0, .1]}
CHILD_ENVIRONMENT = {'OMP_NUM_THREADS': '2', 'OPENBLAS_NUM_THREADS': '2',
                     'MKL_NUM_THREADS': '2', 'NUMEXPR_NUM_THREADS': '2',
                     'CUDA_VISIBLE_DEVICES': '-1', 'HIP_VISIBLE_DEVICES': '-1',
                     'ROCR_VISIBLE_DEVICES': '-1'}


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def replace_once(text, before, after):
    require(text.count(before) == 1, 'Original render anchor changed: ' + before)
    return text.replace(before, after)


def transformed_source(text):
    """Keep original cameras, materials, guards, framing, pixels and frame loop."""
    changes = [
        ("out=Path(sys.argv[-1]);plan_path=out.with_name(out.name+'_PLAN.json');plan=read(plan_path)",
         "out=R43_OUTPUT;plan_path=R43_PLAN_PATH;plan=R43_PLAN"),
        ("namespace['setup_render'](cfg,32)", "namespace['setup_render'](cfg,2)"),
        ("scene.render.engine='BLENDER_EEVEE_NEXT';scene.eevee.taa_render_samples=32;scene.eevee.use_raytracing=False",
         "scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=2;scene.render.use_persistent_data=True;scene.cycles.use_denoising=True;scene.cycles.denoiser='OPENIMAGEDENOISE';scene.cycles.denoising_use_gpu=False"),
        ("path=folder/(str(index).zfill(4)+'.png');scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)",
         "path=folder/(str(index).zfill(4)+'.png');scene.render.filepath=str(path);R43_CPU_CHECK();R43_RENDER_BEGIN();bpy.ops.render.render(write_still=True);R43_RENDER_END();R43_CPU_CHECK()"),
        ('scene.render.resolution_x,scene.render.resolution_y=480,576', 'scene.render.resolution_x,scene.render.resolution_y=320,384'),
        ('pixel_guard.blender_png(path,(480,576))', 'pixel_guard.blender_png(path,(320,384))'),
        ('dimensions=[480,576]', 'dimensions=[320,384]'),
        ('scene.frame_set(int(frame),subframe=float(frame)%1);bpy.context.view_layer.update()', 'R43_FRAME_BEGIN(view,index,frame);scene.frame_set(int(frame),subframe=float(frame)%1);bpy.context.view_layer.update()'),
        ("  if index%30==0:print('R42_RENDER',view,index,'/',len(plan['frames']),flush=True)", "  R43_FRAME_FINISH()\n  if index%30==0:print('R42_RENDER',view,index,'/',len(plan['frames']),flush=True)"),
        ("(out/'RENDER.json').write_text(", "R43_WRITE_RECEIPT("),
        ("status='COMPLETE_ACTUAL_R42_RENDER_BANK'", "status='COMPLETE_WIP_CONTACT_AUDIT_FAILED_CPU_RENDER_BANK'"),
        ("engine='BLENDER_EEVEE_NEXT',samples=32", "engine='CYCLES',device='CPU',samples=2,persistent_data=True,denoising=True,denoiser='OPENIMAGEDENOISE',denoising_use_gpu=False"),
    ]
    for before, after in changes:
        text = replace_once(text, before, after)
    return text



def allocation_tracker(output):
    """Bounded own-PNG allocation accounting; no scan, service or pressure work.

    FileStandardInfo returns actual file AllocationSize. Charge a conservative
    4MiB for the four small directories; reserve a full raw-RGBA PNG plus64KiB
    overhead, rounded to this volume's cluster, before writing each new frame.
    Root's existing storage admission/retention and global reserves still apply.
    """
    import ctypes
    from ctypes import wintypes

    class FileStandardInfo(ctypes.Structure):
        _fields_ = [('AllocationSize', ctypes.c_longlong), ('EndOfFile', ctypes.c_longlong),
                    ('NumberOfLinks', wintypes.DWORD), ('DeletePending', ctypes.c_ubyte),
                    ('Directory', ctypes.c_ubyte)]

    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    definitions = {
        'CreateFileW': ([wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                         wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE], wintypes.HANDLE),
        'GetFileInformationByHandleEx': ([wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID,
                                          wintypes.DWORD], wintypes.BOOL),
        'CloseHandle': ([wintypes.HANDLE], wintypes.BOOL),
        'GetDiskFreeSpaceW': ([wintypes.LPCWSTR] + [ctypes.POINTER(wintypes.DWORD)] * 4,
                             wintypes.BOOL),
    }
    for name, (arguments, result) in definitions.items():
        function = getattr(kernel, name); function.argtypes = arguments; function.restype = result
    sectors, sector_bytes, free_clusters, total_clusters = [wintypes.DWORD() for _ in range(4)]
    if not kernel.GetDiskFreeSpaceW(output.anchor, ctypes.byref(sectors), ctypes.byref(sector_bytes),
                                    ctypes.byref(free_clusters), ctypes.byref(total_clusters)):
        raise ctypes.WinError(ctypes.get_last_error(), 'GetDiskFreeSpaceW own C: output')
    cluster = sectors.value * sector_bytes.value
    require(cluster > 0, 'Unknown C: output allocation unit')
    reservation = ((MAX_PNG_BYTES + cluster - 1) // cluster) * cluster
    allowed = {output / view / (str(index).zfill(4) + '.png')
               for view in VIEWS for index in range(217)}
    allocated = {}
    invalid = wintypes.HANDLE(-1).value

    def check(path):
        path = path.resolve()
        require(path in allowed, 'Unexpected render filepath outside the exact651 PNG bank')
        if path.exists():
            handle = kernel.CreateFileW(str(path), 0x80, 7, None, 3, 0x80, None)
            if handle == invalid:
                raise ctypes.WinError(ctypes.get_last_error(), 'Open own rendered PNG attributes')
            try:
                info = FileStandardInfo()
                if not kernel.GetFileInformationByHandleEx(handle, 1, ctypes.byref(info), ctypes.sizeof(info)):
                    raise ctypes.WinError(ctypes.get_last_error(), 'Read own PNG AllocationSize')
                require(not info.Directory and 0 < info.EndOfFile <= MAX_PNG_BYTES
                        and 0 <= info.AllocationSize <= reservation, 'Unexpected own PNG storage extent')
                allocated[path] = info.AllocationSize
            finally:
                if not kernel.CloseHandle(handle):
                    raise ctypes.WinError(ctypes.get_last_error(), 'Close own PNG attribute handle')
        else:
            require(path not in allocated, 'Previously observed PNG disappeared')
            require(sum(allocated.values()) + DIRECTORY_RESERVE_BYTES + reservation <= OUTPUT_CAP_BYTES,
                    'Next worst-case PNG would exceed0.75GiB allocated review cap')
        require(sum(allocated.values()) + DIRECTORY_RESERVE_BYTES <= OUTPUT_CAP_BYTES,
                'Actual PNG allocation plus directory reserve exceeded0.75GiB')

    def summary():
        return dict(actual_PNG_files=len(allocated), actual_PNG_allocation_bytes=sum(allocated.values()),
                    conservative_directory_reserve_bytes=DIRECTORY_RESERVE_BYTES,
                    charged_allocation_bytes=sum(allocated.values()) + DIRECTORY_RESERVE_BYTES,
                    cap_bytes=OUTPUT_CAP_BYTES, volume_allocation_unit_bytes=cluster,
                    per_PNG_reserved_bytes=reservation,
                    method='FileStandardInfo.AllocationSize for each own PNG;4MiB directory reserve; rawRGBA+64KiB prewrite reservation',
                    external_storage_admission_and_retention_required=True)

    return check, summary


def main():
    started = time.monotonic()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--expected-plan-sha256', required=True)
    parser.add_argument('--resource-grant', required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    require(os.name == 'nt' and args.resource_grant == GRANT, 'Exact manifest CPU render grant required; never use outerNonce as the grant')
    require(sha(DISPATCH) == DISPATCH_SHA, 'Qualified Job guard source changed')
    # Import the whole exact module under a non-main name. Its entrypoint is not
    # called: only the existing actual 3-GiB kill-on-close Job guard is reused.
    spec = importlib.util.spec_from_file_location('_r43_diagnostic_render_v2_job_guard', DISPATCH)
    dispatch = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dispatch)
    job_proof = dispatch.require_capped_job()
    require(PRIVATE.drive.upper() == 'C:', 'Private PLAN/evidence must stay on actual C:')
    plan_path = args.plan.resolve()
    require(plan_path.is_relative_to(PRIVATE) and not plan_path.is_relative_to(REVIEWS), 'PLAN must remain in private project work, outside disposable reviews')
    require(sha(plan_path) == args.expected_plan_sha256, 'Actual future render PLAN changed')
    plan = read(plan_path)
    require(plan['schema'] == 'lord_r43_cpu_cycles_diagnostic_render_plan/2'
            and plan['status'] == 'FROZEN_DIAGNOSTIC_CONTACT_REJECT'
            and plan['role'] == 'cpu_cycles_diagnostic_bank', 'A new separately frozen render role is required')
    require(plan['resource_grant'] == args.resource_grant == GRANT, 'Static root render grant differs')
    require(plan.get('diagnostic_only') is True
            and all(plan.get(key) is False for key in ('author_approved', 'export_allowed', 'install_allowed')),
            'Explicit diagnostic/no-approval/no-export/no-install PLAN scope required')
    require(plan['scene_sha256'] == SCENE_SHA, 'Exact rejected8e saved cape scene required')
    require(plan['audit_receipt_sha256'] == AUDIT_SHA, 'Exact actual REJECT receipt SHA required')
    require(type(plan['max_work_seconds']) is int and plan['max_work_seconds'] == WORK_SECONDS
            and type(plan['outer_wall_seconds']) is int and plan['outer_wall_seconds'] == OUTER_SECONDS,
            'Only1200s work/1500s outer bounds are authorized by this source')
    require(type(plan['output_budget_bytes']) is int and plan['output_budget_bytes'] == OUTPUT_CAP_BYTES, 'Exact0.75GiB review allocation cap required')
    output = Path(plan['output']).resolve()
    receipt_path = Path(plan['receipt']).resolve()
    require(output.parent == REVIEWS and output.name.startswith('lord-greeting-')
            and output.drive.upper() == 'C:' and not output.exists(), 'Fresh direct C: lord-greeting- review frame bank required')
    require(receipt_path.is_relative_to(PRIVATE) and receipt_path != PRIVATE
            and receipt_path.drive.upper() == 'C:' and receipt_path != plan_path
            and receipt_path.parent.is_dir() and not receipt_path.exists(), 'Fresh strict private C: render evidence path required')
    progress_path = Path(plan['progress']).resolve()
    require(progress_path.is_relative_to(PRIVATE) and progress_path.drive.upper() == 'C:'
            and progress_path not in (plan_path, receipt_path, PRIVATE)
            and progress_path.parent.is_dir() and not progress_path.exists(), 'Fresh distinct private C: completed-frame timing JSONL required')
    require(plan['dimensions'] == [320, 384], 'Exact diagnostic320x384 PLAN dimensions required')
    require(plan['frames'] == list(range(0, 433, 2)) and plan['views'] == VIEWS, 'Exact full217-frame three-camera R42 clock required')
    require(isinstance(plan['cape_object'], str) and bool(plan['cape_object']), 'Actual newly solved cape identity required')
    require(all(os.environ.get(key) == value for key, value in CHILD_ENVIRONMENT.items()), 'Root must pass CPU2/no-GPU settings in the copied child environment')
    required_sources = {str(RENDERER): RENDERER_SHA, str(PREPARE): PREPARE_SHA,
                        str(DISPATCH): DISPATCH_SHA, str(SOURCE_WORKER): SOURCE_WORKER_SHA,
                        str(PARENT_WORKER): PARENT_WORKER_SHA,
                        str(V1_WORKER): V1_WORKER_SHA,
                        str(OWN / 'cpu_render_diagnostic_v2.py'): sha(__file__)}
    dependencies = plan['dependencies']
    require(isinstance(dependencies, dict) and bool(dependencies), 'Frozen actual render input closure required')
    for path, digest in required_sources.items():
        require(dependencies.get(path) == digest, 'Pinned render/resource source omitted: ' + path)
    for field, hash_field in [('scene', 'scene_sha256'), ('hand_profile', 'hand_profile_sha256')]:
        path = str(Path(plan[field]).resolve())
        require(dependencies.get(path) == plan[hash_field], 'Actual saved scene/hand authority omitted: ' + field)
    for field in ('build_receipt', 'audit_receipt'):
        require(str(Path(plan[field]).resolve()) in dependencies, 'Required completed solve/audit receipt omitted')

    def verify_inputs():
        require(sha(plan_path) == args.expected_plan_sha256, 'Frozen render PLAN changed')
        for path, digest in dependencies.items():
            require(sha(path) == digest, 'Frozen render input changed: ' + path)

    require(dependencies.get(str(Path(plan['audit_receipt']).resolve())) == AUDIT_SHA
            and sha(plan['audit_receipt']) == AUDIT_SHA, 'Actual rejected RESULTS bytes differ from the exact authority')
    verify_inputs()
    build, audit = read(plan['build_receipt']), read(plan['audit_receipt'])
    require(build['candidate_sha256'] == audit['candidate_sha256'] == plan['scene_sha256']
            and Path(build['candidate']).resolve() == Path(plan['scene']).resolve()
            and build['source_sha256'] == audit['source_sha256'] == BODY_SHA, 'Exact6d body and8e completed solve/audit scene authority differs')
    require(audit['status'] == AUDIT_STATUS
            and audit['actual_saved_integer_contact_frames'] == audit['actual_self_frames'] == 433
            and audit['raw_replay_half_and_integer_samples'] == 865
            and audit['total_body_crossings'] == 294 and audit['total_nonadjacent_self_crossings'] == 1229,
            'Only the exact full actual433/865 REJECT294body/1229self audit permits this diagnostic preview')
    source = transformed_source(RENDERER.read_text(encoding='utf-8'))
    compiled = compile(source, str(RENDERER), 'exec')
    import bpy
    require(Path(bpy.data.filepath).resolve() == Path(plan['scene']).resolve(), 'Wrong actual opened render scene')
    allocation_check, allocation_summary = allocation_tracker(output)

    def cpu_check():
        require(time.monotonic() - started < plan['max_work_seconds'], 'Future CPU render work deadline reached')
        scene = bpy.context.scene
        require(scene.render.engine == 'CYCLES' and scene.cycles.device == 'CPU'
                and scene.cycles.samples == 2 and scene.render.use_persistent_data is True
                and scene.cycles.use_denoising
                and scene.cycles.denoiser == 'OPENIMAGEDENOISE' and not scene.cycles.denoising_use_gpu
                and scene.render.threads_mode == 'FIXED' and scene.render.threads == 2
                and (scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage) == (320, 384, 100),
                'Actual CPU Cycles2/persistent-data/CPU-denoise/two-thread settings changed')
        allocation_check(Path(scene.render.filepath))


    # One complete flushed row per completed frame; no row for a failed frame.
    progress_stream = None
    frame_timing = {}
    timing_count = 0

    def frame_begin(view, index, frame):
        require(not frame_timing and timing_count < 651, 'Unexpected overlapping/extra frame timing')
        frame_timing.update(view=view, index=index, actual_frame=frame,
                            started_unix_seconds=time.time(), prep_start=time.monotonic())

    def render_begin():
        require(frame_timing and 'render_start' not in frame_timing, 'Missing/duplicate render start')
        frame_timing['render_start'] = time.monotonic()

    def render_end():
        require('render_start' in frame_timing and 'render_end' not in frame_timing, 'Missing/duplicate render end')
        frame_timing['render_end'] = time.monotonic()

    def frame_finish():
        nonlocal timing_count
        require('render_end' in frame_timing and progress_stream is not None, 'Incomplete frame timing cannot be receipted')
        finished = time.monotonic()
        prep = frame_timing['render_start'] - frame_timing['prep_start']
        render = frame_timing['render_end'] - frame_timing['render_start']
        post = finished - frame_timing['render_end']
        require(prep >= 0 and render >= 0 and post >= 0, 'Invalid frame timing order')
        row = dict(sequence=timing_count, view=frame_timing['view'], index=frame_timing['index'],
                   actual_frame=frame_timing['actual_frame'],
                   started_unix_seconds=frame_timing['started_unix_seconds'],
                   completed_unix_seconds=time.time(), prep_seconds=prep, bpy_render_seconds=render,
                   post_seconds=post, total_seconds=prep + render + post,
                   diagnostic_only=True, completed_frame=True)
        progress_stream.write(json.dumps(row, allow_nan=False) + '\n')
        progress_stream.flush()
        timing_count += 1
        frame_timing.clear()

    def write_receipt(text, encoding='utf-8'):
        value = json.loads(text)
        require(len(value['records']) == 651, 'Incomplete full217x3 original camera frame bank')
        require(timing_count == 651 and not frame_timing, 'Incomplete completed-frame timing domain')
        progress_stream.flush()
        verify_inputs()
        cpu_check()
        storage = allocation_summary()
        require(storage['actual_PNG_files'] == 651, 'Incomplete allocated-file frame inventory')
        require(time.monotonic() - started < WORK_SECONDS, 'Final input/allocation proof exceeded1200s work bound')
        for record in value['records']:
            record.update(diagnostic_only=True, work_in_progress=True, contact_audit_passed=False,
                          author_approved=False, export_allowed=False, install_allowed=False)
        value.update(diagnostic_only=True, work_in_progress=True, author_approved=False,
                     export_allowed=False, install_allowed=False, promotion_allowed=False,
                     audit_status=AUDIT_STATUS, audit_receipt_path=str(Path(plan['audit_receipt']).resolve()),
                     audit_receipt_sha256=AUDIT_SHA, total_body_crossings=294,
                     total_nonadjacent_self_crossings=1229, actual_saved_integer_contact_frames=433,
                     actual_self_frames=433, raw_replay_half_and_integer_samples=865,
                     scope=DIAGNOSTIC_SCOPE, resource_grant=args.resource_grant, max_work_seconds=WORK_SECONDS,
                     outer_wall_seconds=OUTER_SECONDS, output_allocation=storage,
                     progress_path=str(progress_path), progress_sha256=sha(progress_path), progress_count=timing_count,
                     original_render_source_sha256=RENDERER_SHA,
                     transformed_render_source_sha256=hashlib.sha256(source.encode('utf-8')).hexdigest(),
                     adapter_sha256=sha(__file__), actual_job_guard=job_proof,
                     copied_child_environment=CHILD_ENVIRONMENT, input_sha256=dependencies,
                     limits='WIP contact-audit-failed diagnostic bank only. Same original cameras/body/material/arm/pixel guards with CPU Cycles2/OIDN/persistent-data; root overlays WIP during packaging. No source correction, promotion, author approval, export, installation or game acceptance.')
        pending = receipt_path.with_name('.' + receipt_path.name + '.' + uuid.uuid4().hex + '.tmp')
        owned = False
        try:
            with pending.open('x', encoding=encoding) as stream:
                owned = True
                stream.write(json.dumps(value, indent=2, allow_nan=False) + '\n')
                stream.flush()
                os.fsync(stream.fileno())
            os.rename(pending, receipt_path)
        finally:
            if owned and pending.exists():
                pending.unlink()

    # Preserve the original __file__ so all sibling appearance/guard imports,
    # source controls, cameras, material setup and pixel checks resolve exactly.
    namespace = dict(__name__='__main__', __file__=str(RENDERER),
                     R43_OUTPUT=output, R43_PLAN_PATH=plan_path, R43_PLAN=plan,
                     R43_CPU_CHECK=cpu_check, R43_WRITE_RECEIPT=write_receipt,
                     R43_FRAME_BEGIN=frame_begin, R43_RENDER_BEGIN=render_begin,
                     R43_RENDER_END=render_end, R43_FRAME_FINISH=frame_finish)
    with progress_path.open('x', encoding='utf-8') as progress_stream:
        exec(compiled, namespace)


if __name__ == '__main__':
    main()
