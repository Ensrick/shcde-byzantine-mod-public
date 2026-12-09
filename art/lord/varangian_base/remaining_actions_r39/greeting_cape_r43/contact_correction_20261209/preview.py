"""Render and verify the cape trial's motion inside the existing finite Job.

The original camera/lighting/arm checks and 320px CPU renderer stay frozen.
This adapter samples the entire action at 15 fps and labels its actual audit.
"""

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path


OWN = Path(__file__).resolve().parent
R43 = OWN.parent
ACTIONS = R43.parent
REPO = R43.parents[4]
OLD_SETUP = R43 / 'preview_setup_20261208'
OLD_STAGES = OLD_SETUP / 'next_stage_20261208'
PRIVATE = REPO / '.codex-tmp/lord-greeting-contact-20261209'
REVIEW = Path('C:/CodexArtReviews/byzantine-lord-greeting-contact-20261209')
SCENE = Path('D:/CodexArtBackups/lord-varangian/greeting_cape_r43/greeting_cape_r43_contact1/Lord_R39_greeting_cape_r43_contact1_Cape.blend')
AUDIT = Path('D:/CodexArtWork/Lord_Greeting_Cape_R43/cloth_contact1_20261209/saved_audit/RESULTS.json')
HAND = Path('D:/CodexArtWork/Lord_Greeting_R42/actor_v7_keys_diagnostic/HAND_PROFILE.json')
APPROVED = R43 / 'approved_motion_preview/Lord_Greeting_WIP_Contact_Audit_Failed.mp4'
RENDERER = ACTIONS / 'greeting_r42/render.py'
CPU_RENDER = OLD_STAGES / 'cpu_render_diagnostic_v2.py'
PACKAGER = OLD_STAGES / 'package_diagnostic_320_v2.py'
BODY_SHA = '6d442b4e4a01992939c1c065efba8d5774eff2333c9b9bd7c1037b35a2f0b1bf'
APPROVED_SHA = '02ea4ea2f086184bbc77c4225311d6d60eef9e936965b9cdb71ad9298d714f6b'
HAND_SHA = '9b38584138cc62fd2c69b351cf334f4821a551f614662a89093ab85104a27ab9'
PYTHON_SHA = '3c48fbdcc2ed5c55290e39bef50bd6b1da76f43f3069a4a2624d0b8876a605f5'
PASS = 'PASS: actual saved scoped geometry; pixels/author pending'
REJECT = 'REJECT: actual measured contact(s); no promotion'
RENDER_STATUS = 'COMPLETE_R43_CONTACT_TRIAL_PREVIEW_FRAMES'
MEDIA_STATUS = 'VERIFIED_R43_CONTACT_TRIAL_PREVIEW'
VIEWS = {'front_quarter': [3, -4, .1], 'rear_quarter': [-3, 4, .1], 'right_side': [-4, 0, .1]}
FRAMES = tuple(range(0, 433, 4))
COUNT = len(FRAMES) * len(VIEWS)
FPS = 15


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def required_inputs():
    """Deterministic pins for adding this optional stage to the launch packet."""
    local = Path(os.environ['LOCALAPPDATA'])
    pins = {
        APPROVED: APPROVED_SHA,
        HAND: HAND_SHA,
        RENDERER: 'c3ec381486e3e8cc4bab8ddee35da582d6ae72fd84bce7876016b8d7d8212cea',
        CPU_RENDER: 'add54f6b78229fcd995c901ec1b0552985c9caf73e8e3bb4ee65c1a263f47478',
        PACKAGER: '7a81fbb97568998ab0da44366bcf6b548944b41a02ffb36850c99d689d596050',
        ACTIONS / 'greeting_r42/package_v2.py': 'bb0134c170a5ade5fa98d41b09f18ec3782d4cc8928d49d3a355ce1669c30c20',
        ACTIONS / 'media/common.py': '3c8d39bd978a9afe1b086f3cfd60127ce90f3f1cca81a48091615afc64a9f908',
        ACTIONS / 'media/pixel_guard.py': 'bae47456d070bc0e9dda9096696fe2f44ccaa84217f9c6a90b7713972349fede',
        ACTIONS / 'greeting_r42/actor_adapter/action_guard.py': '880a1fa6687226992da8a29b8b656f4bb9396b57d58101e4b4dc4d83cbe349e8',
        ACTIONS / 'greeting_r42/actor_adapter/source_hands.py': '5293f1c0e45d8e8aca1b9f197c133d78e78cd8c8ba40319105b2031541ff0214',
        ACTIONS.parent / 'arm_reset_r26/guard.py': '6b1262ed82fb7a9f1abc9bdc43942d910885e048bb1af4030798ee750f4d1924',
        Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json'): '34eb1cbeb4f8ed3c8c2a00fa30820e18cb2444b4633b171e53b03989fb54efad',
        ACTIONS / 'signature_memory/rest_eevee_motion_v1/render_eevee.py': '856284af962d344c1d92264c8fc921ef74131fc7f271796c65267961b750747b',
        REPO / 'art/hoplite/sprites/render_sprites.py': '51d45f16ba195982ccfbd5607c2f599cbe12cf5da06223c4889a4169ab1c96a8',
        REPO / 'art/hoplite/sprites/sprite_config.json': 'dbb18422e54d3e1bdd5ab787f5d92490ecab1be20e7f0c5e9605defa970dd087',
        OLD_SETUP / 'cpu_cloth_dispatch.py': '768f71618552110d53e9562707c878d0dcdfd16405936b51ce86dbb85a8c9cf6',
        local / 'Programs/Python/Python313/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe':
            '2ce797a0f88d7f067180338fb227f7b1928ea727bd9a4d7a1d022f7c52af71a3',
        local / 'Programs/youtube-dl-gui/resources/app.asar.unpacked/binaries/ffprobe.exe':
            'ae5db42a4b7d7fa719a325082e447adb5df674a69935117eb9dff2292a1f23ec',
    }
    return {str(path.resolve()): expected for path, expected in pins.items()}


