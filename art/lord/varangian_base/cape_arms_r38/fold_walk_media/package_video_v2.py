"""Verify every receipted R38 PNG, package two full MP4s and every decoded frame as JPG sheets."""
import argparse
from pathlib import Path
import shutil
import uuid
import numpy as np
from PIL import Image, ImageDraw
from media_common_v2 import (OWN, ROOT, BANK_ROOT, OUT, VIEWS, FRAMES, FRAME_COUNT, SIZE, STILL_SIZE, FPS, SECONDS,
                          FF, FF_SHA256, PROBE_SHA256, MAX_BYTES, sha, read_json, require, write_new_json,
                          checkpoint, bank_path, owned_out, frame_names, validate_manifest, validate_png,
                          check_executables, check_package_runtime, recipe_hashes, verify_inputs)
from video_io import run, probe, decode, encode_options, frame_error, validate_errors
import pixel_guard


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=BANK_ROOT)
    parser.add_argument('--bank', default='media_fold_walk_v2')
    parser.add_argument('--out', type=Path, default=OUT)
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--view', choices=('all', *VIEWS), default='all')
    args = parser.parse_args()
    views = tuple(VIEWS) if args.view == 'all' else (args.view,)
    destination = args.out if args.view == 'all' else args.out/args.view
    bank, out = bank_path(args.root, args.bank), owned_out(destination)
    check_executables()
    runtime = check_package_runtime()
    sources = {}
    native = None
    for view in views:
        folder = bank / ('review__' + view)
        record = read_json(folder / 'render.json')
        validate_manifest(record, view)
        require(not record['diagnostic_stills'] and record['requested_still_scene_frame'] == 240, 'Diagnostic triplet is not a full review bank')
        native = native or record['source_sha256']
        require(native == record['source_sha256'], 'Mixed native candidates across views')
        require(record['cycles_samples'] == next(iter(sources.values()))[1]['cycles_samples'] if sources else True, 'Mixed frame samples')
        require(record['frame_folder'] == view + '_walk', 'Unsafe frame folder')
        frame_folder = folder / record['frame_folder']
        require(not frame_folder.is_symlink() and {p.name for p in frame_folder.iterdir()} == set(frame_names()), 'Unexpected frame artifacts')
        paths = [frame_folder / name for name in frame_names()]
        for index, path in enumerate(paths):
            require(not path.is_symlink() and sha(path) == record['frames'][path.name], 'Changed frame: ' + str(path))
            validate_png(path, record['source'], view, FRAMES[index], SIZE, record['cycles_samples'])
            pixel_guard.pillow_png(path, SIZE)
            image_receipt = folder / 'image_receipts' / f'frame_{index:03d}.json'
            require(sha(image_receipt) == record['image_receipts'][f'frame_{index:03d}'], 'Changed image receipt')
            row = read_json(image_receipt)
            require(row['sha256'] == sha(path), 'Image/receipt mismatch')
            require(row['pixel_guard']['passed'] and row['pixel_guard']['policy'] == pixel_guard.POLICY, 'Missing native pixel guard authority')
        expected_stills = {view + '.png'} | ({'rear_blue.png'} if view == 'rear' else set())
        require(set(record['images']) == expected_stills, 'Missing/unexpected stills')
        for name, digest in record['images'].items():
            path = folder / name
            require(not path.is_symlink() and sha(path) == digest, 'Changed still')
            validate_png(path, record['source'], view, 240, STILL_SIZE, record['still_cycles_samples'])
            pixel_guard.pillow_png(path, STILL_SIZE)
        sources[view] = (folder, record, paths)
    intent = {'bank': str(bank), 'render_receipts': {view: sha(folder / 'render.json') for view, (folder, _, _) in sources.items()},
              'native_sha256': native, 'recipes': recipe_hashes(), 'runtime': runtime,
              'ffmpeg_sha256': FF_SHA256, 'ffprobe_sha256': PROBE_SHA256,
              'frame_numbers': list(FRAMES), 'fps': FPS, 'frames': FRAME_COUNT, 'duration_seconds': SECONDS}
    if out.exists():
        require(args.resume and not out.is_symlink(), 'Existing package requires --resume; preserve evidence')
        require(read_json(out / 'PACKAGE_INTENT.json') == intent, 'Package inputs/recipes changed')
    else:
        out.mkdir(parents=True)
        (out / '_package_pending').mkdir()
        (out / 'artifact_receipts').mkdir()
        write_new_json(out / 'PACKAGE_INTENT.json', intent)
    files, videos, stills, sheets = {}, {}, [], []

    def publish(path, pending=None, expected=None):
        receipt = out / 'artifact_receipts' / (path.name + '.json')
        if receipt.exists():
            row = read_json(receipt)
            require(row['intent_sha256'] == sha(out / 'PACKAGE_INTENT.json'), 'Artifact intent changed')
            if not path.exists():
                previous_pending = Path(row['pending'])
                require(previous_pending.parent == out / '_package_pending' and sha(previous_pending) == row['sha256'], 'Receipted pending artifact missing')
                previous_pending.rename(path)
            require(sha(path) == row['sha256'], 'Existing package artifact changed')
        else:
            require(not path.exists() and pending is not None, 'Unreceipted artifact preserved; never overwrite')
            row = {'sha256': sha(pending), 'pending': str(pending), 'intent_sha256': sha(out / 'PACKAGE_INTENT.json')}
            require(pending.stat().st_size < MAX_BYTES, 'Artifact exceeds 5 MB limit')
            write_new_json(receipt, row)
            pending.rename(path)
        if expected is not None:
            require(row['sha256'] == expected, 'Copied native still changed')
        files[path.name] = row['sha256']
        checkpoint(out / 'package_progress.json', {'files': files, 'complete_videos': list(videos), 'native_sha256': native})
        return row

    def existing(path):
        receipt = out / 'artifact_receipts' / (path.name + '.json')
        if receipt.exists():
            publish(path)
            return True
        require(not path.exists(), 'Unreceipted artifact preserved; never overwrite')
        return False

    def pending_for(name):
        return out / '_package_pending' / (uuid.uuid4().hex + '_' + name)

    for view, (folder, record, paths) in sources.items():
        for name, digest in record['images'].items():
            destination = out / name
            if not existing(destination):
                pending = pending_for(name)
                shutil.copyfile(folder / name, pending)
                publish(destination, pending, digest)
            require(sha(destination) == digest, 'Native still copy differs')
            stills.append(name)
        video = out / (view + '_walk.mp4')
        command = [str(FF), '-hide_banner', '-loglevel', 'error', '-nostdin', '-n', '-framerate', str(FPS),
                   '-start_number', '0', '-i', str(paths[0].parent / '%03d.png'), '-filter_threads', '1',
                   '-vf', 'scale=in_range=full:out_range=tv:out_color_matrix=bt709', *encode_options()]
        if not existing(video):
            pending = pending_for(video.name)
            run(command + [str(pending)])
            probe(pending, SIZE)
            publish(video, pending)
        info, errors = probe(video, SIZE), []
        width, height = SIZE
        sheet = None
        for index, decoded in enumerate(decode(video, SIZE)):
            pixel_guard.uint8_rgb(decoded)
            with Image.open(paths[index]) as im:
                require(im.size == SIZE, 'PNG decoded dimensions differ')
                reference = np.asarray(im.convert('RGB'), np.uint8)
                errors.append(frame_error(decoded, reference))
            if index % 20 == 0:
                sheet = Image.new('RGB', (width * 5, (height + 20) * 4), (42, 42, 42))
                draw = ImageDraw.Draw(sheet)
            cell = index % 20
            x, y = cell % 5 * width, cell // 5 * (height + 20)
            sheet.paste(Image.fromarray(decoded), (x, y))
            draw.text((x + 5, y + height + 2), f'Native {FRAMES[index]}; video {index}', fill='white')
            if index % 20 == 19:
                name = f'{view}_frames_{index // 20 + 1}.jpg'
                destination = out / name
                if not existing(destination):
                    pending = pending_for(name)
                    sheet.save(pending, quality=92, optimize=True)
                    publish(destination, pending)
                sheets.append(name)
                sheet.close()
        transport = validate_errors(errors, view)
        videos[view] = dict(transport, bytes=video.stat().st_size, frames=FRAME_COUNT, fps=FPS,
                            duration_seconds=SECONDS, dimensions=list(SIZE), encoded_command=command + [str(video)],
                            probe=info, source_png_hashes=record['frames'], source_render_receipt_sha256=sha(folder / 'render.json'),
                            all_frames_contact_sheeted=True)
        checkpoint(out / 'package_progress.json', {'files': files, 'complete_videos': list(videos), 'native_sha256': native})
        print('## R38 complete MP4 verified/all60 frames sheeted', view, flush=True)
    for view, (folder, record, _) in sources.items():
        require(sha(folder / 'render.json') == intent['render_receipts'][view], 'Render authority changed during package')
        verify_inputs(record)
    media = {'status': 'COMPLETE REQUESTED VIEW MP4 TRANSPORT; COMPLETE VISUAL REVIEW PENDING',
             'native_sha256': native, 'actor_source_sha256': next(iter(sources.values()))[1]['actor_source_sha256'],
             'native_inputs': {key: next(iter(sources.values()))[1][key] for key in
                               ('source', 'source_sha256', 'actor_source', 'actor_source_sha256', 'build_receipt', 'build_sha256', 'native_samples', 'native_samples_sha256', 'native_setup_receipt', 'native_setup_sha256', 'native_actor_phase_receipt', 'native_actor_phase_sha256', 'pattern_input', 'pattern_input_sha256', 'input_gate', 'input_gate_sha256', 'native_dispatch_freeze', 'native_dispatch_freeze_sha256')},
             'native_profile': next(iter(sources.values()))[1]['native_profile'],
             'native_topology': {'vertices': next(iter(sources.values()))[1]['native_vertices'], 'faces': next(iter(sources.values()))[1]['native_faces'], 'phases': next(iter(sources.values()))[1]['native_phases']},
             'fixed_native_triangles_sha256': next(iter(sources.values()))[1]['fixed_native_triangles_sha256'],
             'fixed_oriented_connectivity_sha256': next(iter(sources.values()))[1]['fixed_oriented_connectivity_sha256'],
             'fixed_native_triangle_count': next(iter(sources.values()))[1]['fixed_native_triangle_count'],
             'fixed_triangle_replay_coverage': {'integer_phases': 121, 'half_phases': 120},
             'pixel_guard_policy': pixel_guard.POLICY, 'source_and_decoded_frames_pixel_guarded': 60*len(views),
             'native_review_frames': next(iter(sources.values()))[1]['native_review_frames'], 'native_wrap_gap_m': next(iter(sources.values()))[1]['native_wrap_gap_m'],
             'synthetic_closure': False, 'views': list(views), 'files': files, 'videos': videos, 'stills': stills, 'sheets': sheets,
             'decoded_frames': 60*len(views), 'frame_numbers': list(FRAMES), 'fps': FPS, 'duration_seconds': SECONDS,
             'recipes': recipe_hashes(), 'package_runtime': runtime, 'ffmpeg_sha256': FF_SHA256, 'ffprobe_sha256': PROBE_SHA256,
             'scope': f'{len(views)} complete native replay walks, unchanged native-rendered stills and full-resolution JPG sheets covering all{60*len(views)} decoded frames. Adoption provenance is in individual render/image receipts. No GIF, ZIP, raster retouch or native saves.',
             'limits': 'H264 is lossy. Transport checks do not establish geometry/contact correctness, seamless looping, real-time playback or author acceptance. Actual loop seam remains reported above.'}
    final = out / 'MEDIA.json'
    if final.exists():
        require(read_json(final) == media, 'Prior MEDIA differs; preserve evidence')
    else:
        write_new_json(final, media)
    print('## R38 review MP4 package complete', out, flush=True)


if __name__ == '__main__':
    main()
