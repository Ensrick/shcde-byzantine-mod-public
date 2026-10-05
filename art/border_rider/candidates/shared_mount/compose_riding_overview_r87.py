"""Label all eight riding aims using verified native frames, without new motion."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'review/riding_front_left_r87'
sys.path.insert(0, str(HERE))
import compose_shoot_shield_close_r61 as media
sys.path.insert(0, str(OUT.parent / 'rear_smooth_r78/_tools'))
import imageio_ffmpeg

AIMS = (
    ('Forward / 0 deg', 'riding_shot_r80'),
    ('Front-right / -45 deg', 'riding_diagonal_r81'),
    ('Right / -90 deg', 'riding_right_r82'),
    ('Rear-right / -135 deg', 'riding_rear_right_r83'),
    ('Rear / 180 deg', 'riding_rear_r84'),
    ('Rear-left / +135 deg', 'riding_rear_left_r85'),
    ('Left / +90 deg', 'riding_left_r86'),
    ('Front-left / +45 deg', 'riding_front_left_r87'),
)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    current_path = ROOT / 'CURRENT_ART.json'
    current = json.loads(current_path.read_text(encoding='utf-8'))
    frozen = {str(current_path): sha(current_path)}
    approvals = {}
    for label, name in AIMS:
        root = OUT.parent / name
        path = root / 'review_receipt.json'
        receipt = json.loads(path.read_text(encoding='utf-8'))
        assert receipt['checks_pass'] and not receipt['installed']
        assert (receipt['native_fps'], receipt['native_output_count'], receipt['duration_seconds']) == (30, 120, 4)
        frozen[str(path)] = sha(path)
        frame_hashes = {p.replace('\\', '/'): h for p, h in receipt['frames'].items()}
        matches = [x for x in current.values() if isinstance(x, dict)
                   and x.get('review') == f'art/border_rider/review/{name}/README.md']
        assert len(matches) == 1, name
        approved = matches[0].get('author_review', {}).get('status') == 'accepted_shown_action'
        if name != 'riding_front_left_r87':
            assert approved, name
        approvals[name] = 'accepted shown action' if approved else 'author review pending'
        for i in range(120):
            rel = f'_frames/game/{i + 1:03d}.png'
            frame = root / rel
            assert sha(frame) == frame_hashes[rel], frame
            frozen[str(frame)] = frame_hashes[rel]

    def grid(i):
        image = Image.new('RGB', (1792, 1000), media.BG)
        ImageDraw.Draw(image).text((12, 5),
            'Eight relative riding-shot aims / horse heading fixed / front-left awaiting author review',
            font=media.FONT, fill=(238, 233, 221))
        for n, (label, name) in enumerate(AIMS):
            tag = ' / REVIEW' if approvals[name] == 'author review pending' else ' / accepted'
            frame = OUT.parent / name / '_frames/game' / f'{i + 1:03d}.png'
            image.paste(media.panel(frame, label + tag, 448), ((n % 4) * 448, 32 + (n // 4) * 484))
        return image

    still = OUT / 'eight_riding_aims_full_draw.jpg'
    grid(55).save(still, quality=96)
    video = OUT / 'eight_riding_aims.mp4'
    exe = Path(imageio_ffmpeg.get_ffmpeg_exe())
    cmd = [str(exe), '-hide_banner', '-loglevel', 'error', '-y', '-f', 'rawvideo',
           '-pixel_format', 'rgb24', '-video_size', '1792x1000', '-framerate', '30',
           '-i', 'pipe:0', '-an', '-c:v', 'libx264', '-preset', 'fast', '-crf', '19',
           '-threads', '2', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(video)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                            stderr=subprocess.PIPE, creationflags=0x08000000)
    for repeat in range(2):
        for i in range(120):
            proc.stdin.write(grid(i).tobytes())
    proc.stdin.close()
    proc.stdin = None
    _, err = proc.communicate()
    assert proc.returncode == 0, err.decode(errors='replace')
    decode = subprocess.run([str(exe), '-hide_banner', '-i', str(video), '-f', 'null', '-'],
                            capture_output=True, text=True, creationflags=0x08000000)
    assert decode.returncode == 0 and '1792x1000' in decode.stderr and '30 fps' in decode.stderr
    assert 'frame=240' in decode.stderr.replace(' ', '')
    assert all(sha(Path(p)) == h for p, h in frozen.items())
    (OUT / 'overview_receipt.json').write_text(json.dumps(dict(
        scope='Labelled composition of existing native game-camera frames, no new motion or physical certification',
        aim_sources=list(AIMS), author_review_by_source=approvals,
        source_sha256=frozen, composer_sha256=sha(Path(__file__)), encoder_sha256=sha(exe),
        media_sha256={p.name: sha(p) for p in (still, video)},
        native_frames_per_aim=120, native_fps=30, duration_seconds=8, video_frames=240,
        repeats=2, decode_verified=True, bitmap_interpolation=False, installed=False), indent=2) + '\n', encoding='utf-8')
    print('Eight riding aims composed and decoded: 240 frames at 30fps; last aim pending author review.')

if __name__ == '__main__':
    main()
