"""Stack the four verified R38 MP4s into a complete 2x2 MP4; decode every quadrant."""
import argparse
from pathlib import Path
import uuid
from media_common import (OWN, OUT, BANK_ROOT, VIEWS, FRAME_COUNT, SIZE, FPS, SECONDS, FF, FF_SHA256, PROBE_SHA256,
                          ACTOR_SHA256, sha, read_json, require, write_new_json, owned_out,
                          check_executables, check_package_runtime, recipe_hashes, verify_inputs, owned_root)
from video_io import run, probe, decode, encode_options, frame_error, validate_errors
import pixel_guard

LAYOUT = (('quarter', 0, 0), ('right_side', 1, 0), ('rear_quarter', 0, 1), ('rear', 1, 1))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=BANK_ROOT)
    parser.add_argument('--out', type=Path, default=OUT)
    args = parser.parse_args()
    root = owned_root(args.root)
    out = owned_out(args.out)
    check_executables()
    runtime = check_package_runtime()
    media_path = out / 'MEDIA.json'
    media, media_hash = read_json(media_path), sha(media_path)
    package_intent = read_json(out / 'PACKAGE_INTENT.json')
    require(Path(package_intent['bank']).resolve().parent == root, 'Overview names a bank outside the explicit fixed D: root')
    require(media['actor_source_sha256'] == ACTOR_SHA256 and media['decoded_frames'] == 240, 'Wrong/incomplete MEDIA authority')
    require(set(media['views']) == set(VIEWS) and set(media['videos']) == set(VIEWS), 'Incomplete media views')
    require(media['recipes'] == recipe_hashes() and media['package_runtime'] == runtime, 'Recipe/runtime authority changed')
    require(media['ffmpeg_sha256'] == FF_SHA256 and media['ffprobe_sha256'] == PROBE_SHA256, 'Codec executable authority changed')
    require(media['pixel_guard_policy'] == pixel_guard.POLICY and media['source_and_decoded_frames_pixel_guarded'] == 240, 'Component pixel refusal authority changed')
    verify_inputs(media['native_inputs'])
    components = {}
    for view, column, row in LAYOUT:
        path = out / (view + '_walk.mp4')
        record = media['videos'][view]
        require(not path.is_symlink() and sha(path) == media['files'][path.name], 'Component changed')
        require(record['frames'] == record['decoded_frames'] == FRAME_COUNT and record['fps'] == FPS
                and record['duration_seconds'] == SECONDS and record['dimensions'] == list(SIZE), 'Incomplete component timing/dimensions')
        require(record['all_frames_decoded'] and record['all_frames_contact_sheeted'], 'Component has incomplete decode/inspection sheets')
        components[view] = {'path': str(path), 'sha256': sha(path), 'bytes': path.stat().st_size,
                            'column': column, 'row': row, 'probe': probe(path, SIZE)}
    video, receipt_path = out / 'all_angles_walk.mp4', out / 'OVERVIEW.json'
    width, height = SIZE
    dimensions = width * 2, height * 2
    if receipt_path.exists():
        receipt = read_json(receipt_path)
        require(receipt['source_media_sha256'] == media_hash and receipt['recipes'] == recipe_hashes(), 'Existing overview authority changed')
        if not video.exists():
            pending = Path(receipt['pending'])
            require(pending.parent == out / '_package_pending' and sha(pending) == receipt['output']['sha256'], 'Missing receipted overview')
            pending.rename(video)
        require(sha(video) == receipt['output']['sha256'], 'Existing overview changed')
        probe(video, dimensions)
        print('## R38 complete verified overview reused', video, flush=True)
        return
    require(not video.exists(), 'Unreceipted overview preserved; never overwrite')
    pending = out / '_package_pending' / (uuid.uuid4().hex + '_all_angles_walk.mp4')
    graph = ('[0:v][1:v]hstack=inputs=2[top];[2:v][3:v]hstack=inputs=2[bottom];'
             '[top][bottom]vstack=inputs=2,setsar=1[overview]')
    command = [str(FF), '-hide_banner', '-loglevel', 'error', '-nostdin', '-n', '-filter_complex_threads', '1']
    for view, _, _ in LAYOUT:
        command.extend(['-threads', '2', '-i', components[view]['path']])
    command.extend(['-filter_complex', graph, '-map', '[overview]', '-fps_mode', 'passthrough',
                    *encode_options(), str(pending)])
    run(command)
    info, comparison = probe(pending, dimensions), {}
    # Two streamed decoders at a time; no bank-sized RGBA/RGB allocations.
    for view, column, row in LAYOUT:
        errors = []
        overview_frames = decode(pending, dimensions)
        component_frames = decode(components[view]['path'], SIZE)
        try:
            for overview, component in zip(overview_frames, component_frames, strict=True):
                block = overview[row * height:(row + 1) * height, column * width:(column + 1) * width]
                pixel_guard.uint8_rgb(block)
                pixel_guard.uint8_rgb(component)
                errors.append(frame_error(block, component))
        finally:
            overview_frames.close()
            component_frames.close()
        comparison[view] = dict(validate_errors(errors, view), all_frames_compared=True)
    require(sha(media_path) == media_hash, 'MEDIA changed during overview composition')
    for record in components.values():
        require(sha(record['path']) == record['sha256'], 'Component changed during composition')
    verify_inputs(media['native_inputs'])
    receipt = {'status': 'COMPLETE OVERVIEW TRANSPORT; VISUAL REVIEW PENDING',
               'source_media': str(media_path), 'source_media_sha256': media_hash, 'native_sha256': media['native_sha256'],
               'actor_source_sha256': ACTOR_SHA256, 'components': components,
               'layout': [{'view': view, 'column': column, 'row': row} for view, column, row in LAYOUT],
               'recipes': recipe_hashes(), 'package_runtime': runtime, 'ffmpeg_sha256': FF_SHA256, 'ffprobe_sha256': PROBE_SHA256,
               'encode_command': command, 'pending': str(pending), 'all_frames_decoded': True,
               'component_comparison': comparison, 'native_wrap_gap_m': media['native_wrap_gap_m'], 'synthetic_closure': False,
               'output': {'path': str(video), 'sha256': sha(pending), 'bytes': pending.stat().st_size,
                          'dimensions': list(dimensions), 'frames': FRAME_COUNT, 'fps': FPS,
                          'duration_seconds': SECONDS, 'probe': info},
               'pixel_guard_policy': pixel_guard.POLICY, 'overview_quadrant_frames_pixel_guarded': 240,
               'scope': 'Four complete verified MP4s stacked without resizing/cropping/labels. All60 overview frames decoded; all240 quadrant frames compared with bounded H264 loss.',
               'limits': 'Transport verification is separate from full visual inspection, native preservation, cloth contact, loop closure, real-time playback and author acceptance.'}
    write_new_json(receipt_path, receipt)
    pending.rename(video)
    print('## R38 complete 2x2 walk MP4 verified', video, flush=True)


if __name__ == '__main__':
    main()
