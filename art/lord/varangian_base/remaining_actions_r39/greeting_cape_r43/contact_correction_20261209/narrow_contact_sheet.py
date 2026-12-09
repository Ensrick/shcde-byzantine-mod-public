"""Render a 21-pose evidence sheet with the frozen Lord preview recipe."""

import json
from pathlib import Path
import sys
from types import SimpleNamespace


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import narrow_trial
import trial


PREVIEW_SOURCE = HERE / 'narrow_preview.py'
PREVIEW_SHA = '0753386205320b3573fbb712e08d8210286ed927bd8ccd4cb0ad50f5e82962b1'
TRIAL_SHA = '196fe54fc4c9856e75a207b5996f7bd15c5983001d74b192a9aa70ca19035538'
PRIVATE = narrow_trial.PRIVATE.with_name(narrow_trial.PRIVATE.name + '-sheet')
REVIEW = Path('C:/CodexArtReviews/byzantine-lord-greeting-contact-20261209-narrow-sheet')
FRAMES = (0, 24, 42, 48, 56, 71, 96, 125, 150, 175, 192, 210, 225, 252, 270, 293, 320, 350, 380, 405, 432)
VIEWS = ('front_quarter', 'rear_quarter', 'right_side')
PLAN = PRIVATE / 'plans/render.json'


def recipe():
    trial.require(trial.sha(PREVIEW_SOURCE) == PREVIEW_SHA, 'Frozen third trial preview changed')
    import narrow_preview

    context = narrow_preview.load_recipe()
    context.update(PRIVATE=PRIVATE, REVIEW=REVIEW, FRAMES=FRAMES, COUNT=len(FRAMES) * len(VIEWS),
                   __file__=__file__)
    return context


def required_inputs():
    context = recipe()
    return {**context['required_inputs'](),
            str(PREVIEW_SOURCE): PREVIEW_SHA, str(Path(narrow_trial.__file__).resolve()): TRIAL_SHA,
            str((HERE / 'preview.py').resolve()): 'd52af121f91d38544528c87db8a1fbf207559f587060fac74f7afc793568aabb'}


def render(plan, plan_path):
    trial.require(Path(plan_path).resolve() == PLAN.resolve(), 'Only the exact evidence render plan is allowed')
    recipe()['render'](plan, plan_path)


def prepare_plan():
    context = recipe()
    run = narrow_trial.PRIVATE / 'runs/audit'
    end_path = run / 'RESULTS.json'
    guardian_path = run / 'GUARDIAN_RESULT.json'
    end = trial.read(end_path)
    guardian = trial.read(guardian_path)
    trial.require(guardian['ps_host_exit_proven'] is True and end['guardian_exit_code'] == 0
                  and end['cleanup_errors'] == [], 'Actual audit must close before preview')
    audit_path = context['AUDIT']
    audit = trial.read(audit_path)
    counts = audit['total_body_crossings'], audit['total_nonadjacent_self_crossings']
    passed = audit['status'] == context['PASS'] and counts == (0, 0)
    evidence = [audit_path, end_path, guardian_path, Path(__file__)]
    if passed:
        pass_path = narrow_trial.CASE / 'TRIAL_AUDIT_PASS.json'
        trial.require(end['host_exit_code'] == 0 and pass_path.is_file(), 'Passing audit did not complete')
        evidence.append(pass_path)
    else:
        trial.require(audit['status'] == context['REJECT'] and counts[0] <= 294 and counts[1] <= 1229
                      and sum(counts) < 1523, 'Only an improved measured rejection merits sampled review')
        trial.require(audit['failure'] == "ValueError('Actual measured saved contacts require inspection/correction')",
                      'Measured contacts must be the only audit failure')

    scene = narrow_trial.CANDIDATE.resolve()
    plan = dict(stage='render', scene_path=str(scene), scene_sha256=trial.sha(scene),
                audit_receipt_path=str(audit_path.resolve()), audit_receipt_sha256=trial.sha(audit_path),
                audit_mode='pass' if passed else 'measured_reject_diagnostic', review_output=str(REVIEW),
                render_receipt=str(PRIVATE / 'RENDER.json'), media_receipt=str(PRIVATE / 'MEDIA.json'),
                package_python=str(Path(sys.executable).resolve()),
                input_files={str(path.resolve()): trial.sha(path) for path in evidence})
    context['audit_authority'](plan)
    trial.require(not any(path.exists() for path in (REVIEW, PLAN, PRIVATE / 'RENDER.json', PRIVATE / 'MEDIA.json')),
                  'Use fresh review outputs and preserve prior receipts')
    PLAN.parent.mkdir(parents=True, exist_ok=True)
    trial.write_new(PLAN, plan)
    print(f'Pinned 63-image evidence preview of {counts[0]} body and {counts[1]} self crossings: {PLAN}')


