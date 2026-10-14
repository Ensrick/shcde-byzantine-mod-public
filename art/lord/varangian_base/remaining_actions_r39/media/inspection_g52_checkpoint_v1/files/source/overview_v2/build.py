"""Labeled exact-time three-angle overview from existing actual source clips."""
from pathlib import Path
import json
import argparse
import subprocess
import sys
import threading
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OWN = Path(__file__).resolve().parent
sys.path.insert(0, str(OWN.parent))
from common import FF, PROBE, sha, read, write_new, require, verify_bank
from package import run
import pixel_guard

parser = argparse.ArgumentParser(); parser.add_argument('--bank', required=True); parser.add_argument('--id', required=True); parser.add_argument('--label', required=True); args = parser.parse_args()
require(args.id.replace('_', '').isalnum(), 'Unsafe overview identifier')
bank, spec, freeze = verify_bank(args.bank)
frame_count = len(spec['frames'])
phases = list(dict.fromkeys(float(row['scene_frame']) for row in spec['frames']))
phase_index = {phase: index for index, phase in enumerate(phases)}
package = bank / 'review/MEDIA.json'
data = read(package)
order = ['front_quarter', 'rear_quarter', 'right_side']
require(data['source'] == spec['scene'] and data['fps'] == 30 and abs(data['duration_seconds'] - spec['duration_seconds']) < 1e-9,
        'Wrong complete source/time package')
require(data['cape_status'] == spec['cape_status'] and len(data['frames']) == frame_count,
        'Overview must retain original source/cape/timing status')
clips = [Path(data['views'][name]['video']) for name in order]
for name, clip in zip(order, clips):
    require(sha(clip) == data['views'][name]['sha256'] and data['views'][name]['decoded_frames'] == frame_count,
            'Original complete source clip drift')
out = bank / ('review/overview_' + args.id)
out.mkdir(parents=True, exist_ok=False)
width, height, label_height = 1440, 624, 48
font_path = Path('C:/Windows/Fonts/arial.ttf')
require(font_path.is_file(), 'Label font missing')
labels = Image.new('RGB', (width, label_height), (36, 36, 36))
draw = ImageDraw.Draw(labels)
font = ImageFont.truetype(str(font_path), 19)
for index, label in enumerate(['Front quarter', 'Rear quarter', 'Right side']):
    draw.text((index * 480 + 12, 11), args.label + ': ' + label, font=font, fill=(235, 235, 235))
label_path = out / 'LABELS.png'
labels.save(label_path)
labels.close()
video = out / (args.id + '_Three_Angles.mp4')
command = [str(FF), '-hide_banner', '-loglevel', 'error', '-nostdin', '-n']
for clip in clips:
    command += ['-i', str(clip)]
command += ['-loop', '1', '-framerate', '30', '-i', str(label_path),
            '-filter_complex_threads', '1', '-filter_complex',
            '[0:v][1:v][2:v]hstack=inputs=3:shortest=1[angles];[3:v]format=yuv420p[labels];[labels][angles]vstack=inputs=2:shortest=1[review]',
            '-map', '[review]', '-r', '30', '-frames:v', str(frame_count), '-an', '-c:v', 'libx264', '-threads', '2',
            '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-color_range', 'tv',
            '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', str(video)]
run(command)
info = json.loads(run([str(PROBE), '-v', 'error', '-select_streams', 'v:0', '-count_frames',
                       '-show_streams', '-show_format', '-of', 'json', str(video)]).stdout)
stream = info['streams'][0]
require(len(info['streams']) == 1 and stream['codec_name'] == 'h264' and stream['pix_fmt'] == 'yuv420p' and
        (stream['width'], stream['height']) == (width, height) and stream['r_frame_rate'] == stream['avg_frame_rate'] == '30/1' and
        int(stream['nb_read_frames']) == frame_count and abs(float(info['format']['duration']) - spec['duration_seconds']) < .0015 and
        stream['color_range'] == 'tv' and stream['color_space'] == 'bt709' and video.stat().st_size < 5_000_000,
        'Overview format/time/count/color contract refused')
decode_command = [str(FF), '-hide_banner', '-loglevel', 'error', '-nostdin', '-threads', '2', '-i', str(video),
                  '-filter_threads', '1', '-vf', 'scale=in_color_matrix=bt709:in_range=tv:out_range=full',
                  '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1']
