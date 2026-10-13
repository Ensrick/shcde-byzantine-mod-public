"""Compose verified R35 MP4s; inspect all sixty output frames against components.

Creates only a new overview MP4 and a separate receipt. Existing components,
MEDIA.json, native sources and frames are never changed. No Blender or UI use.
"""
from pathlib import Path
import hashlib
import json
import subprocess
import numpy as np
from media_common import (OWN, OUT, VIEWS, FRAMES, FRAME_COUNT, SIZE, FPS, SECONDS,
                          ACTOR_SHA256, FF, PROBE, FF_SHA256, PROBE_SHA256,
                          sha, read_json, check_executables)


def run(command, timeout=120):
    return subprocess.run(command, check=True, capture_output=True, timeout=timeout)


def probe(path, dimensions):
    record = json.loads(run([
        str(PROBE), '-v', 'error', '-select_streams', 'v:0', '-count_frames',
        '-show_streams', '-show_format', '-of', 'json', str(path)], 60).stdout)
    stream = record['streams'][0]
    assert len(record['streams']) == 1 and stream['codec_name'] == 'h264'
    assert stream['pix_fmt'] == 'yuv420p'
    assert (stream['width'], stream['height']) == dimensions
    assert stream['r_frame_rate'] == stream['avg_frame_rate'] == f'{FPS}/1'
    assert int(stream['nb_read_frames']) == FRAME_COUNT
    assert abs(float(record['format']['duration']) - SECONDS) < .001
    assert stream['color_range'] == 'tv' and stream['color_space'] == 'bt709'
    return record


def decode(path, dimensions):
    command = [str(FF), '-hide_banner', '-loglevel', 'error', '-nostdin', '-i', str(path),
               '-vf', 'scale=in_color_matrix=bt709:in_range=tv:out_range=full',
               '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1']
    raw = run(command).stdout
    width, height = dimensions
    assert len(raw) == FRAME_COUNT * width * height * 3
    return np.frombuffer(raw, np.uint8).reshape(FRAME_COUNT, height, width, 3), command


check_executables()
media_path = OUT / 'MEDIA.json'
media_hash = sha(media_path)
media = read_json(media_path)
assert media['actor_source_sha256'] == ACTOR_SHA256
assert set(media['views']) == set(VIEWS) and media['decoded_frames'] == 240
assert set(media['videos']) == set(VIEWS)
assert media['ffmpeg_sha256'] == FF_SHA256 and media['ffprobe_sha256'] == PROBE_SHA256
assert media['common_recipe_sha256'] == sha(OWN / 'media_common.py')

# The original four component hashes in MEDIA.json are the only media inputs.
layout = (
    ('quarter', 0, 0),
    ('right_side', 1, 0),
    ('rear_quarter', 0, 1),
    ('rear', 1, 1),
)
components = {}
for view, column, row in layout:
    name = view + '_walk.mp4'
    path = OUT / name
    video = media['videos'][view]
    assert path.is_file() and not path.is_symlink()
    assert sha(path) == media['files'][name], ('Component changed', name)
    assert video['frames'] == video['decoded_frames'] == FRAME_COUNT
    assert video['fps'] == FPS and video['duration_seconds'] == SECONDS
    assert video['dimensions'] == list(SIZE)
    assert video['all_frames_decoded'] and video['all_frames_contact_sheeted']
    components[view] = {
        'path': str(path), 'sha256': sha(path), 'bytes': path.stat().st_size,
        'column': column, 'row': row, 'probe': probe(path, SIZE),
    }

video = OUT / 'all_angles_walk.mp4'
receipt_path = OUT / 'OVERVIEW.json'
assert not video.exists() and not receipt_path.exists(), 'Preserve prior overview/failure evidence'
width, height = SIZE
overview_size = (width * 2, height * 2)
graph = ('[0:v][1:v]hstack=inputs=2[top];'
         '[2:v][3:v]hstack=inputs=2[bottom];'
         '[top][bottom]vstack=inputs=2,setsar=1[overview]')