def transport_main(arguments):
    trial.require(trial.sha(Path(narrow_trial.__file__)) == TRIAL_SHA, 'Frozen third trial transport changed')
    sys.modules['fast_trial'] = SimpleNamespace(HERE=HERE, PRIVATE=PRIVATE, CANDIDATE=narrow_trial.CANDIDATE,
                                               WORKER=HERE / 'fast_worker.py')
    sys.modules['fast_preview'] = sys.modules[__name__]

    def adjust(text):
        text = narrow_trial.narrower(text)
        text = trial.replace_once(text, 'lord-greeting-contact-20261209-narrow', PRIVATE.name)
        text = trial.replace_once(text, "'native_worker.py', 'fast_bootstrap.py'",
                                  "'native_worker.py', 'narrow_contact_sheet.py'")
        return trial.replace_once(text, "fast.HERE / 'fast_bootstrap.py'",
                                  "fast.HERE / 'narrow_contact_sheet.py'")

    sys.argv = [sys.argv[0], '--stage', 'render', *arguments]
    trial.require(not any(value.startswith('--stage') for value in arguments), 'Only the render stage is permitted')
    narrow_trial.derived('fast_transport', adjust).main()


def compose_pages(read_image, label):
    """Yield three readable sheets without changing the underlying frame pixels."""
    from PIL import Image, ImageDraw, ImageFont

    font = ImageFont.load_default(size=19)
    header, row_height, width = 70, 412, 960
    for start in range(0, len(FRAMES), 7):
        sheet = Image.new('RGB', (width, header + 7 * row_height), (38, 38, 38))
        draw = ImageDraw.Draw(sheet)
        draw.text((12, 7), label, fill=(255, 221, 112), font=font)
        for index, view in enumerate(VIEWS):
            draw.text((320 * index + 12, 42), view.replace('_', ' ').title(), fill='white', font=font)
        for row, phase in enumerate(FRAMES[start:start + 7]):
            y = header + row * row_height
            draw.text((12, y + 3), f'{phase / 60:.2f}s | source frame {phase}', fill='white', font=font)
            for index, view in enumerate(VIEWS):
                with read_image(view, phase) as image:
                    trial.require(image.size == (320, 384) and image.mode == 'RGB', 'Unexpected source frame pixels')
                    sheet.paste(image, (320 * index, y + 28))
        yield sheet