decoder = subprocess.Popen(decode_command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           creationflags=subprocess.CREATE_NO_WINDOW)
watchdog = threading.Timer(180, decoder.kill)
watchdog.daemon = True
watchdog.start()
errors = {name: [] for name in order}
sheets = []
source_pngs = {}
try:
    for index in range(frame_count):
        raw = decoder.stdout.read(width * height * 3)
        require(len(raw) == width * height * 3, 'Overview decoded frame missing')
        pixels = np.frombuffer(raw, np.uint8).reshape(height, width, 3)
        for column, name in enumerate(order):
            source_index = phase_index[float(spec['frames'][index]['scene_frame'])]
            source = bank / name / 'frames' / f'{source_index:04d}.png'
            native = read(bank / name / 'receipts' / f'{source_index:04d}.json')
            require(sha(source) == native['sha256'] and native['contract']['scene_frame'] == spec['frames'][index]['scene_frame'],
                    'Original PNG/clock receipt drift')
            source_pngs[str(source)] = native['sha256']
            panel = pixels[label_height:, column * 480:(column + 1) * 480]
            pixel_guard.uint8_rgb(panel)
            with Image.open(source) as original:
                reference = np.asarray(original.convert('RGB'), np.uint8)
            errors[name].append(float(np.abs(panel.astype(np.int16) - reference.astype(np.int16)).mean()))
        if index % 20 == 0:
            sheet = Image.new('RGB', (3600, 1360), (42, 42, 42))
            sheet_draw = ImageDraw.Draw(sheet)
        x, y = (index % 20) % 5 * 720, (index % 20) // 5 * 340
        thumbnail = Image.fromarray(pixels).resize((720, 312), Image.Resampling.LANCZOS)
        sheet.paste(thumbnail, (x, y))
        thumbnail.close()
        sheet_draw.text((x + 3, y + 315), f'Output{index}; source{spec["frames"][index]["scene_frame"]}; original30fps', fill='white')
        if index % 20 == 19 or index == frame_count - 1:
            path = out / f'frames_{index // 20 + 1:03d}.jpg'
            sheet.save(path, quality=92, optimize=True)
            sheet.close()
            sheets.append(str(path))
    require(not decoder.stdout.read(1), 'Unexpected extra overview frames')
    require(decoder.wait(timeout=30) == 0, 'Overview decode failed: ' + decoder.stderr.read().decode(errors='replace'))
finally:
    watchdog.cancel()
    if decoder.poll() is None:
        decoder.kill()
        decoder.wait(timeout=30)
    decoder.stdout.close()
    decoder.stderr.close()
for name, values in errors.items():
    require(len(values) == frame_count and max(values) < 5 and float(np.mean(values)) < 3,
            'Overview panel/source pixel deviation refused: ' + name)
verify_bank(args.bank)
require(all(sha(clip) == data['views'][name]['sha256'] for name, clip in zip(order, clips)), 'Source clip changed')
write_new(out / 'OVERVIEW.json', {'status': 'COMPLETE LABELED THREE-ANGLE TRANSPORT; PIXEL/ARTIST REVIEW PENDING',
                                'video': str(video), 'video_sha256': sha(video), 'bytes': video.stat().st_size,
                                'probe': info, 'decoded_frames': frame_count, 'fps': 30, 'seconds': spec['duration_seconds'],
                                'source_media_receipt_sha256': sha(package), 'recipe_sha256': sha(Path(__file__)),
                                'source_clips_sha256': {str(clip): data['views'][name]['sha256'] for name, clip in zip(order, clips)},
                                'actual_original_pngs': source_pngs, 'unique_source_pngs': len(source_pngs), 'decoded_panel_comparisons': frame_count * 3, 'exact_phase_order': spec['frames'], 'panel_frame_mean_abs_rgb_errors': errors,
                                'every_decoded_frame_sheeted': True, 'sheets': sheets,
                                'label_only_source_pixels_not_overwritten': True,
                                'no_motion_speed_or_timing_edit': True, 'native_blender_launches': 0,
                                'source_scene_writes': 0, 'native_solves': 0,
                                'limits': spec['limitations']})
print('R39 actual three-angle overview ready', video, str(frame_count) + ' decoded frames /' + str(len(source_pngs)) + ' unique original PNGs /' + str(frame_count * 3) + ' panel comparisons', flush=True)
