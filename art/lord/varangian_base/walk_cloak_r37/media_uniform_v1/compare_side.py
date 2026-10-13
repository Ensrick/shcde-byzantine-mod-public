"""Compare verified R36/R37 right-side walks at identical timing/camera, without rerendering."""
import argparse
from pathlib import Path
import uuid
import numpy as np
from PIL import Image, ImageDraw
from media_common import (OWN, OUT, BANK_ROOT, FRAMES, FRAME_COUNT, SIZE, FPS, SECONDS,
                          ACTOR_SHA256, FF, FF_SHA256, PROBE_SHA256, MAX_BYTES,
                          sha, read_json, require, write_new_json, owned_out, owned_root,
                          recipe_hashes, check_executables, check_package_runtime,
                          verify_inputs, validate_manifest)
from video_io import run, probe, decode, encode_options, frame_error, validate_errors
import pixel_guard

OLD_OUT = OUT.parent / 'Lord_Cloak_Walk_R36_Fixed'
OLD_NATIVE_SHA256 = 'fb749b778d48cf8c948c6b1c5685f78acd9d6e4d88e246431b157098a6faef7f'
OLD_MEDIA_SHA256 = '0909fdf09a17ad13f67fa0119516cf65e1d25ef022938c755119eced1f31e011'
OLD_PACKAGE_SHA256 = 'cd53e4a9f4c8c4ae210b4617686a7f76901f8470bc1180634ba721dac38c0ae5'
OLD_RENDER_SHA256 = '351971f6827c7fa46a30b0fdc81858337cf9f8ee0deaaa0ff2b2c9f67ac7547a'
OLD_SIDE_SHA256 = 'db350e68594147aee7b63c7e683f29738eab94a724fc06afd95cfbd69d395ee4'
MATCH_FIELDS = ('view', 'frame_numbers', 'dimensions', 'playback_fps', 'duration_seconds',
                'native_fps', 'cycles_samples', 'still_cycles_samples', 'camera_direction',
                'target', 'ortho_scale', 'lights', 'fixed_seed', 'threads', 'denoising',
                'denoiser', 'cycles_device', 'gpu_devices', 'pixel_guard_policy')
TINT_FIELDS = ('player', 'source_material', 'base_color_linear', 'team_grey', 'preserved')


def matching_appearance(old, new):
    for key in MATCH_FIELDS:
        require(old[key] == new[key], 'Comparison appearance/timing differs: ' + key)
    for key in TINT_FIELDS:
        require(old['cape_preview_red'][key] == new['cape_preview_red'][key],
                'Comparison cloak tint/shader differs: ' + key)
    require(old['actor_source_sha256'] == new['actor_source_sha256'] == ACTOR_SHA256,
            'Comparison protected actor source differs')
    return {'render_fields': list(MATCH_FIELDS), 'tint_fields': list(TINT_FIELDS),
            'actor_source_sha256': ACTOR_SHA256, 'matched': True}


def component_contract(media, record, video, pinned_video_sha=None):
    require(media['decoded_frames'] == 240 and media['source_and_decoded_frames_pixel_guarded'] == 240,
            'Comparison requires a complete four-view guarded media bank')
    require(media['actor_source_sha256'] == ACTOR_SHA256 and media['frame_numbers'] == list(FRAMES),
            'Comparison component actor phases differ')
    require(media['fps'] == FPS and media['duration_seconds'] == SECONDS, 'Comparison playback differs')
    require(media['pixel_guard_policy'] == pixel_guard.POLICY and media['synthetic_closure'] is False,
            'Comparison component pixel/closure authority differs')
    require(media['native_sha256'] == record['source_sha256'], 'Comparison native/render authority differs')
    require(media['files'][video.name] == sha(video), 'Comparison component changed')
    if pinned_video_sha is not None:
        require(sha(video) == pinned_video_sha, 'Frozen R36 component changed')
    details = media['videos']['right_side']
    require(details['frames'] == details['decoded_frames'] == FRAME_COUNT and details['fps'] == FPS
            and details['duration_seconds'] == SECONDS and details['dimensions'] == list(SIZE)
            and details['all_frames_decoded'] and details['all_frames_contact_sheeted'],
            'Comparison component transport coverage differs')
    require(details['source_render_receipt_sha256'] == sha(Path(record['_receipt_path'])),
            'Component/render hash authority differs')
    verify_inputs(media['native_inputs'])
    return probe(video, SIZE)


