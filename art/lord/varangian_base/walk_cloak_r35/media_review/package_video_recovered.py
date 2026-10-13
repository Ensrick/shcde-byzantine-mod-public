"""Verify all source frames, encode MP4s, decode every frame and retain review sheets."""
from pathlib import Path
import argparse
import json
import shutil
import subprocess
import numpy as np
from PIL import Image, ImageDraw
from media_common import (OWN, ROOT, OUT, VIEWS, FRAMES, FRAME_COUNT, SIZE,
                          STILL_SIZE, FPS, SECONDS, FF, PROBE, FF_SHA256, PROBE_SHA256,
                          sha, read_json, frame_names, validate_manifest,
                          ensure_owned_frame_folder, check_executables)

parser = argparse.ArgumentParser()
parser.add_argument('--root', type=Path, default=ROOT)
parser.add_argument('--out', type=Path, default=OUT)
args = parser.parse_args()
root = args.root.resolve()
out = args.out.resolve()
assert root == ROOT.resolve() and out == OUT.resolve(), 'Only declared R35 review destinations'
check_executables()
assert not out.exists(), 'Do not overwrite a prior package; preserve failure evidence'

# Validate every view and every exact frame before creating package artifacts.
inputs = {}
native = None
for view in VIEWS:
    folder = root / ('review__' + view)
    record = read_json(folder / 'render.json')
    validate_manifest(record, view)
    source = Path(record['source']).resolve()
    assert source.is_relative_to(root) and sha(source) == record['source_sha256']
    assert sha(record['build_receipt']) == record['build_sha256']
    if native is None:
        native = record['source_sha256']
    assert native == record['source_sha256'], 'Mixed native candidates across views'
    assert record['dependencies'] == read_json(OWN / 'DEPENDENCIES.json')
    assert record['render_recipe_sha256'] == sha(OWN / 'render_recovered.py')
    assert record['common_recipe_sha256'] == sha(OWN / 'media_common.py')
    frame_folder = ensure_owned_frame_folder(root, folder / record['frame_folder'], view)
    paths = [frame_folder / name for name in frame_names()]
    assert {p.name for p in frame_folder.iterdir()} == set(frame_names()), 'Unexpected frame artifact'
    for p in paths:
        assert not p.is_symlink() and p.is_file() and sha(p) == record['frames'][p.name]
        with Image.open(p) as im:
            assert im.size == SIZE
    expected_images = {view + '.png'} | ({'rear_blue.png'} if view == 'rear' else set())
    assert set(record['images']) == expected_images
    for name, digest in record['images'].items():
        assert Path(name).name == name and sha(folder / name) == digest
        with Image.open(folder / name) as im:
            assert im.size == STILL_SIZE
    inputs[view] = (folder, record, paths)

