"""Package actual Cycles joint-test frames; no image synthesis or pose edits."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[2] / 'review/arm_controls_r44'
BG = (43, 46, 50, 255)
FONT = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 18)
SAMPLES = list(range(1, 25, 2))


def tile(path, label):
    with Image.open(path) as source:
        source = source.convert('RGBA')
        result = Image.new('RGBA', (source.width, source.height + 36), BG)
        result.alpha_composite(source)
    ImageDraw.Draw(result).text((10, result.height - 31), label, font=FONT, fill='white')
    return result.convert('RGB')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    build = json.loads((OUT / 'rig_checks.json').read_text(encoding='utf-8'))
    saved = json.loads((OUT / 'saved_checks.json').read_text(encoding='utf-8'))
    assert saved['scene_sha256'] == build['candidate_sha256']
    assert len(saved['half_frame_checks']) == 49
    frames_by_view = {}
    media = {}
    for view in ('side', 'front', 'threequarter', 'game'):
        frames = [tile(OUT / 'frames' / view / f'{i:02d}.png',
                       f'Elbow hinge test / {view} / not an attack') for i in SAMPLES]
        frames_by_view[view] = frames
        dest = OUT / f'border_rider_hinge_test_{view}_r44.gif'
        frames[0].save(dest, save_all=True, append_images=frames[1:],
                       duration=200, loop=0, optimize=False, disposal=2)
        with Image.open(dest) as gif:
            duration = 0
            assert gif.n_frames == len(SAMPLES)
            for i in range(gif.n_frames):
                gif.seek(i)
                duration += gif.info['duration']
            assert duration == 2400
        assert dest.stat().st_size < 5_000_000
        media[dest.name] = {'sha256': sha(dest), 'frames': 12, 'cycle_ms': duration}
        contacts = Image.new('RGB', (4 * 320, 3 * 338), BG[:3])
        for i, frame in enumerate(frames):
            contacts.paste(frame.resize((320, 338), Image.Resampling.LANCZOS),
                           ((i % 4) * 320, (i // 4) * 338))
        contacts.save(OUT / f'all_hinge_phases_{view}_r44.jpg', quality=94)
    paired = []
    for left, right in zip(frames_by_view['side'], frames_by_view['threequarter']):
        frame = Image.new('RGB', (960, 507), BG[:3])
        frame.paste(left.resize((480, 507), Image.Resampling.LANCZOS), (0, 0))
        frame.paste(right.resize((480, 507), Image.Resampling.LANCZOS), (480, 0))
        paired.append(frame)
    dest = OUT / 'border_rider_hinge_test_two_views_r44.gif'
    paired[0].save(dest, save_all=True, append_images=paired[1:],
                   duration=200, loop=0, optimize=False, disposal=2)
    assert dest.stat().st_size < 5_000_000
    media[dest.name] = {'sha256': sha(dest), 'frames': 12, 'cycle_ms': 2400}
    sheet = Image.new('RGB', (3 * 640, 3 * 676), BG[:3])
    for row, view in enumerate(('front', 'side', 'threequarter')):
        for col, frame in enumerate((1, 7, 13)):
            sheet.paste(tile(OUT / 'frames' / view / f'{frame:02d}.png',
                             f'{view} / diagnostic frame {frame}'), (col * 640, row * 676))
    sheet.save(OUT / 'hinge_test_angles_r44.jpg', quality=94)
    forearm = Image.new('RGB', (3 * 640, 2 * 676), BG[:3])
    for row, view in enumerate(('side', 'threequarter')):
        for col, roll in enumerate((-35, 0, 35)):
            forearm.paste(tile(OUT / 'forearm_proof' / view / f'{roll:+03d}.png',
                              f'{view} / forearm rotation {roll:+d} deg'),
                          (col * 640, row * 676))
    forearm.save(OUT / 'forearm_rotation_r44.jpg', quality=94)
    extra = OUT / 'joint_proof'
    if (extra / 'back.png').exists():
        sheet = Image.new('RGB', (3 * 640, 676), BG[:3])
        for col, view in enumerate(('front_unobstructed', 'side_unobstructed', 'back')):
            sheet.paste(tile(extra / f'{view}.png', view.replace('_', ' ') + ' / hinge test'),
                        (col * 640, 0))
        sheet.save(OUT / 'unobstructed_joint_views_r44.jpg', quality=94)
    (OUT / 'media_receipt.json').write_text(json.dumps({
        'candidate_scene_sha256': build['candidate_sha256'],
        'composer_sha256': sha(Path(__file__)), 'media': media,
        'purpose': 'Right-arm constraint diagnostic only; no unit attack.',
        'author_review': 'pending', 'installed': False,
    }, indent=2), encoding='utf-8')
    print(json.dumps(media, indent=2))


if __name__ == '__main__':
    main()
