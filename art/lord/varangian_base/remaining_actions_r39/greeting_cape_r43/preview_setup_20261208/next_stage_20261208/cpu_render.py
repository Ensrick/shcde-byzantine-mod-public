"""PROPOSED future root-role Blender worker; never launch a process here.

Run only after the current solve closes, saved audit passes, storage admission
passes, and root freezes a new CPU-render role and an explicit finite deadline.
Native CLI: -- --plan PRIVATE_PLAN --expected-plan-sha256 SHA --resource-grant ID
The current CPU-cloth role does not authorize this worker.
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
PRIVATE = Path('D:/CodexArtWork/Lord_Greeting_Cape_R43').resolve()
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
        ("namespace['setup_render'](cfg,32)", "namespace['setup_render'](cfg,8)"),
        ("scene.render.engine='BLENDER_EEVEE_NEXT';scene.eevee.taa_render_samples=32;scene.eevee.use_raytracing=False",
         "scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=8;scene.cycles.use_denoising=True;scene.cycles.denoiser='OPENIMAGEDENOISE';scene.cycles.denoising_use_gpu=False"),
        ("path=folder/(str(index).zfill(4)+'.png');scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)",
         "path=folder/(str(index).zfill(4)+'.png');scene.render.filepath=str(path);R43_CPU_CHECK();bpy.ops.render.render(write_still=True);R43_CPU_CHECK()"),
        ("(out/'RENDER.json').write_text(", "R43_WRITE_RECEIPT("),
        ("status='COMPLETE_ACTUAL_R42_RENDER_BANK'", "status='COMPLETE_ACTUAL_R43_CPU_CYCLES_RENDER_BANK; VISUAL_AUTHOR_PENDING'"),
        ("engine='BLENDER_EEVEE_NEXT',samples=32", "engine='CYCLES',device='CPU',samples=8,denoising=True,denoiser='OPENIMAGEDENOISE',denoising_use_gpu=False"),
    ]
    for before, after in changes:
        text = replace_once(text, before, after)
    return text


def main():
    started = time.monotonic()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--expected-plan-sha256', required=True)
    parser.add_argument('--resource-grant', required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    require(os.name == 'nt' and bool(args.resource_grant.strip()), 'Future root Windows render grant required')
    plan_path = args.plan.resolve()
    require(plan_path.is_relative_to(PRIVATE) and not plan_path.is_relative_to(REVIEWS), 'PLAN must remain in private project work, outside disposable reviews')
    require(sha(plan_path) == args.expected_plan_sha256, 'Actual future render PLAN changed')
    plan = read(plan_path)
    require(plan['schema'] == 'lord_r43_cpu_cycles_render_plan/1'
            and plan['status'] == 'FROZEN_FOR_FUTURE_ROOT_CPU_RENDER_ROLE'
            and plan['role'] == 'cpu_cycles_full_bank', 'A new separately frozen render role is required')
    require(plan['resource_grant'] == args.resource_grant, 'Future root render grant differs')
    require(type(plan['max_work_seconds']) is int and plan['max_work_seconds'] > 0, 'Root must supply a finite positive render deadline; no inherited/default extension')
    output = Path(plan['output']).resolve()
    receipt_path = Path(plan['receipt']).resolve()
    require(output.is_relative_to(REVIEWS) and output != REVIEWS and not output.exists(), 'Fresh C: disposable frame bank required')
    require(receipt_path.is_relative_to(PRIVATE) and not receipt_path.exists(), 'Fresh private render evidence path required')
    require(plan['frames'] == list(range(0, 433, 2)) and plan['views'] == VIEWS, 'Exact full217-frame three-camera R42 clock required')
    require(isinstance(plan['cape_object'], str) and bool(plan['cape_object']), 'Actual newly solved cape identity required')
    require(all(os.environ.get(key) == value for key, value in CHILD_ENVIRONMENT.items()), 'Root must pass CPU2/no-GPU settings in the copied child environment')
    required_sources = {str(RENDERER): RENDERER_SHA, str(PREPARE): PREPARE_SHA,
                        str(DISPATCH): DISPATCH_SHA, str(OWN / 'cpu_render.py'): sha(__file__)}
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

    verify_inputs()
    build, audit = read(plan['build_receipt']), read(plan['audit_receipt'])
    require(build['candidate_sha256'] == audit['candidate_sha256'] == plan['scene_sha256']
            and Path(build['candidate']).resolve() == Path(plan['scene']).resolve()
            and build['source_sha256'] == audit['source_sha256'], 'Fresh completed solve/audit scene authority differs')
    require(audit['status'] == 'PASS: actual saved scoped geometry; pixels/author pending'
            and audit['actual_saved_integer_contact_frames'] == audit['actual_self_frames'] == 433
            and audit['raw_replay_half_and_integer_samples'] == 865
            and audit['total_body_crossings'] == audit['total_nonadjacent_self_crossings'] == 0,
            'Full actual saved cloth/body/self/replay audit must pass before rendering')
    # Import the whole exact module under a non-main name. Its entrypoint is not
    # called: only the existing actual 3-GiB kill-on-close Job guard is reused.
    spec = importlib.util.spec_from_file_location('_r43_future_render_job_guard', DISPATCH)
    dispatch = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dispatch)
    job_proof = dispatch.require_capped_job()
    source = transformed_source(RENDERER.read_text(encoding='utf-8'))
    compiled = compile(source, str(RENDERER), 'exec')
    import bpy
    require(Path(bpy.data.filepath).resolve() == Path(plan['scene']).resolve(), 'Wrong actual opened render scene')

    def cpu_check():
        require(time.monotonic() - started < plan['max_work_seconds'], 'Future CPU render work deadline reached')
        scene = bpy.context.scene
        require(scene.render.engine == 'CYCLES' and scene.cycles.device == 'CPU'
                and scene.cycles.samples == 8 and scene.cycles.use_denoising
                and scene.cycles.denoiser == 'OPENIMAGEDENOISE' and not scene.cycles.denoising_use_gpu
                and scene.render.threads_mode == 'FIXED' and scene.render.threads == 2,
                'Actual CPU Cycles8/CPU-denoise/two-thread settings changed')

    def write_receipt(text, encoding='utf-8'):
        value = json.loads(text)
        require(len(value['records']) == 651, 'Incomplete full217x3 original camera frame bank')
        verify_inputs()
        cpu_check()
        value.update(resource_grant=args.resource_grant, max_work_seconds=plan['max_work_seconds'],
                     original_render_source_sha256=RENDERER_SHA,
                     transformed_render_source_sha256=hashlib.sha256(source.encode('utf-8')).hexdigest(),
                     adapter_sha256=sha(__file__), actual_job_guard=job_proof,
                     copied_child_environment=CHILD_ENVIRONMENT, input_sha256=dependencies,
                     limits='Full original camera/frame plan with CPU Cycles8/OIDN. Engine appearance changed from EEVEE; visual/author/export/game acceptance remains pending.')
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
                     R43_CPU_CHECK=cpu_check, R43_WRITE_RECEIPT=write_receipt)
    exec(compiled, namespace)


if __name__ == '__main__':
    main()