def audit_authority(plan):
    require(plan['stage'] == 'render', 'Exact render stage required')
    require(Path(plan['scene_path']).resolve() == SCENE.resolve(), 'Wrong cape trial scene')
    path = Path(plan['audit_receipt_path']).resolve()
    require(path == AUDIT.resolve() and sha(path) == plan['audit_receipt_sha256'], 'Wrong or changed cape trial audit')
    audit = read(path)
    action = audit['action']
    require(audit['candidate_sha256'] == plan['scene_sha256'] and audit['source_sha256'] == BODY_SHA
            and action['action_id'] == 'greeting_cape_r43_contact1' and action['actor_sha256'] == BODY_SHA
            and action['frame_start'] == 0 and action['frame_end'] == 432 and action['fps'] == 60,
            'Wrong cape trial, protected body or animation clock')
    require(audit['actual_saved_integer_contact_frames'] == audit['actual_self_frames'] == 433
            and audit['raw_replay_half_and_integer_samples'] == 865,
            'Complete saved body, self contact and replay observations required')
    body = audit['total_body_crossings']
    self_pairs = audit['total_nonadjacent_self_crossings']
    require(type(body) is type(self_pairs) is int and body >= 0 and self_pairs >= 0, 'Invalid crossing counts')
    if body == self_pairs == 0:
        require(plan['audit_mode'] == 'pass' and audit['status'] == PASS, 'Expected actual scoped contact pass')
        return audit, 'CAPE TRIAL | measured contact audit passed | visual review'
    require(plan['audit_mode'] == 'measured_reject_diagnostic' and audit['status'] == REJECT,
            'Incomplete or unmeasured failure cannot be previewed')
    return audit, f'CAPE TRIAL WIP | measured contact audit failed ({body} body, {self_pairs} self)'


def stage_paths(plan):
    output = Path(plan['review_output']).resolve()
    require(REVIEW.resolve() == REVIEW and output == REVIEW, 'Wrong or redirected review directory')
    render_receipt = Path(plan['render_receipt']).resolve()
    media_receipt = Path(plan['media_receipt']).resolve()
    for path in (render_receipt, media_receipt):
        require(path.is_relative_to(PRIVATE.resolve()) and path.suffix == '.json' and path.parent.is_dir(),
                'Receipts must be separate JSON files under the owned private work directory')
    require(render_receipt != media_receipt, 'Render and media receipts must be separate')
    return output, render_receipt, media_receipt


