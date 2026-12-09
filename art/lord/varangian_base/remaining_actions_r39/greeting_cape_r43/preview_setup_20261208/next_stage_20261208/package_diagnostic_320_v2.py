"""Package the actual rejected R43 cape as a visibly labelled diagnostic only.

V2 fixes diagnostic frames at320x384 and video at960x424.
Derived from greeting_r42/package_v2.py; original full-bank, frame decoding,
pixel, transport and duration checks are retained. This script does not render
Blender frames, fix geometry, change an audit verdict or authorize promotion.
Run under the root-owned finite Job/guardian after storage admission. It writes
only a fresh media leaf in the admitted C: review and a fresh private receipt.
"""
import argparse
import hashlib
import json
import importlib.util
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

OWN = Path(__file__).resolve().parent
REMAINING = OWN.parents[2]
REPO = REMAINING.parents[3]
PRIVATE = REPO / '.codex-tmp/lord-greeting-preview-20261208'
REVIEWS = Path('C:/CodexArtReviews')
PARENT = REMAINING / 'greeting_r42/package_v2.py'
PARENT_SHA = 'bb0134c170a5ade5fa98d41b09f18ec3782d4cc8928d49d3a355ce1669c30c20'
SCENE_SHA = '8e1960dc2c5a9082f4732444a6d16a108472dc0257c674a85c1a9fedc6381779'
AUDIT_STATUS = 'REJECT: actual measured contact(s); no promotion'
AUDIT_SHA = 'e7088b198af35579512ca2e07f1fbc29da578e2a7f55efef5aa8ecf2de8ec057'
RENDER_STATUS = 'COMPLETE_WIP_CONTACT_AUDIT_FAILED_CPU_RENDER_BANK'
LABEL = 'WIP - contact audit failed; not approved | CPU320px preview'
VIEWS = ['front_quarter', 'rear_quarter', 'right_side']
DISPATCH = OWN.parent / 'cpu_cloth_dispatch.py'
DISPATCH_SHA = '768f71618552110d53e9562707c878d0dcdfd16405936b51ce86dbb85a8c9cf6'
WORK_SECONDS = 180
sys.path.insert(0, str(REMAINING / 'media'))
from common import FF, PROBE, EXPECTED_BINARIES
from pixel_guard import uint8_rgb


def require(value, reason):
    if not value:
        raise RuntimeError(reason)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def validate_diagnostic(render, audit):
    """Do not turn a rejected candidate into a production-approved render."""
    require(render['status'] == RENDER_STATUS, 'Only explicit diagnostic render receipt accepted')
    require(render['diagnostic_only'] is True, 'Diagnostic-only provenance required')
    for field in ('author_approved', 'export_allowed', 'install_allowed'):
        require(render[field] is False, 'Forbidden diagnostic promotion flag: ' + field)
    for field in ('author_accepted', 'source_saved', 'cloth_solved'):
        require(render.get(field, False) is False, 'Render must not alter source or claim acceptance: ' + field)
    require(render['scene_sha256'] == audit['candidate_sha256'] == SCENE_SHA,
            'Exact saved R43 scene required')
    require(render['audit_status'] == audit['status'] == AUDIT_STATUS,
            'Actual contact-audit rejection must remain explicit')
    require(render['total_body_crossings'] == audit['total_body_crossings'] == 294
            and render['total_nonadjacent_self_crossings'] == audit['total_nonadjacent_self_crossings'] == 1229,
            'Exact measured defect counts required')
    require(audit['actual_saved_integer_contact_frames'] == audit['actual_self_frames'] == 433
            and audit['raw_replay_half_and_integer_samples'] == 865,
            'Full actual rejected geometry/replay coverage required')
    require(render['dimensions'] == [320, 384] and len(render['records']) == 651,
            'Exact original complete three-angle bank required')


def run(command):
    result = subprocess.run([str(x) for x in command], capture_output=True, timeout=180)
    require(result.returncode == 0, result.stderr.decode(errors='replace'))
    return result.stdout


