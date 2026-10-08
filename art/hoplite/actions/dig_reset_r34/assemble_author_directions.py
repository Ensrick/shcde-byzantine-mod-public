"""Package exact native renders into labelled four-direction review sheets."""
import hashlib
import json
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[4]
RAW = ROOT / 'art/hoplite/actions/dig_reset_r34/out/author_four_directions_r1'
REVIEW = ROOT / 'art/hoplite/review/dig_reset_r34/author_four_directions_r1'
SOURCE = ROOT / 'art/hoplite/actions/dig_reset_r34/out/initial_pose_v4.blend'
SOURCE_SHA = '0bcf7641edf896d322979ee51e22fd09832b3d34effb694ab7e87169c8acff8e'
ORDER = ['front', 'back', 'left', 'right']
LABELS = {'front': 'Front', 'back': 'Back', 'left': 'His left side', 'right': 'His right side'}


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def font(size):
    return ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', size)


def portable(value):
    if isinstance(value, dict):
        return {portable(k): portable(v) for k, v in value.items()}
    if isinstance(value, list):
        return [portable(v) for v in value]
    if isinstance(value, str):
        return value.replace('\\', '/').replace(ROOT.as_posix() + '/', '')
    return value


def sheet(folder, title, subtitle, target):
    size, margin, header, label = 800, 20, 118, 48
    board = Image.new('RGB', (size * 2 + margin * 3,
                             header + (size + label) * 2 + margin * 3), '#eeece6')
    draw = ImageDraw.Draw(board)
    draw.text((margin, 14), title, fill='#222222', font=font(35))
    draw.text((margin, 64), subtitle, fill='#444444', font=font(25))
    for index, direction in enumerate(ORDER):
        x = margin + (index % 2) * (size + margin)
        y = header + margin + (index // 2) * (size + label + margin)
        draw.text((x + 10, y + 4), LABELS[direction], fill='#222222', font=font(30))
        with Image.open(folder / direction / 'f00001.png') as frame:
            if frame.size != (size, size):
                raise RuntimeError('Expected exact 800px native render; no resizing allowed')
            board.paste(frame.convert('RGB'), (x, y + label))
    board.save(target)


def main():
    if sha(SOURCE) != SOURCE_SHA:
        raise RuntimeError('Source changed since review was requested')
    REVIEW.mkdir(parents=True, exist_ok=True)
    records = {}
    for kind in ['full_equipped', 'upper_unobstructed']:
        raw = RAW / kind
        manifest = json.loads((raw / 'render_manifest.json').read_text())
        receipt = json.loads((raw / 'direction_receipt.json').read_text())
        if manifest['source_sha256'] != SOURCE_SHA or receipt['source_sha256_after'] != SOURCE_SHA:
            raise RuntimeError('Mismatched source provenance')
        public = REVIEW / kind
        public.mkdir(exist_ok=True)
        for direction in manifest['views']:
            folder = public / direction
            folder.mkdir(exist_ok=True)
            image = raw / direction / 'f00001.png'
            expected = manifest['records'][0]['views'][direction]['sha256']
            if sha(image) != expected:
                raise RuntimeError('Rendered PNG hash mismatch')
            shutil.copy2(image, folder / image.name)
        for filename in ['render_manifest.json', 'direction_receipt.json']:
            parsed = json.loads((raw / filename).read_text())
            (public / filename).write_text(json.dumps(portable(parsed), indent=2) + '\n', encoding='utf-8')
        records[kind] = {'raw_manifest_sha256': sha(raw / 'render_manifest.json'),
                         'public_manifest_sha256': sha(public / 'render_manifest.json'),
                         'source_sha256': SOURCE_SHA,
                         'views': manifest['views']}
    sheet(REVIEW / 'full_equipped', 'Current initial pose — unchanged',
          'Four level, orthographic views. Left / right refer to the soldier.',
          REVIEW / 'full_equipped_four_directions.png')
    sheet(REVIEW / 'upper_unobstructed', 'Arms and head — closer inspection',
          'Same pose and materials. Shield hidden only in these diagnostic views.',
          REVIEW / 'arms_head_four_directions.png')
    manifest = {'scope': 'Author-directed inspection of unchanged v4 only; no corrective edits or animation.',
                'source_scene': str(SOURCE.relative_to(ROOT)), 'source_sha256': SOURCE_SHA,
                'raw_root': str(RAW.relative_to(ROOT)), 'records': records,
                'boards': {name: sha(REVIEW / name) for name in
                           ['full_equipped_four_directions.png', 'arms_head_four_directions.png']},
                'render_wrapper_sha256': sha(Path(__file__).with_name('render_author_directions.py')),
                'assembler_sha256': sha(__file__), 'source_unchanged': sha(SOURCE) == SOURCE_SHA,
                'author_approved': False, 'installed': False}
    (REVIEW / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    (REVIEW / 'changes.md').write_text(
        'Unchanged R34 v4 initial pose; no model, grip or animation edits.\n'
        'Front, back, anatomical left and right use level orthographic cameras.\n'
        'Production Cycles materials/team tint; 800px, 24 samples, CPU.\n'
        'Four closer diagnostic views plus a three-quarter view hide only the shield.\n'
        'Author reports both arms and head mangled; correction awaits direction from these images.\n', encoding='utf-8')
    (REVIEW / 'README.md').write_text(
        '# Initial-pose direction review\n\n'
        'The author reports both arms and the head are mangled beyond simple clipping and '
        'requests at least four directions to direct corrections. This packet shows the exact '
        'unchanged `initial_pose_v4.blend`, frame 1. It does not certify anatomy or propose a fix.\n\n'
        'The first sheet shows all equipment. The second shows closer shoulder-to-hand chains '
        'and head with only the shield hidden for inspection. Native 800px PNGs are in the '
        'corresponding named direction folders. An additional right-front three-quarter '
        'diagnostic is in `upper_unobstructed/front34`.\n\n'
        'Cardinal cameras are horizontal and 90 degrees apart. Anatomical left is derived '
        'from the posed left/right hip centres; front is perpendicular to that axis. '
        'Camera matrices, render settings, hashes and unchanged source/pose receipts are retained. '
        'The boards contain exact render pixels with labels added outside each frame.\n', encoding='utf-8')
    print(json.dumps({'review': str(REVIEW), 'source_unchanged': sha(SOURCE) == SOURCE_SHA,
                      'boards': list(manifest['boards'])}))


if __name__ == '__main__':
    main()
