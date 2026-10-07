"""Review native R127 frames without painting assets or interpolating poses."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw

R = Path(__file__).resolve().parents[4]
O = R / 'art/border_rider/review/shoulder_draw_r127'
OLD = R / 'art/border_rider/review/rear_draw_r124'
sys.path.insert(0, str(R / 'art/border_rider/review/rear_smooth_r78/_tools'))
import imageio_ffmpeg

BG = (38, 37, 35)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

def panel(path, label, size=600):
    src = Image.open(path).convert('RGBA')
    src.thumbnail((size, size), Image.Resampling.LANCZOS)
    canvas = Image.new('RGB', (size, size + 30), BG)
    canvas.paste(src, ((size-src.width)//2, (size-src.height)//2), src)
    ImageDraw.Draw(canvas).text((8, size+7), label, fill=(240, 237, 227))
    return canvas

def encode(name, frames, dims, count):
    exe = imageio_ffmpeg.get_ffmpeg_exe()
    dest = O / name
    proc = subprocess.Popen([exe, '-hide_banner', '-loglevel', 'error', '-y',
        '-f', 'rawvideo', '-pixel_format', 'rgb24', '-video_size', dims,
        '-framerate', '30', '-i', 'pipe:0', '-an', '-c:v', 'libx264',
        '-preset', 'fast', '-crf', '19', '-threads', '2', '-pix_fmt', 'yuv420p',
        '-movflags', '+faststart', str(dest)], stdin=subprocess.PIPE,
        stderr=subprocess.PIPE, creationflags=0x08000000)
    for _ in range(3):
        for i in range(count):
            proc.stdin.write(frames(i).tobytes())
    proc.stdin.close()
    proc.stdin = None
    _, err = proc.communicate()
    assert proc.returncode == 0, err.decode()
    chk = subprocess.run([exe, '-v', 'error', '-i', str(dest), '-f', 'null', '-'],
        capture_output=True, creationflags=0x08000000)
    assert chk.returncode == 0, chk.stderr
    return sha(dest)

def main():
    rec = json.loads((O / 'native_frames.json').read_text())
    for path, digest in rec['frames'].items():
        assert sha(O / path) == digest, path
    old = json.loads((OLD / 'comparison_frames.json').read_text())['after']
    for path, digest in old['frames'].items():
        assert sha(OLD / path) == digest, path
    n = rec['samples']
    assert n == 75 and rec['fps'] == 30
    root = O / '_work/frames'
    media = {}
    def grid(i):
        p = Image.new('RGB', (1800, 630), BG)
        for k, view in enumerate(('side', 'quarter', 'game')):
            p.paste(panel(root / view / f'{i+1:03d}.png',
                f'R127 / {view} / {i/30:.2f}s'), (k*600, 0))
        return p
    media['complete_thrust_r127.mp4'] = encode('complete_thrust_r127.mp4', grid, '1800x630', n)
    def compare(i):
        p = Image.new('RGB', (1200, 630), BG)
        j = min(i, 59)
        p.paste(panel(OLD / '_work/comparison/after' / f'{j+1:03d}.png',
            'Earlier R124: 2.0s action + 0.5s final hold'), (0, 0))
        p.paste(panel(root / 'side' / f'{i+1:03d}.png',
            'R127: 2.5s action, native timing'), (600, 0))
        return p
    media['previous_and_new_r127.mp4'] = encode('previous_and_new_r127.mp4', compare, '1200x630', n)
    for view in ('side', 'quarter', 'game'):
        indices = list(range(0, n, 5)) + [n-1]
        sheet = Image.new('RGB', (1800, 330*((len(indices)+5)//6)), BG)
        for k, i in enumerate(indices):
            sheet.paste(panel(root/view/f'{i+1:03d}.png', f'{view} / frame {i+1} / {i/30:.2f}s', 300),
                ((k%6)*300, (k//6)*330))
        p = O / f'{view}_whole_cycle.jpg'
        sheet.save(p, quality=94)
        media[p.name] = sha(p)
    sheet = Image.new('RGB', (1200, 1890), BG)
    # Match semantic action phases, not timing: wind-up / delivery / recovered.
    for k, (old_i, new_i, label) in enumerate(((8, 15, 'wind-up'), (20, 31, 'delivery'), (59, 74, 'recovered'))):
        sheet.paste(panel(OLD/'_work/comparison/after'/f'{old_i+1:03d}.png', f'R124 / {label}'), (0, k*630))
        sheet.paste(panel(root/'side'/f'{new_i+1:03d}.png', f'R127 / {label}'), (600, k*630))
    p = O / 'matched_phases.jpg'
    sheet.save(p, quality=95)
    media[p.name] = sha(p)
    receipt = dict(media=media, composer_sha256=sha(__file__), native_frames_sha256=sha(O/'native_frames.json'),
        old_frames_sha256=sha(OLD/'comparison_frames.json'), repeats=3, video_fps=30, full_decode=True,
        new_action_seconds=2.5, old_action_seconds=2.0, old_final_hold_seconds=0.5,
        source_pose_interpolation=False, asset_repainting=False, author_review='pending', installed=False)
    (O/'media_receipt.json').write_text(json.dumps(receipt, indent=2)+'\n', newline='\n')
    print('R127 complete native review encoded', len(media), 'outputs')

if __name__ == '__main__':
    main()
