"""Compact native-timed MP4 and every-decoded-frame JPG sheets; streamed transport."""
import argparse
from pathlib import Path
import subprocess
import threading
import json
import sys
import uuid
import numpy as np
from PIL import Image, ImageDraw
from common_eevee import (FF, PROBE, SIZE, MAX_BYTES, sha, read, write_new, require, verify_bank, unique_phases)
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'media'))
import pixel_guard


def run(command):
    try:
        return subprocess.run(command, check=True, capture_output=True, timeout=180)
    except subprocess.CalledProcessError as failure:
        raise RuntimeError('FFmpeg command failed: ' + str(command) + '\n' +
                           failure.stderr.decode(errors='replace')) from failure


def concat_lines(source, fps):
    require("'" not in str(source) and '\n' not in str(source), 'Unsafe ffmpeg concat source')
    return ["file '" + Path(source).as_posix() + "'", 'option framerate ' + str(fps),
            'duration ' + format(1 / fps, '.17g')]


def probe(path, spec):
    require(path.stat().st_size < MAX_BYTES, 'MP4 exceeds5MB review limit')
    data = json.loads(run([str(PROBE), '-v', 'error', '-select_streams', 'v:0', '-count_frames',
                           '-show_streams', '-show_format', '-of', 'json', str(path)]).stdout)
    require(len(data['streams']) == 1, 'Unexpected stream count')
    st = data['streams'][0]
    require(st['codec_name'] == 'h264' and st['pix_fmt'] == 'yuv420p', 'Wrong MP4 format')
    require((st['width'], st['height']) == SIZE, 'Wrong video dimensions')
    require(st['r_frame_rate'] == st['avg_frame_rate'] == str(spec['fps']) + '/1', 'Wrong video speed')
    require(int(st['nb_read_frames']) == len(spec['frames']), 'Incomplete/extra encodedframes')
    require(abs(float(data['format']['duration']) - spec['duration_seconds']) < .0015, 'Wrong video duration')
    require(st['color_range'] == 'tv' and st['color_space'] == 'bt709', 'Wrong color transport')
    return data