def old_authority():
    media_path, package_path = OLD_OUT / 'MEDIA.json', OLD_OUT / 'PACKAGE_INTENT.json'
    require(sha(media_path) == OLD_MEDIA_SHA256 and sha(package_path) == OLD_PACKAGE_SHA256,
            'Frozen R36 media/package receipt changed')
    media, package = read_json(media_path), read_json(package_path)
    require(media['native_sha256'] == OLD_NATIVE_SHA256, 'Comparison does not use original R36 review')
    render_path = Path(package['bank']) / 'review__right_side/render.json'
    require(sha(render_path) == OLD_RENDER_SHA256, 'Frozen R36 right-side render receipt changed')
    record = read_json(render_path)
    record['_receipt_path'] = str(render_path)
    video = OLD_OUT / 'right_side_walk.mp4'
    info = component_contract(media, record, video, OLD_SIDE_SHA256)
    return media_path, media, render_path, record, video, info


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=BANK_ROOT)
    parser.add_argument('--out', type=Path, default=OUT)
    parser.add_argument('--old-only-preflight', action='store_true')
    args = parser.parse_args()
    root, out = owned_root(args.root), owned_out(args.out)
    check_executables()
    runtime = check_package_runtime()
    old_media_path, old_media, old_render_path, old_record, old_video, old_probe = old_authority()
    if args.old_only_preflight:
        count = 0
        for frame in decode(old_video, SIZE):
            pixel_guard.uint8_rgb(frame)
            count += 1
        require(count == FRAME_COUNT, 'R36 actual component decode incomplete')
        print('Frozen R36 right-side receipt/actual native/input/MP4 hashes, matching timing and all60 actual decoded pixel guards PASS; no output writes', flush=True)
        return
    new_media_path, package_path = out / 'MEDIA.json', out / 'PACKAGE_INTENT.json'
    new_media, package = read_json(new_media_path), read_json(package_path)
    require(Path(package['bank']).resolve().parent == root, 'R37 bank outside explicitly owned root')
    require(new_media['recipes'] == recipe_hashes() and new_media['package_runtime'] == runtime,
            'R37 media recipes/runtime changed')
    new_render_path = Path(package['bank']) / 'review__right_side/render.json'
    require(sha(new_render_path) == package['render_receipts']['right_side'], 'R37 render receipt changed')
    new_record = read_json(new_render_path)
    validate_manifest(new_record, 'right_side')
    new_record['_receipt_path'] = str(new_render_path)
    new_video = out / 'right_side_walk.mp4'
    new_probe = component_contract(new_media, new_record, new_video)
    matched = matching_appearance(old_record, new_record)
    inputs = {
        'old_media_sha256': sha(old_media_path), 'old_render_sha256': sha(old_render_path),
        'old_video_sha256': sha(old_video), 'old_native_sha256': old_media['native_sha256'],
        'new_media_sha256': sha(new_media_path), 'new_package_sha256': sha(package_path),
        'new_render_sha256': sha(new_render_path), 'new_video_sha256': sha(new_video),
        'new_native_sha256': new_media['native_sha256'], 'recipes': recipe_hashes(),
        'comparison_recipe_sha256': sha(OWN / 'compare_side.py'), 'package_runtime': runtime,
        'ffmpeg_sha256': FF_SHA256, 'ffprobe_sha256': PROBE_SHA256, 'matched_appearance': matched,
    }
    video, receipt_path = out / 'R36_R37_side_comparison.mp4', out / 'SIDE_COMPARISON.json'
    dimensions = (SIZE[0] * 2, SIZE[1])
    if receipt_path.exists():
        receipt = read_json(receipt_path)
        require(receipt['inputs'] == inputs, 'Existing comparison input/recipe authority changed')
        if not video.exists():
            pending = Path(receipt['pending'])
            require(pending.parent == out / '_package_pending' and sha(pending) == receipt['output']['sha256'],
                    'Missing receipted comparison pending artifact')
            pending.rename(video)
        require(sha(video) == receipt['output']['sha256'], 'Receipted comparison changed')
        probe(video, dimensions)
        for name, digest in receipt['sheets'].items():
            if not (out / name).exists():
                pending_sheet = Path(receipt['sheet_pending'][name]['pending'])
                require(pending_sheet.parent == out / '_package_pending' and sha(pending_sheet) == digest,
                        'Missing receipted comparison sheet/pending bytes')
                pending_sheet.rename(out / name)
            require(sha(out / name) == digest, 'Comparison review sheet changed')
        print('Complete verified R36-left/R37-right comparison reused', video, flush=True)
        return
    require(not video.exists(), 'Unreceipted comparison preserved; never overwrite')
    require((out / '_package_pending').is_dir() and not (out / '_package_pending').is_symlink(),
            'Missing/unowned completed package pending directory')
    pending = out / '_package_pending' / (uuid.uuid4().hex + '_' + video.name)
    command = [str(FF), '-hide_banner', '-loglevel', 'error', '-nostdin', '-n',
               '-filter_complex_threads', '1', '-threads', '2', '-i', str(old_video),
               '-threads', '2', '-i', str(new_video),
               '-filter_complex', '[0:v][1:v]hstack=inputs=2,setsar=1[comparison]',
               '-map', '[comparison]', '-fps_mode', 'passthrough', *encode_options(), str(pending)]
    run(command)
    info, errors = probe(pending, dimensions), {'R36_left': [], 'R37_right': []}
    sheets = {}
    combined, left, right = decode(pending, dimensions), decode(old_video, SIZE), decode(new_video, SIZE)
    try:
        for index, (pair, old, new) in enumerate(zip(combined, left, right, strict=True)):
            for name, block, source in (('R36_left', pair[:, :SIZE[0]], old), ('R37_right', pair[:, SIZE[0]:], new)):
                pixel_guard.uint8_rgb(block)
                pixel_guard.uint8_rgb(source)
                errors[name].append(frame_error(block, source))
            if index % 20 == 0:
                sheet = Image.new('RGB', (dimensions[0] * 4, (dimensions[1] + 20) * 5), (42, 42, 42))
                draw = ImageDraw.Draw(sheet)
            cell, width, height = index % 20, dimensions[0], dimensions[1]
            x, y = cell % 4 * width, cell // 4 * (height + 20)
            sheet.paste(Image.fromarray(pair), (x, y))
            draw.text((x + 5, y + height + 2), f'R36 left / R37 right; actor{FRAMES[index]}; video{index}', fill='white')
            if index % 20 == 19:
                name = f'side_comparison_frames_{index // 20 + 1}.jpg'
                target = out / name
                require(not target.exists(), 'Unreceipted comparison sheet preserved; never overwrite')
                temporary = out / '_package_pending' / (uuid.uuid4().hex + '_' + name)
                sheet.save(temporary, quality=90, optimize=True)
                sheet.close()
                require(temporary.stat().st_size < MAX_BYTES, 'Comparison sheet exceeds 5 MB')
                sheets[name] = {'pending': str(temporary), 'sha256': sha(temporary)}
    finally:
        combined.close()
        left.close()
        right.close()
    transport = {key: validate_errors(value, key) for key, value in errors.items()}
    require(sha(old_media_path) == inputs['old_media_sha256'] and sha(old_render_path) == inputs['old_render_sha256']
            and sha(old_video) == inputs['old_video_sha256'], 'R36 evidence changed during comparison')
    require(sha(new_media_path) == inputs['new_media_sha256'] and sha(package_path) == inputs['new_package_sha256']
            and sha(new_render_path) == inputs['new_render_sha256'] and sha(new_video) == inputs['new_video_sha256'],
            'R37 evidence changed during comparison')
    verify_inputs(old_media['native_inputs'])
    verify_inputs(new_media['native_inputs'])
    receipt = {
        'status': 'COMPLETE SAME-SPEED COMPARISON TRANSPORT; VISUAL/AUTHOR REVIEW PENDING',
        'inputs': inputs, 'layout': ['R36 left', 'R37 right'], 'encode_command': command,
        'pending': str(pending), 'component_probes': {'R36': old_probe, 'R37': new_probe},
        'output': {'path': str(video), 'sha256': sha(pending), 'bytes': pending.stat().st_size,
                   'dimensions': list(dimensions), 'frames': FRAME_COUNT, 'fps': FPS,
                   'duration_seconds': SECONDS, 'probe': info},
        'pixel_guard_policy': pixel_guard.POLICY, 'decoded_output_frames': FRAME_COUNT,
        'half_frames_compared_and_pixel_guarded': FRAME_COUNT * 2, 'transport_errors': transport,
        'sheets': {name: row['sha256'] for name, row in sheets.items()}, 'sheet_pending': sheets,
        'native_wrap_gap_m': {'R36': old_media['native_wrap_gap_m'], 'R37': new_media['native_wrap_gap_m']},
        'synthetic_closure': False,
        'scope': 'Existing verified complete right-side MP4s stacked without resizing/cropping/retiming; identical camera, actor phases, production light/tint and playback. All60 decoded pairs inspected numerically; no native saves or rerender.',
        'limits': 'Lossy H264 transport proof, not weight/naturality/contact or author acceptance. Actual cloth cycles may differ; original actor phase and source are matched. Native reset remains visible and reported.',
    }
    write_new_json(receipt_path, receipt)
    pending.rename(video)
    for name, row in sheets.items():
        Path(row['pending']).rename(out / name)
    print('Complete same-speed R36-left/R37-right comparison, all60 pairs guarded', video, flush=True)


if __name__ == '__main__':
    main()