def package(plan_path, digest):
    trial.require(plan_path == PLAN.resolve() and trial.sha(plan_path) == digest, 'Frozen evidence plan changed')
    context = recipe()
    guard_source = context['OLD_SETUP'] / 'cpu_cloth_dispatch.py'
    trial.require(trial.sha(guard_source) == required_inputs()[str(guard_source.resolve())], 'Finite Job guard changed')
    context['load'](guard_source, '_r43_sheet_job_guard').require_capped_job()
    plan = trial.read(plan_path)
    audit, label = context['audit_authority'](plan)
    output, render_path, media_path = context['stage_paths'](plan)
    render = trial.read(render_path)
    trial.require(render['status'] == context['RENDER_STATUS'] and render['plan_sha256'] == digest
                  and render['scene_sha256'] == plan['scene_sha256'] and render['audit_status'] == audit['status']
                  and render['audit_receipt_sha256'] == plan['audit_receipt_sha256'] and render['dimensions'] == [320, 384]
                  and not any(render[field] for field in ('author_accepted', 'export_allowed', 'install_allowed', 'source_saved', 'cloth_solved')),
                  'Only read-only evidence of the exact measured render may be packaged')
    for field in ('total_body_crossings', 'total_nonadjacent_self_crossings'):
        trial.require(render[field] == audit[field], 'Changed render contact counts')
    expected = [(view, index, frame) for view in VIEWS for index, frame in enumerate(FRAMES)]
    rows = render['records']
    trial.require([(row['view'], row['index'], row['frame']) for row in rows] == expected, 'Incomplete or reordered evidence bank')
    sources = {}
    for row in rows:
        path = Path(row['file']).resolve()
        filename = f"{row['index']:04d}.png"
        trial.require(path == output / row['view'] / filename and trial.sha(path) == row['sha256']
                      and row['pixels']['passed'] is True, 'Wrong or changed rendered sample')
        sources[(row['view'], row['frame'])] = path

    approved = context['APPROVED']
    trial.require(trial.sha(approved) == context['APPROVED_SHA'], 'Approved baseline changed')
    from PIL import Image

    def read_image(view, phase):
        with Image.open(sources[(view, phase)]) as image:
            return image.convert('RGB')

    media = output / 'media'
    media.mkdir(exist_ok=False)
    sheets = []
    for index, sheet in enumerate(compose_pages(read_image, label + ' | 21 sampled poses'), start=1):
        with sheet:
            path = media / f'Cape_Contact_Review_{index}.jpg'
            sheet.save(path, quality=93, subsampling=0)
            with Image.open(path) as opened:
                opened.load()
                trial.require(opened.size == sheet.size, 'Saved evidence sheet dimensions changed')
        sheets.append(dict(path=str(path), sha256=trial.sha(path), bytes=path.stat().st_size))
    audit_path = Path(plan['audit_receipt_path'])
    trial.require(len(sheets) == 3 and trial.sha(plan_path) == digest
                  and trial.sha(audit_path) == plan['audit_receipt_sha256'],
                  'Incomplete or changed visual evidence')
    trial.write_new(media_path, dict(status='VERIFIED_R43_CONTACT_TRIAL_SHEETS', audit_status=audit['status'],
                                    audit_receipt_path=str(audit_path), scene_sha256=plan['scene_sha256'],
                                    render_receipt_sha256=trial.sha(render_path), sheets=sheets,
                                    frames=FRAMES, views=VIEWS, approved_reference=str(approved),
                                    approved_reference_sha256=context['APPROVED_SHA'],
                                    scope='Sampled posed appearance, not a motion preview or acceptance',
                                    author_approved=False, export_allowed=False, install_allowed=False))
    print(json.dumps(sheets))


def native_main():
    args = sys.argv[sys.argv.index('--') + 1:]
    trial.require(len(args) == 4 and args[0] == '--plan' and args[2] == '--expected-plan-sha256',
                  'Use the existing guarded native render CLI')
    path = Path(args[1]).resolve()
    trial.require(path == PLAN.resolve() and trial.sha(path) == args[3] and trial.read(path)['stage'] == 'render',
                  'The evidence worker is render-only')
    trial.PRIVATE, trial.CANDIDATE = PRIVATE, narrow_trial.CANDIDATE
    sys.modules['preview'] = sys.modules[__name__]
    import native_worker

    native_worker.main()


if __name__ == '__main__':
    mode = sys.argv[1:2]
    if mode == ['preview-plan'] and len(sys.argv) == 2:
        prepare_plan()
    elif mode == ['transport']:
        transport_main(sys.argv[2:])
    elif mode == ['--package'] and len(sys.argv) == 4:
        package(Path(sys.argv[2]).resolve(), sys.argv[3])
    else:
        native_main()