out.mkdir(parents=True)
files = {}
videos = {}
stills = []
sheets = []
for view, (folder, record, paths) in inputs.items():
    frames = []
    for p in paths:
        with Image.open(p) as im:
            frames.append(np.array(im.convert('RGB'), dtype=np.uint8))
    for name in record['images']:
        shutil.copyfile(folder / name, out / name)
        files[name] = sha(out / name)
        stills.append(name)
    video = out / (view + '_walk.mp4')
    command = [str(FF), '-hide_banner', '-loglevel', 'error', '-nostdin', '-n',
               '-framerate', str(FPS), '-start_number', '0', '-i', str(paths[0].parent / '%03d.png'),
               '-frames:v', str(FRAME_COUNT), '-an',
               '-vf', 'scale=in_range=full:out_range=tv:out_color_matrix=bt709',
               '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
               '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709',
               '-color_trc', 'bt709', '-movflags', '+faststart', str(video)]
    subprocess.run(command, check=True, capture_output=True, timeout=120)
    info = json.loads(subprocess.check_output([
        str(PROBE), '-v', 'error', '-select_streams', 'v:0', '-count_frames',
        '-show_streams', '-show_format', '-of', 'json', str(video)], timeout=60))
    stream = info['streams'][0]
    assert len(info['streams']) == 1 and stream['codec_name'] == 'h264'
    assert stream['pix_fmt'] == 'yuv420p' and (stream['width'], stream['height']) == SIZE
    assert stream['r_frame_rate'] == stream['avg_frame_rate'] == f'{FPS}/1'
    assert int(stream['nb_read_frames']) == FRAME_COUNT
    assert abs(float(info['format']['duration']) - SECONDS) < .001
    assert stream['color_range'] == 'tv' and stream['color_space'] == 'bt709'
    raw = subprocess.check_output([
        str(FF), '-hide_banner', '-loglevel', 'error', '-nostdin', '-i', str(video),
        '-vf', 'scale=in_color_matrix=bt709:in_range=tv:out_range=full',
        '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1'], timeout=60)
    width, height = SIZE
    assert len(raw) == FRAME_COUNT * width * height * 3
    decoded = np.frombuffer(raw, np.uint8).reshape(FRAME_COUNT, height, width, 3)
    errors = [float(np.abs(decoded[index].astype(np.int16) - frame.astype(np.int16)).mean())
              for index, frame in enumerate(frames)]
    assert max(errors) < 5 and float(np.mean(errors)) < 3, ('Video transport deviation', view, errors)
    for page in range(FRAME_COUNT // 20):
        sheet = Image.new('RGB', (width * 5, (height + 20) * 4), (42, 42, 42))
        draw = ImageDraw.Draw(sheet)
        for cell in range(20):
            index = page * 20 + cell
            x = cell % 5 * width
            y = cell // 5 * (height + 20)
            sheet.paste(Image.fromarray(decoded[index]), (x, y))
            draw.text((x + 5, y + height + 2), f'Native {FRAMES[index]}; video {index}', fill='white')
        name = f'{view}_frames_{page + 1}.jpg'
        sheet.save(out / name, quality=92)
        files[name] = sha(out / name)
        sheets.append(name)
    files[video.name] = sha(video)
    videos[view] = {
        'bytes': video.stat().st_size, 'frames': FRAME_COUNT, 'duration_seconds': SECONDS,
        'fps': FPS, 'dimensions': list(SIZE), 'encoded_command': command,
        'mean_abs_rgb_error': float(np.mean(errors)), 'max_frame_mean_abs_rgb_error': max(errors),
        'frame_mean_abs_rgb_errors': errors, 'native_png_bytes': sum(p.stat().st_size for p in paths),
        'source_png_hashes': record['frames'], 'source_render_receipt_sha256': sha(folder / 'render.json'),
        'all_frames_decoded': True, 'all_frames_contact_sheeted': True,
        'decoded_frames': FRAME_COUNT, 'probe': info}
    print('## R35 verified complete MP4', view, video.stat().st_size, flush=True)
manifest = {
    'native_sha256': native, 'actor_source_sha256': inputs['quarter'][1]['actor_source_sha256'],
    'files': files, 'videos': videos, 'stills': stills, 'sheets': sheets,
    'views': list(VIEWS), 'decoded_frames': len(VIEWS) * FRAME_COUNT, 'cloth_simulation_frames': list(range(120, 240, 2)),
    'simulation_to_display_offset': 120, 'loop_seam_unfinished_m': inputs['quarter'][1]['loop_seam_unfinished_m'],
    'ffmpeg_sha256': FF_SHA256, 'ffprobe_sha256': PROBE_SHA256,
    'package_recipe_sha256': sha(OWN / 'package_video_recovered.py'),
    'common_recipe_sha256': sha(OWN / 'media_common.py'),
    'scope': 'Four complete recovered native120..240 cloth walks mapped to original actor240..360;28.3cm loop seam unfinished. All240 frames decoded/contact-sheeted, five native-rendered stills including blue cloak. No GIF, native mutation or cosmetic pixel editing. H264 is lossy; native preservation audited separately.',
    'intermediate_cleanup': 'Only after complete visual review and prevalidated owned PNG hashes.'}
(out / 'MEDIA.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
print('## R35 complete review package', out, flush=True)
