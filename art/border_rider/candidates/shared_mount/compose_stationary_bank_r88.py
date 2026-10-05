"""Complete labelled stationary playback and native phase proofs; no new motion."""
import hashlib, json, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compose_shoot_shield_close_r61 as media
OUT = HERE.parents[1] / 'review/stationary_bank_r88'
sys.path.insert(0, str(OUT.parent / 'rear_smooth_r78/_tools'))
import imageio_ffmpeg
LABELS = {'forward': 'Forward / 0 deg', 'front_right': 'Front-right / -45 deg',
          'right': 'Right / -90 deg', 'rear_right': 'Rear-right / -135 deg',
          'rear': 'Rear / 180 deg', 'rear_left': 'Rear-left / +135 deg',
          'left': 'Left / +90 deg', 'front_left': 'Front-left / +45 deg'}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    path = OUT / 'review_receipt.json'
    receipt = json.loads(path.read_text(encoding='utf-8'))
    assert receipt['checks_pass'] and not receipt['installed']
    for p, digest in receipt['frames'].items():
        assert sha(OUT / p) == digest, p
    fps, count = receipt['native_fps'], receipt['native_output_count']
    assert (fps, count) == (30, 120)
    names = [x[0] for x in receipt['aims']]
    durations = [round((i + 1) * 1000 / fps / 10) * 10 - round(i * 1000 / fps / 10) * 10
                 for i in range(count)]
    outputs = []
    for name in names:
        images = [media.panel(OUT / '_frames/game' / name / f'{i + 1:03d}.png',
                              f'Stationary / {LABELS[name]}', 448) for i in range(count)]
        swatches = Image.new('RGB', (512, 960), media.BG)
        for i, im in enumerate(images):
            swatches.paste(im.resize((64, 64)), ((i % 8) * 64, (i // 8) * 64))
        palette = swatches.quantize(colors=128, method=Image.Quantize.MEDIANCUT)
        frames = [im.quantize(palette=palette, dither=Image.Dither.NONE) for im in images]
        gif_path = OUT / f'{name}.gif'
        frames[0].save(gif_path, save_all=True, append_images=frames[1:], duration=durations,
                       loop=0, optimize=True, disposal=2)
        with Image.open(gif_path) as gif:
            total = 0
            for i in range(gif.n_frames):
                gif.seek(i)
                total += gif.info['duration']
            assert total == 4000
        outputs.append(gif_path)
        sheet = Image.new('RGB', (1152, 1352), media.BG)
        ImageDraw.Draw(sheet).text((8, 4), f'Stationary / {LABELS[name]} / complete 30fps cycle',
                                  font=media.FONT, fill=(238, 233, 221))
        for i in range(count):
            sheet.paste(media.panel(OUT / '_frames/game' / name / f'{i + 1:03d}.png',
                                    f'{i / fps:.2f}s', 96), ((i % 12) * 96, 32 + (i // 12) * 132))
        sheet_path = OUT / f'{name}_phases.jpg'
        sheet.save(sheet_path, quality=96)
        outputs.append(sheet_path)
    def grid(i):
        im = Image.new('RGB', (1536, 872), media.BG)
        ImageDraw.Draw(im).text((12, 5), 'STATIONARY shooting / eight relative aims / complete draw, release and recovery',
                               font=media.FONT, fill=(238, 233, 221))
        for n, name in enumerate(names):
            frame = OUT / '_frames/game' / name / f'{i + 1:03d}.png'
            im.paste(media.panel(frame, LABELS[name], 384), ((n % 4) * 384, 32 + (n // 4) * 420))
        return im
    still = OUT / 'stationary_eight_aims_full_draw.jpg'
    grid(55).save(still, quality=96)
    outputs.append(still)
    for name in names:
        proof = Image.new('RGB', (1536, 616), media.BG)
        ImageDraw.Draw(proof).text((12, 5), f'Stationary {LABELS[name]} / game above, true side below',
                                  font=media.FONT, fill=(238, 233, 221))
        for row, view in enumerate(('game', 'side')):
            for col, i in enumerate(receipt['side_proof_indices']):
                proof.paste(media.panel(OUT / '_frames' / view / name / f'{i + 1:03d}.png',
                                       f'{i / fps:.2f}s', 256), (col * 256, 32 + row * 292))
        proof_path = OUT / f'{name}_side_game_proof.jpg'
        proof.save(proof_path, quality=96)
        outputs.append(proof_path)
    exe = Path(imageio_ffmpeg.get_ffmpeg_exe())
    video = OUT / 'stationary_eight_aims.mp4'
    command = [str(exe), '-hide_banner', '-loglevel', 'error', '-y', '-f', 'rawvideo',
        '-pixel_format', 'rgb24', '-video_size', '1536x872', '-framerate', str(fps), '-i', 'pipe:0',
        '-an', '-c:v', 'libx264', '-preset', 'fast', '-crf', '19', '-threads', '2',
        '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(video)]
    proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                            stderr=subprocess.PIPE, creationflags=0x08000000)
    for repeat in range(3):
        for i in range(count):
            proc.stdin.write(grid(i).tobytes())
    proc.stdin.close()
    proc.stdin = None
    _, err = proc.communicate()
    assert proc.returncode == 0, err.decode(errors='replace')
    decode = subprocess.run([str(exe), '-hide_banner', '-i', str(video), '-f', 'null', '-'],
                            capture_output=True, text=True, creationflags=0x08000000)
    assert decode.returncode == 0 and '1536x872' in decode.stderr and '30 fps' in decode.stderr
    assert 'frame=360' in decode.stderr.replace(' ', '')
    # Preserve diagnostics while removing ffmpeg's progress-line padding.
    (OUT / 'video_decode_log.txt').write_text(
        '\n'.join(line.rstrip() for line in decode.stderr.splitlines()) + '\n', encoding='utf-8')
    outputs.append(video)
    (OUT / 'media_receipt.json').write_text(json.dumps(dict(
        source_receipt_sha256=sha(path), composer_sha256=sha(Path(__file__)), encoder_sha256=sha(exe),
        media_sha256={p.name: sha(p) for p in outputs}, native_fps=fps, native_frames_per_aim=count,
        bitmap_interpolation=False, gif_duration_ms=4000, video_frames=360, video_seconds=12,
        decode_verified=True, author_review='pending', installed=False), indent=2))
    print('R88 full stationary bank composed and decoded: 360 frames at30fps.')

if __name__ == '__main__':
    main()
