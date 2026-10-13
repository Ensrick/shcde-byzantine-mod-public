"""Compose real, hash-checked native views and their matching original source."""
from pathlib import Path
import json, hashlib, subprocess, imageio_ffmpeg, sys
from PIL import Image, ImageDraw, ImageFont

H = Path(__file__).resolve().parent
R = H.parents[3]
W = H / '_work'
old = H.parent / 'relaxed_idle_r109'
read = lambda p: json.loads(p.read_text(encoding='utf8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
rare = len(sys.argv)>1 and sys.argv[-1]=='rare'
prefix = 'rare_' if rare else ''
render_root = W / ('rare_renders' if rare else 'renders')
rec = read(H / (prefix+'render_receipt.json'))
source = read(old / 'head_turn_render_receipt.json')
assert sha(old / 'head_turn_render_receipt.json') == rec['source_render_receipt_sha256']
assert rec['cameras'] == source['cameras']
assert rec['native_phases'] == source['native_phases']
for receipt in [rec, source]:
    for item in receipt['native_views']:
        assert sha(R / item['path']) == item['sha256'], item['path']
font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 18)

def picture(path):
    im = Image.open(path).convert('RGBA')
    bg = Image.new('RGBA', im.size, (44, 46, 50, 255))
    bg.alpha_composite(im)
    return bg.convert('RGB')

def row(root, frame, label):
    out = Image.new('RGB', (1440, 510), (44, 46, 50))
    draw = ImageDraw.Draw(out)
    for i, view in enumerate(['quarter', 'side', 'rear']):
        out.paste(picture(root / view / f'p{frame:03d}.png'), (480 * i, 30))
        draw.text((480 * i + 10, 6), f'{label} / {view} / {frame / 40:.2f}s', font=font, fill='white')
    return out

new_frames, comparison = [], []
for frame in rec['native_phases']:
    new = row(render_root, frame, 'Rare horse idle' if rare else 'More rider movement')
    before = row(old / '_work/renders/head_turn', frame, 'Previous rider movement')
    both = Image.new('RGB', (1440, 1020), (44, 46, 50))
    both.paste(before, (0, 0)); both.paste(new, (0, 510))
    new_frames.append(new); comparison.append(both)

def encode(name, frames):
    path = H / name
    assert not path.exists(), 'Preserve existing media before rebuilding'
    width, height = frames[0].size
    command = [imageio_ffmpeg.get_ffmpeg_exe(), '-loglevel', 'error', '-f', 'rawvideo',
               '-pixel_format', 'rgb24', '-video_size', f'{width}x{height}', '-framerate', '20',
               '-i', 'pipe:0', '-an', '-c:v', 'libx264', '-threads', '2', '-crf', '19',
               '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(path)]
    proc = subprocess.Popen(command, stdin=subprocess.PIPE)
    for frame in frames: proc.stdin.write(frame.tobytes())
    proc.stdin.close(); assert proc.wait() == 0
    reader = imageio_ffmpeg.read_frames(str(path), pix_fmt='rgb24')
    metadata = next(reader)
    decoded = [Image.frombytes('RGB', (width, height), b) for b in reader]
    assert len(decoded) == 72 and abs(metadata['duration'] - 3.6) < .03
    audit = W / 'audit' / path.stem; audit.mkdir(parents=True, exist_ok=True)
    pages = []
    # Inspect every decoded phase, with two columns and no omitted intervals.
    count = 12 if height == 510 else 6
    for start in range(0, 72, count):
        sheet = Image.new('RGB', (1440, (count // 2) * (height // 2)), (44, 46, 50))
        for i, frame in enumerate(decoded[start:start + count]):
            sheet.paste(frame.resize((720, height // 2), Image.Resampling.LANCZOS),
                        ((i % 2) * 720, (i // 2) * (height // 2)))
        out = audit / f'decoded_{start:03d}.jpg'
        sheet.save(out, quality=95); pages.append(out.relative_to(R).as_posix())
    return {'sha256': sha(path), 'decoded_frames': len(decoded),
            'duration_seconds': metadata['duration'], 'size_bytes': path.stat().st_size,
            'audit_pages': pages}

media = {}
media[prefix+'rest_all_angles.mp4'] = encode(prefix+'rest_all_angles.mp4', new_frames)
if not rare: media['rest_before_after.mp4'] = encode('rest_before_after.mp4', comparison)
close = Image.new('RGB', (1280, 1500), (44, 46, 50)); draw = ImageDraw.Draw(close)
for i, view in enumerate(['front', 'right', 'left', 'back']):
    close.paste(picture(render_root / 'close' / f'{view}.png'), ((i % 2) * 640, (i // 2) * 750 + 30))
    draw.text(((i % 2) * 640 + 10, (i // 2) * 750 + 6), view, font=font, fill='white')
out = H / (prefix+'rider_closeups.jpg'); assert not out.exists(); close.save(out, quality=95)
media[out.name] = {'sha256': sha(out), 'size_bytes': out.stat().st_size}
(H / (prefix+'media_receipt.json')).write_text(json.dumps({
    'candidate_sha256': rec['candidate_sha256'],
    'source_sha256': read(H / (prefix+'scene_receipt.json'))['source_sha256'],
    'rider_and_camera_reference_sha256': source['candidate_sha256'],
    'original_and_new_native_frames_hash_checked': True, 'media': media,
    'visual_review': 'PENDING; all actual decoded audit sheets and closeups must be inspected.',
    'composition': 'Only neutral backing, labels and layout; native unchanged camera bank. No painted/model-generated frames.'
}, indent=2) + '\n', encoding='utf8')
print('R110 source/current native movies composed and every phase decoded.')