def render(plan, plan_path):
    """Called by the pinned Blender worker after admission and plan verification."""
    started = time.monotonic()
    import bpy

    audit, label = audit_authority(plan)
    output, render_receipt, media_receipt = stage_paths(plan)
    require(not output.exists() and not render_receipt.exists() and not media_receipt.exists(), 'Use fresh preview paths')
    require(Path(bpy.data.filepath).resolve() == SCENE.resolve(), 'Open the exact saved trial scene')
    for path, expected in required_inputs().items():
        require(sha(path) == expected, 'Changed render/package input: ' + path)
    pack_python = Path(plan['package_python']).resolve()
    require(pack_python.name.lower() == 'python.exe' and sha(pack_python) == PYTHON_SHA, 'Wrong packaging Python')

    template = load(CPU_RENDER, 'r43_cpu_render_template')
    text = template.transformed_source(RENDERER.read_text(encoding='utf-8'))
    text = template.replace_once(text, "status='COMPLETE_WIP_CONTACT_AUDIT_FAILED_CPU_RENDER_BANK'",
                                 f'status={RENDER_STATUS!r}')
    check_allocation, allocation_summary = template.allocation_tracker(output)
    expected_files = {output / view / f'{index:04d}.png' for view in VIEWS for index in range(len(FRAMES))}
    completed = 0

    def check_cpu():
        require(time.monotonic() - started < 1200, 'Preview render exceeded its work bound')
        scene = bpy.context.scene
        require(scene.render.engine == 'CYCLES' and scene.cycles.device == 'CPU' and scene.cycles.samples == 2
                and scene.render.use_persistent_data and scene.cycles.use_denoising
                and scene.cycles.denoiser == 'OPENIMAGEDENOISE' and not scene.cycles.denoising_use_gpu
                and scene.render.threads_mode == 'FIXED' and scene.render.threads == 2
                and (scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage) == (320, 384, 100),
                'Changed comparison render settings')
        path = Path(scene.render.filepath).resolve()
        require(path in expected_files, 'Frame outside the exact trial bank')
        check_allocation(path)

    def frame_done():
        nonlocal completed
        completed += 1
        if completed % 24 == 0:
            print(f'Trial preview completed {completed}/{COUNT} frames', flush=True)

    def no_op(*_):
        pass

    def store_render(payload, encoding='utf-8'):
        summary = allocation_summary()
        result = json.loads(payload)
        require(len(result['records']) == completed == summary['actual_PNG_files'] == COUNT,
                'Incomplete actual render bank')
        result.update(audit_status=audit['status'], audit_receipt_path=str(AUDIT.resolve()),
                      audit_receipt_sha256=plan['audit_receipt_sha256'],
                      total_body_crossings=audit['total_body_crossings'],
                      total_nonadjacent_self_crossings=audit['total_nonadjacent_self_crossings'],
                      diagnostic_only=(audit['status'] == REJECT), author_approved=False,
                      export_allowed=False, install_allowed=False, output_allocation=summary)
        with render_receipt.open('x', encoding=encoding) as stream:
            json.dump(result, stream, indent=2, allow_nan=False)

    plan_path = Path(plan_path).resolve()
    require(plan_path.is_relative_to(PRIVATE.resolve()) and read(plan_path) == plan, 'Changed preview plan')
    plan_digest = sha(plan_path)
    render_plan = dict(plan, hand_profile=str(HAND), hand_profile_sha256=HAND_SHA,
                       cape_object='Lord_R39_Native_Cape_' + audit['action']['action_id'],
                       frames=list(FRAMES), views=VIEWS, scope=label)
    namespace = dict(__name__='__main__', __file__=str(RENDERER), R43_OUTPUT=output,
                     R43_PLAN_PATH=plan_path, R43_PLAN=render_plan, R43_CPU_CHECK=check_cpu,
                     R43_FRAME_BEGIN=no_op, R43_RENDER_BEGIN=no_op, R43_RENDER_END=no_op,
                     R43_FRAME_FINISH=frame_done, R43_WRITE_RECEIPT=store_render)
    exec(compile(text, str(RENDERER), 'exec'), namespace)
    require(sha(plan_path) == plan_digest, 'Preview plan changed during render')

    # Release the renderer's persistent cache before more CPU processes start.
    bpy.context.scene.render.use_persistent_data = False
    blender_forbidden = ('PYTHONPATH', 'PYTHONHOME', 'PYTHONEXECUTABLE')
    child_env = {key: value for key, value in os.environ.items() if key.upper() not in blender_forbidden}
    child_env.update(template.CHILD_ENVIRONMENT)
    subprocess.run([str(pack_python), '-I', '-B', str(Path(__file__).resolve()),
                    '--package', str(plan_path), plan_digest],
                   env=child_env, stdin=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW,
                   check=True, timeout=210)


