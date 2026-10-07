"""Compose verified native R119 views; no repainting or frame interpolation."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compose_views_r116 as original


def main():
    out = HERE.parents[1] / 'review/cape_middle_r119'
    receipt_path = out / 'views_receipt.json'
    receipt = json.loads(receipt_path.read_text(encoding='utf-8'))
    root = Path(receipt['render_root'])
    count = receipt['samples']
    for rel, digest in receipt['frames'].items():
        assert original.sha(root / rel) == digest, rel
    size = 320
    views = list(receipt['views'])
    labels = {'game': 'sprite camera', **original.LABELS}

    def grid(index):
        canvas = Image.new('RGB', (size * 3, (size + 36) * 3), original.media.BG)
        for cell, view in enumerate(views):
            panel = original.media.panel(
                root / view / f'{index + 1:03d}.png',
                f'{labels[view]} / {index / 30:.2f}s', size)
            canvas.paste(panel, ((cell % 3) * size, (cell // 3) * (size + 36)))
        return canvas

    video = out / 'middle_low_seven_views.mp4'
    exe = original.imageio_ffmpeg.get_ffmpeg_exe()
    proc = subprocess.Popen([
        exe, '-hide_banner', '-loglevel', 'error', '-y', '-f', 'rawvideo',
        '-pixel_format', 'rgb24', '-video_size', f'{size * 3}x{(size + 36) * 3}',
        '-framerate', '30', '-i', 'pipe:0', '-an', '-c:v', 'libx264',
        '-preset', 'fast', '-crf', '20', '-threads', '2', '-pix_fmt', 'yuv420p',
        '-movflags', '+faststart', str(video)], stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, creationflags=0x08000000)
    for _ in range(3):
        for index in range(count):
            proc.stdin.write(grid(index).tobytes())
    proc.stdin.close()
    proc.stdin = None
    _, error = proc.communicate()
    assert proc.returncode == 0, error.decode(errors='replace')
    images = {}
    for index, name in [(0, 'ready'), (8, 'windup'), (20, 'thrust'), (42, 'recovery')]:
        path = out / f'middle_low_{name}.jpg'
        grid(index).save(path, quality=93)
        images[path.name] = original.sha(path)
    # Agent review evidence covers the complete cycle, not the GIF's first frame.
    for view in ('right_weapon_side', 'front', 'game'):
        sheet = Image.new('RGB', (size * 6, (size + 36) * 2), original.media.BG)
        for cell, index in enumerate(range(0, count, 5)):
            panel = original.media.panel(
                root / view / f'{index + 1:03d}.png',
                f'{labels[view]} / {index / 30:.2f}s', size)
            sheet.paste(panel, ((cell % 6) * size, (cell // 6) * (size + 36)))
        path = out / f'middle_low_cycle_{view}.jpg'
        sheet.save(path, quality=94)
        images[path.name] = original.sha(path)
    decoded = subprocess.run(
        [exe, '-hide_banner', '-loglevel', 'error', '-i', str(video),
         '-f', 'null', '-'], capture_output=True, creationflags=0x08000000)
    assert decoded.returncode == 0, decoded.stderr.decode(errors='replace')
    (out / 'middle_views_media_receipt.json').write_text(json.dumps({
        'views_receipt_sha256': original.sha(receipt_path),
        'composer_sha256': original.sha(__file__), 'native_fps': 30,
        'repeat_count': 3, 'media_sha256': {video.name: original.sha(video), **images},
        'decode_verified': True, 'native_frames_verified': len(receipt['frames']),
        'review_only': True, 'installed': False}, indent=2), encoding='utf-8')
    print('R119 complete native seven-view video:', video)


if __name__ == '__main__':
    main()