def decode(path, count):
    command = [str(FF), '-hide_banner', '-loglevel', 'error', '-nostdin', '-threads', '2', '-i', str(path),
               '-filter_threads', '1', '-vf', 'scale=in_color_matrix=bt709:in_range=tv:out_range=full',
               '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1']
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    watchdog = threading.Timer(180, process.kill); watchdog.daemon = True; watchdog.start()
    try:
        for index in range(count):
            raw = process.stdout.read(SIZE[0] * SIZE[1] * 3)
            require(len(raw) == SIZE[0] * SIZE[1] * 3, 'Incomplete decoded frame ' + str(index))
            yield np.frombuffer(raw, np.uint8).reshape(SIZE[1], SIZE[0], 3)
        require(not process.stdout.read(1), 'Unexpected extra decoded frame')
        require(process.wait(timeout=30) == 0, 'Video decode failure: ' + process.stderr.read().decode(errors='replace'))
    finally:
        watchdog.cancel()
        if process.poll() is None:
            process.kill(); process.wait(timeout=30)
        process.stdout.close(); process.stderr.close()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--bank', required=True)
    p.add_argument('--resume', action='store_true')
    a = p.parse_args()
    bank, spec, freeze = verify_bank(a.bank)
    launch = read(bank.parent/(bank.name+'_dispatch')/'COMPLETED.json')
    require(launch['status']=='PASS COMPLETE NEW GUARDED EEVEE OVERHEAD PNG BANK; MOVIES/VISUAL REVIEW PENDING' and
            launch['caller_exit_code']==launch['exit_code']==0 and launch['freeze_sha256']==sha(bank/'FREEZE.json'),
            'Completed clean owned native capture required before packaging')
    render = read(bank / 'RENDER.json')
    require(render['spec_sha256'] == sha(bank / 'SPEC.json') and render['intent_sha256'] == sha(bank / 'INTENT.json'), 'Render binding drift')
    phases = unique_phases(spec)
    require(render['unique_phases'] == phases and set(render['views']) == set(spec['views']), 'Incomplete capture bank')
    require(render['expected_unique_phases_per_view'] == len(phases) and render['expected_output_frames_per_view'] == len(spec['frames']), 'Wrong capture counts')
    outputs = bank / 'review'
    if outputs.exists():
        require(a.resume, 'Prior media preserved; explicit resume required')
    else:
        outputs.mkdir()
    intention = {'render_receipt_sha256': sha(bank / 'RENDER.json'), 'spec_sha256': sha(bank / 'SPEC.json'),
                 'package_recipe_sha256': sha(Path(__file__)), 'python': sys.version,
                 'python_executable_sha256': sha(sys.executable), 'numpy_version': np.__version__,
                 'pillow_version': Image.__version__, 'fps': spec['fps'], 'frames': len(spec['frames'])}
    if (outputs / 'INTENT.json').exists():
        require(read(outputs / 'INTENT.json') == intention, 'Package recipe/runtime drift')
    else:
        write_new(outputs / 'INTENT.json', intention)
    artifacts, results = {}, {}

    def publish(path, pending=None):
        require(path.resolve().is_relative_to(outputs.resolve()), 'Artifact outside owned review outputs')
        if pending:
            require(pending.resolve().is_relative_to(outputs.resolve()), 'Pending artifact outside owned outputs')
        receipt_path = path.with_name(path.name + '.json')
        if receipt_path.exists():
            row = read(receipt_path)
            require(row['intent_sha256'] == sha(outputs / 'INTENT.json'), 'Artifact authority drift')
            require(path.exists() and sha(path) == row['sha256'], 'Completed artifact drift')
        else:
            require(not path.exists() and pending, 'Unreceipted artifact retained')
            require(pending.stat().st_size < MAX_BYTES, 'Review artifact exceeds5MB')
            row = {'sha256': sha(pending), 'intent_sha256': sha(outputs / 'INTENT.json'), 'pending': str(pending)}
            write_new(receipt_path, row); pending.rename(path)
        artifacts[str(path.relative_to(outputs))] = row['sha256']

    for view in spec['views']:
        capture = render['views'][view]
        require(set(capture) == {str(phase) for phase in phases}, 'Missing captured phase')
        for index, phase in enumerate(phases):
            row = capture[str(phase)]
            image = Path(row['path']); receipt = bank / view / 'receipts' / f'{index:04d}.json'
            require(sha(image) == row['sha256'] and sha(receipt) == row['receipt_sha256'], 'Changed original image/receipt')
            from common_eevee import validate_png
            validate_png(image, spec, view, phase); pixel_guard.pillow_png(image, SIZE)
            native = read(receipt)
            require(native['sha256'] == row['sha256'] and native['pixel_guard']['passed'], 'Native pixels not guarded')
        folder = outputs / view; folder.mkdir(exist_ok=True)
        order = folder / 'TIMING.txt'
        lines = []
        for frame in spec['frames']:
            source = Path(capture[str(float(frame['scene_frame']))]['path'])
            lines.extend(concat_lines(source, spec['fps']))
        text = '\n'.join(lines) + '\n'
        if order.exists():
            require(order.read_text(encoding='utf-8') == text, 'Prior order mapping differs')
        else:
            order.write_text(text, encoding='utf-8')
        video = folder / (spec['id'] + '_' + view + '.mp4')
        if not video.exists():
            pending = folder / (uuid.uuid4().hex + '.mp4')
            command = [str(FF), '-hide_banner', '-loglevel', 'error', '-nostdin', '-n', '-f', 'concat',
                       '-safe', '0', '-i', str(order), '-filter_threads', '1',
                       '-vf', 'scale=in_range=full:out_range=tv:out_color_matrix=bt709',
                       '-r', str(spec['fps']), '-frames:v', str(len(spec['frames'])), '-an',
                       '-c:v', 'libx264', '-threads', '2', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
                       '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709',
                       '-color_trc', 'bt709', '-movflags', '+faststart', str(pending)]
            run(command); probe(pending, spec); publish(video, pending)
        else:
            publish(video)
        info = probe(video, spec)
        errors, sheets = [], []
        sheet, draw = None, None
        thumb_size = (320, 384)
        for index, decoded in enumerate(decode(video, len(spec['frames']))):
            pixel_guard.uint8_rgb(decoded)
            frame = spec['frames'][index]
            png = Path(capture[str(float(frame['scene_frame']))]['path'])
            with Image.open(png) as image:
                reference = np.asarray(image.convert('RGB'), np.uint8)
            errors.append(float(np.abs(decoded.astype(np.int16) - reference.astype(np.int16)).mean()))
            if index % 20 == 0:
                sheet = Image.new('RGB', (thumb_size[0] * 5, (thumb_size[1] + 28) * 4), (42, 42, 42))
                draw = ImageDraw.Draw(sheet)
            cell = index % 20
            x, y = cell % 5 * thumb_size[0], cell // 5 * (thumb_size[1] + 28)
            thumb = Image.fromarray(decoded).resize(thumb_size, Image.Resampling.LANCZOS)
            sheet.paste(thumb, (x, y)); thumb.close()
            label = f'EEVEE32 REVIEW; output {index}; scene {frame["scene_frame"]}'
            draw.text((x + 3, y + thumb_size[1] + 3), label, fill='white')
            if index % 20 == 19 or index == len(spec['frames']) - 1:
                path = folder / f'frames_{index // 20 + 1:03d}.jpg'
                if not path.exists():
                    pending = folder / (uuid.uuid4().hex + '.jpg')
                    sheet.save(pending, quality=92, optimize=True); publish(path, pending)
                else:
                    publish(path)
                sheets.append(str(path)); sheet.close()
        require(len(errors) == len(spec['frames']) and max(errors) < 5 and float(np.mean(errors)) < 3,
                'Lossy transport exceeds proven bounded deviation; preserve output')
        results[view] = {'video': str(video), 'sha256': sha(video), 'bytes': video.stat().st_size,
                         'probe': info, 'decoded_frames': len(errors), 'unique_native_pngs': len(phases),
                         'source_and_decoded_pixel_checks': True, 'every_decoded_frame_sheeted': True,
                         'sheets': sheets, 'frame_mean_abs_rgb_errors': errors,
                         'mean_abs_rgb_error': float(np.mean(errors)), 'maximum_frame_mean_abs_error': max(errors)}
        print('R39 verified complete MP4', view, len(errors), 'outputframes; distinct PNGs', len(phases), flush=True)
    verify_bank(a.bank)
    receipt = {'status': 'COMPLETE VERIFIED TRANSPORT; ROOT PIXEL AND AUTHOR REVIEW PENDING',
               'purpose': spec['purpose'], 'source': spec['scene'], 'spec_sha256': sha(bank / 'SPEC.json'),
               'render_sha256': sha(bank / 'RENDER.json'), 'files': artifacts, 'views': results,
               'frames': spec['frames'], 'fps': spec['fps'], 'duration_seconds': spec['duration_seconds'],
               'cape_status': spec['cape_status'], 'limitations': spec['limitations'], 'native_saves': 0,
               'native_solves': 0, 'scope': 'Every original requested PNG and every decoded frame checked; exact requested phase/time order. No smoothness/contact/author approval inferred.'}
    receipt.update(render_engine='BLENDER_EEVEE_NEXT', samples=32, raytracing=False, export_allowed=False,
                   lighting_fidelity='Different EEVEE body-motion review only; no shading acceptance', source_time_only=True)
    if (outputs / 'MEDIA.json').exists():
        require(read(outputs / 'MEDIA.json') == receipt, 'Prior complete media differs')
    else:
        write_new(outputs / 'MEDIA.json', receipt)
    print('R39 complete package receipt', outputs / 'MEDIA.json')


if __name__ == '__main__':
    main()