def main():
    started = time.monotonic()
    require(sha(DISPATCH) == DISPATCH_SHA, 'Qualified finite Job guard source changed')
    spec = importlib.util.spec_from_file_location('_r43_diagnostic_media_job_guard', DISPATCH)
    dispatch = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dispatch)
    job_proof = dispatch.require_capped_job()

    def check_work():
        require(time.monotonic() - started < WORK_SECONDS, 'Diagnostic media180s work deadline reached')
        for key in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
            require(os.environ.get(key) == '2', 'Copied CPU2 media environment required')
        for key in ('CUDA_VISIBLE_DEVICES', 'HIP_VISIBLE_DEVICES', 'ROCR_VISIBLE_DEVICES'):
            require(os.environ.get(key) == '-1', 'Diagnostic media must not enable GPU work')

    check_work()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--render', type=Path, required=True)
    parser.add_argument('--audit', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--receipt', type=Path, required=True)
    args = parser.parse_args()
    render_path, audit_path = args.render.resolve(), args.audit.resolve()
    output, receipt = args.out.resolve(), args.receipt.resolve()
    require(output.name == 'media' and output.parent.parent == REVIEWS.resolve()
            and output.parent.name.startswith('lord-greeting-')
            and output.parent.drive.upper() == 'C:' and output.parent.is_dir()
            and not output.exists(), 'Fresh media leaf in the admitted C: Lord review required')
    require(render_path.is_relative_to(PRIVATE.resolve()) and render_path.is_file(),
            'Actual render receipt must be preserved in private project work')
    require(receipt.is_relative_to(PRIVATE.resolve()) and receipt.parent.is_dir()
            and not receipt.exists() and not receipt.is_relative_to(REVIEWS.resolve()),
            'Fresh private receipt outside disposable review required')
    render, audit = read(render_path), read(audit_path)
    require(Path(render['audit_receipt_path']).resolve() == audit_path
            and sha(audit_path) == render['audit_receipt_sha256'] == AUDIT_SHA,
            'Changed or substituted audit receipt')
    require(sha(PARENT) == PARENT_SHA, 'Original media parent source changed')
    validate_diagnostic(render, audit)
    rows = render['records']
    views = list(dict.fromkeys(row['view'] for row in rows))
    require(views == VIEWS, 'Exact three original camera order required')
    for tool in (FF, PROBE):
        require(sha(tool) == EXPECTED_BINARIES[str(tool)], 'Changed media binary')
    banks = {view: sorted((row for row in rows if row['view'] == view), key=lambda row: row['index'])
             for view in views}
    frames = [row['frame'] for row in banks[views[0]]]
    require(frames == list(range(0, 433, 2)), 'Exact complete217 source phases required')
    for view in views:
        require([row['frame'] for row in banks[view]] == frames
                and [row['index'] for row in banks[view]] == list(range(217)),
                'Missing, duplicated or reordered camera phase')
    for row in rows:
        check_work()
        path = Path(row['file']).resolve()
        require(path.is_relative_to(output.parent) and path.is_file()
                and sha(path) == row['sha256'], 'Changed/outside actual rendered frame')
    output.mkdir(exist_ok=False)
    width, height, fps = 960, 424, 30
    label_font = ImageFont.load_default(size=16)
    video = output / 'Lord_Greeting_WIP_Contact_Audit_Failed.mp4'
    command = [FF, '-hide_banner', '-loglevel', 'error', '-nostdin', '-n', '-f', 'rawvideo',
               '-pix_fmt', 'rgb24', '-s', f'{width}x{height}', '-r', str(fps), '-i', 'pipe:0',
               '-an', '-filter_threads', '1', '-vf', 'scale=in_range=full:out_range=tv:out_color_matrix=bt709',
               '-c:v', 'libx264', '-threads', '2', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
               '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709',
               '-color_trc', 'bt709', '-movflags', '+faststart', video]

    def compose(index):
        image = Image.new('RGB', (width, height), (38, 38, 38))
        draw = ImageDraw.Draw(image)
        draw.text((12, 2), LABEL, fill=(255, 221, 112), font=label_font)
        for column, view in enumerate(views):
            with Image.open(banks[view][index]['file']) as source:
                require(source.size == (320, 384), 'Actual source frame dimensions changed')
                image.paste(source.convert('RGB'), (320 * column, 40))
            draw.text((320 * column + 12, 23),
                      view.replace('_', ' ').title() + f' | {frames[index] / 60:.2f}s', fill='white')
        return image

    encoder = subprocess.Popen([str(x) for x in command], stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for index in range(len(frames)):
            check_work()
            image = compose(index)
            encoder.stdin.write(image.tobytes())
            image.close()
        encoder.stdin.close()
        error = encoder.stderr.read()
        require(encoder.wait(timeout=180) == 0, error.decode(errors='replace'))
    finally:
        if encoder.poll() is None:
            encoder.kill()
            encoder.wait(timeout=10)
        encoder.stderr.close()
    probe = json.loads(run([PROBE, '-v', 'error', '-select_streams', 'v:0', '-count_frames',
                            '-show_streams', '-show_format', '-of', 'json', video]))
    stream = probe['streams'][0]
    require((stream['width'], stream['height'], stream['pix_fmt'], int(stream['nb_read_frames']))
            == (width, height, 'yuv420p', len(frames)), 'Unexpected actual encoded video bank')
    require(stream['r_frame_rate'] == stream['avg_frame_rate'] == f'{fps}/1'
            and abs(float(probe['format']['duration']) - len(frames) / fps) < .002,
            'Actual video clock or duration changed')
    decoder = subprocess.Popen([str(x) for x in [FF, '-hide_banner', '-loglevel', 'error', '-nostdin',
        '-threads', '2', '-i', video, '-filter_threads', '1', '-vf',
        'scale=in_color_matrix=bt709:in_range=tv:out_range=full', '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1']],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    errors, sheets, sheet = [], [], None
    overview_indices = [0, 24, 48, 72, 96, 120, 144, 168, 192, 216]
    overview = Image.new('RGB', (960, 5 * 212), (38, 38, 38))
    try:
        for index in range(len(frames)):
            check_work()
            raw = decoder.stdout.read(width * height * 3)
            require(len(raw) == width * height * 3, 'Short actual video decode')
            actual = np.frombuffer(raw, np.uint8).reshape(height, width, 3)
            for column in range(3):
                uint8_rgb(actual[40:, 320 * column:320 * (column + 1), :])
            reference = compose(index)
            expected = np.asarray(reference, np.uint8)
            errors.append(float(np.abs(actual.astype(np.int16) - expected).mean()))
            reference.close()
            if index % 20 == 0:
                sheet = Image.new('RGB', (960, 3 * 212), (38, 38, 38))
            if index % 20 in (0, 4, 8, 12, 16) or index == len(frames) - 1:
                strip = Image.fromarray(actual).resize((480, 212), Image.Resampling.LANCZOS)
                slot = (index % 20) // 4
                sheet.paste(strip, ((slot % 2) * 480, (slot // 2) * 212))
                strip.close()
            if index in overview_indices:
                slot = overview_indices.index(index)
                strip = Image.fromarray(actual).resize((480, 212), Image.Resampling.LANCZOS)
                overview.paste(strip, ((slot % 2) * 480, (slot // 2) * 212))
                strip.close()
            if index % 20 == 19 or index == len(frames) - 1:
                path = output / f'decoded_{index // 20:02d}.jpg'
                sheet.save(path, quality=90)
                sheets.append(str(path))
                sheet.close()
                sheet = None
        require(not decoder.stdout.read(1), 'Unexpected decoded trailing frame bytes')
        error = decoder.stderr.read()
        require(decoder.wait(timeout=30) == 0, error.decode(errors='replace'))
    finally:
        if decoder.poll() is None:
            decoder.kill()
            decoder.wait(timeout=10)
        decoder.stdout.close()
        decoder.stderr.close()
        if sheet is not None:
            sheet.close()
    require(max(errors) < 5 and np.mean(errors) < 3,
            'Preserve diagnostic media: excessive decoded transport error')
    overview_path = output / 'whole_action_wip.jpg'
    overview.save(overview_path, quality=92)
    overview.close()
    require(sha(audit_path) == render['audit_receipt_sha256'], 'Audit changed during packaging')
    check_work()
    record = dict(status='COMPLETE_WIP_DIAGNOSTIC_TRANSPORT; CONTACT_AUDIT_FAILED; NO_PROMOTION',
        diagnostic_only=True, scene_sha256=SCENE_SHA, audit_status=AUDIT_STATUS,
        total_body_crossings=294, total_nonadjacent_self_crossings=1229,
        audit_receipt_sha256=sha(audit_path), render_receipt_sha256=sha(render_path),
        recipe_sha256=sha(__file__), parent_recipe_sha256=sha(PARENT),
        actual_job_guard=job_proof, max_work_seconds=WORK_SECONDS,
        video=dict(path=str(video), sha256=sha(video), bytes=video.stat().st_size), probe=probe,
        source_frames=frames, source_fps=60, output_fps=fps, actual_duration=len(frames) / fps, views=views,
        visible_WIP_label=LABEL, every_decoded_frame_pixel_checked=True, source_composite_errors=errors,
        review_sheets=sheets, whole_action_sheet=dict(path=str(overview_path), sha256=sha(overview_path)),
        scope=render['scope'], author_approved=False, author_accepted=False,
        export_allowed=False, install_allowed=False, installed=False,
        limits='Read-only diagnostic of failed cape contacts. Does not correct geometry or supersede rejected audit.')
    with receipt.open('x', encoding='utf-8') as destination:
        json.dump(record, destination, indent=2, allow_nan=False)
        destination.write('\n')
    print(json.dumps(record['video']))


if __name__ == '__main__':
    main()