command = [str(FF), '-hide_banner', '-loglevel', 'error', '-nostdin', '-n']
for view, _, _ in layout:
    command.extend(['-i', components[view]['path']])
command.extend([
    '-filter_complex', graph, '-map', '[overview]', '-frames:v', str(FRAME_COUNT), '-an',
    '-fps_mode', 'passthrough', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
    '-pix_fmt', 'yuv420p', '-color_range', 'tv', '-colorspace', 'bt709',
    '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', str(video)])
instruction = {
    'layout': [{'view': view, 'column': column, 'row': row} for view, column, row in layout],
    'component_dimensions': list(SIZE), 'output_dimensions': list(overview_size),
    'frame_numbers': list(FRAMES), 'fps': FPS, 'frames': FRAME_COUNT, 'duration_seconds': SECONDS,
    'encode_command': command,
    'no_changes': 'No resizing, cropping, labels, actor edits, frame interpolation, or component overwrite.',
}
instruction_sha = hashlib.sha256(json.dumps(instruction, sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest()
run(command)
info = probe(video, overview_size)
overview, overview_decode = decode(video, overview_size)
assert overview.shape == (60, 1152, 960, 3)
comparison = {}
for view, column, row in layout:
    component, component_decode = decode(components[view]['path'], SIZE)
    block = overview[:, row * height:(row + 1) * height, column * width:(column + 1) * width, :]
    assert block.shape == component.shape
    errors = [float(np.abs(block[index].astype(np.int16) - component[index].astype(np.int16)).mean())
              for index in range(FRAME_COUNT)]
    assert max(errors) < 5 and float(np.mean(errors)) < 3, ('Overview transport deviation', view, errors)
    comparison[view] = {
        'all_frames_compared': True, 'decoded_frames': FRAME_COUNT,
        'mean_abs_rgb_error': float(np.mean(errors)), 'max_frame_mean_abs_rgb_error': max(errors),
        'frame_mean_abs_rgb_errors': errors, 'component_decode_command': component_decode,
    }
    del block, component

# Confirm none of the verified components/authority manifest changed while used.
assert sha(media_path) == media_hash, 'MEDIA authority changed during composition'
for record in components.values():
    assert sha(record['path']) == record['sha256'], 'Component bytes changed during composition'
receipt = {
    'status': 'VERIFIED OVERVIEW TRANSPORT; VISUAL REVIEW PENDING',
    'source_media': str(media_path), 'source_media_sha256': media_hash,
    'native_sha256': media['native_sha256'], 'actor_source_sha256': ACTOR_SHA256,
    'components': components, 'instruction': instruction, 'instruction_sha256': instruction_sha,
    'recipe_sha256': sha(OWN / 'compose_overview.py'), 'common_recipe_sha256': sha(OWN / 'media_common.py'),
    'ffmpeg_sha256': FF_SHA256, 'ffprobe_sha256': PROBE_SHA256,
    'output': {'path': str(video), 'sha256': sha(video), 'bytes': video.stat().st_size,
               'dimensions': list(overview_size), 'frames': FRAME_COUNT, 'fps': FPS,
               'duration_seconds': SECONDS, 'probe': info},
    'overview_decode_command': overview_decode, 'all_frames_decoded': True,
    'component_comparison': comparison,
    'scope': 'Four verified current MEDIA MP4s stacked without resize/crop/labels. All60 overview frames decoded; all240 component quadrants compared with bounded additional H264 loss. Originals/MEDIA/native assets preserved.',
    'limits': 'Lossy transport verification is not native geometry, cloth collision, real-time playback or author acceptance. Separate overview visual review remains pending.',
    'pruning': 'Separate overview/receipt are not added to original MEDIA or used as a substitute for existing four-view visual-review pruning gates.'}
receipt_path.write_text(json.dumps(receipt, indent=2), encoding='utf-8')
print('## R35 overview verified', video, video.stat().st_size, 'bytes; 60frames all4components compared', flush=True)