def package_source(plan, audit, label):
    """Bind only the action parameters in the existing tested packager."""
    template = load(CPU_RENDER, 'r43_cpu_package_template')
    text = PACKAGER.read_text(encoding='utf-8')
    old_validator = text[text.index('def validate_diagnostic('):text.index('def run(command):')]
    text = template.replace_once(text, old_validator, '')
    changes = {
        'OWN = Path(__file__).resolve().parent': f'OWN = Path({str(OLD_STAGES)!r})',
        "PRIVATE = REPO / '.codex-tmp/lord-greeting-preview-20261208'": f'PRIVATE = Path({str(PRIVATE.resolve())!r})',
        "and output.parent.name.startswith('lord-greeting-')": f'and output.parent == Path({str(REVIEW)!r})',
        '    validate_diagnostic(render, audit)': '    validate_trial(render, audit)',
        'args = parser.parse_args()': 'args = parser.parse_args(PACK_ARGS)',
        'frames == list(range(0, 433, 2))': f'frames == {list(FRAMES)!r}',
        'list(range(217))': f'list(range({len(FRAMES)}))',
        'width, height, fps = 960, 424, 30': f'width, height, fps = 960, 424, {FPS}',
        "'Lord_Greeting_WIP_Contact_Audit_Failed.mp4'": "'Lord_Greeting_Cape_Trial.mp4'",
        "'whole_action_wip.jpg'": "'whole_action_trial.jpg'",
        '    overview_indices = [0, 24, 48, 72, 96, 120, 144, 168, 192, 216]':
            '    overview_indices = [0, 12, 24, 36, 48, 60, 72, 84, 96, 108]',
        "'COMPLETE_WIP_DIAGNOSTIC_TRANSPORT; CONTACT_AUDIT_FAILED; NO_PROMOTION'": repr(MEDIA_STATUS),
        'total_body_crossings=294, total_nonadjacent_self_crossings=1229,':
            f"total_body_crossings={audit['total_body_crossings']}, total_nonadjacent_self_crossings={audit['total_nonadjacent_self_crossings']},",
        'diagnostic_only=True, scene_sha256=SCENE_SHA, audit_status=AUDIT_STATUS,':
            "diagnostic_only=(AUDIT_STATUS == REJECT), scene_sha256=SCENE_SHA, audit_status=AUDIT_STATUS,",
        "limits='Read-only diagnostic of failed cape contacts. Does not correct geometry or supersede rejected audit.'":
            "limits='Saved geometry verdict and visual review remain distinct. Preview does not confer export or install permission.', "
            "approved_reference=dict(path=APPROVED_PATH, sha256=APPROVED_SHA)",
    }
    for before, after in changes.items():
        text = template.replace_once(text, before, after)
    constants = dict(AUDIT_SHA=plan['audit_receipt_sha256'], SCENE_SHA=plan['scene_sha256'],
                     AUDIT_STATUS=audit['status'], RENDER_STATUS=RENDER_STATUS, LABEL=label)
    for name, value in constants.items():
        old = [line for line in text.splitlines() if line.startswith(f'{name} = ')]
        require(len(old) == 1, 'Changed media constant anchor: ' + name)
        text = template.replace_once(text, old[0], f'{name} = {value!r}')
    return text


def package(plan_path, plan_digest):
    """Bundle the checked sequence with the old media checks and same frame clock."""
    require(sha(plan_path) == plan_digest, 'Preview plan changed before packaging')
    plan = read(plan_path)
    audit, label = audit_authority(plan)
    output, render_receipt, media_receipt = stage_paths(plan)
    require(render_receipt.is_file() and not media_receipt.exists(), 'Use the complete native frames and a fresh media receipt')
    for path, expected in required_inputs().items():
        require(sha(path) == expected, 'Changed render/package input: ' + path)
    text = package_source(plan, audit, label)

    def validate_trial(rendered, actual):
        require(rendered['status'] == RENDER_STATUS and rendered['scene_sha256'] == plan['scene_sha256']
                and rendered['audit_status'] == audit['status'] == actual['status']
                and rendered['plan_sha256'] == plan_digest and rendered['dimensions'] == [320, 384]
                and len(rendered['records']) == COUNT, 'Frame bank did not match this exact measured trial')
        for field in ('author_approved', 'export_allowed', 'install_allowed', 'author_accepted', 'source_saved', 'cloth_solved'):
            require(rendered[field] is False, 'Frame bank must remain a preview: ' + field)
        for field in ('total_body_crossings', 'total_nonadjacent_self_crossings'):
            require(rendered[field] == actual[field], 'Changed frame bank contact counts')
        require(rendered['diagnostic_only'] is (actual['status'] == REJECT), 'Mislabeled diagnostic preview')

    pack_args = ['--render', str(render_receipt), '--audit', plan['audit_receipt_path'],
                 '--out', str(output / 'media'), '--receipt', str(media_receipt)]
    scope = dict(__name__='__main__', __file__=str(Path(__file__).resolve()), PACK_ARGS=pack_args,
                 validate_trial=validate_trial, REJECT=REJECT, APPROVED_PATH=str(APPROVED), APPROVED_SHA=APPROVED_SHA)
    exec(compile(text, str(PACKAGER), 'exec'), scope)


if __name__ == '__main__':
    require(len(sys.argv) == 4 and sys.argv[1] == '--package', 'Launch through the guarded trial worker')
    package(Path(sys.argv[2]).resolve(), sys.argv[3])
