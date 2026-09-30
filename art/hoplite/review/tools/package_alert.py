"""Finish Claude's recovered idle/alert renders without changing animation inputs.

Run with --frames pointing to a folder containing alert_b4, alert_b3,
and alert_b4_zoom, each produced by atlas_clip.py.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import atlas_gif

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def gif_sequence(phases, delays, label):
    # GIF delays are whole centiseconds. Round cumulative time, keeping error
    # within 5 ms instead of adding 5 ms to every 75 ms pose.
    elapsed = previous = 0
    result = []
    for phase, delay in zip(phases, delays):
        elapsed += delay
        endpoint = round(elapsed / 10) * 10
        result.append([phase, endpoint - previous, label])
        previous = endpoint
    return result


def compact_bands(image, header, footer):
    """Keep the figure large on a phone instead of stretching for a long label."""
    header = header.split('  |  atlas path:')[0].replace('game camera, ', '')
    if footer.startswith('atlas path:'):
        team = 'blue' if 'blue team' in footer else 'red'
        footer = f'Cycles 32 / hoplite-b / {team} team / brushed-steel helmet'
    width = max(image.width, 380)
    face = atlas_gif.font(14)

    def wrap(text):
        lines, current = [], ''
        for word in text.split():
            trial = (current + ' ' + word).strip()
            if current and face.getlength(trial) > width - 16:
                lines.append(current)
                current = word
            else:
                current = trial
        return lines + [current]

    top, bottom = wrap(header), wrap(footer)
    top_height, bottom_height = len(top) * 20 + 12, len(bottom) * 20 + 12
    result = Image.new('RGB', (width, image.height + top_height + bottom_height), atlas_gif.BAND)
    result.paste(image, ((width - image.width) // 2, top_height))
    draw = ImageDraw.Draw(result)
    for i, line in enumerate(top):
        draw.text((8, 6 + 20 * i), line, font=face, fill='white')
    for i, line in enumerate(bottom):
        draw.text((8, top_height + image.height + 6 + 20 * i), line, font=face, fill=(210, 210, 210))
    return result


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--frames', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    receipt = {'schema': 'hoplite_alert_review/1', 'inputs': {}, 'media': {}}
    for name in ('alert_b4', 'alert_b3', 'alert_b4_zoom'):
        root = args.frames / name
        clip = json.loads((root / 'clip.json').read_text())
        for field in ('base', 'config'):
            path = Path(clip[field])
            if not path.is_absolute():
                path = REPO / path
            assert digest(path).upper() == clip[field + '_sha256']
        source = REPO / 'art/hoplite/actions' / clip['source']['source']
        assert digest(source) == clip['source']['sha256']
        assert len(clip['frames']) == len(clip['phases']) * len(clip['facings'])
        assert clip['render']['engine'] == 'CYCLES'
        assert clip['helmet_flag']['applied']
        images = {}
        for frame in clip['frames']:
            for suffix in ('.png', '_raw_m.png'):
                path = root / (frame['key'] + suffix)
                with Image.open(path) as im:
                    im.load()
                    assert im.getbbox() is not None
                images[path.name] = digest(path)
        receipt['inputs'][name] = {
            'source_sha256': digest(source), 'frame_count': len(clip['frames']),
            'image_sha256': images, 'clip_sha256': digest(root / 'clip.json')}
        (out / f'clip_{name}.json').write_text(json.dumps(clip, indent=2) + '\n')

    # Private runtime: 29 phases at three updates, final phase at two, 40 Hz.
    private = gif_sequence(range(1, 31), [75] * 29 + [50], 'private track, 89 updates')
    table_a = (list(range(1, 16)) + list(range(15, 0, -1)) + list(range(1, 31))
               + list(range(30, 14, -1)) + list(range(16, 31)) + list(range(29, 0, -1)))
    table_b = list(range(1, 31)) + list(range(30, 0, -1)) + [1] * 36
    sequences = {'private': private,
                 'native_a': gif_sequence(table_a, [25] * len(table_a), 'native fallback table A'),
                 'native_b': gif_sequence(table_b, [25] * len(table_b), 'native fallback table B')}
    for name, sequence in sequences.items():
        (out / f'sequence_{name}.json').write_text(json.dumps(sequence, indent=2) + '\n')

    def assemble(root, sequence, name, title, extra=()):
        sys.argv = [str(HERE / 'atlas_gif.py'),
                        '--frames', str(args.frames / root), '--out', str(out),
                        '--sequence-file', str(out / f'sequence_{sequence}.json'),
                        '--name', name, '--title', title, '--still-phase', '8',
                        *extra]
        atlas_gif.with_bands = compact_bands
        atlas_gif.main()

    assemble('alert_b4', 'private', 'hoplite_alert_B4_atlas',
             'Hoplite idle / alert B4, current motion', ['--facing-sheet', '8'])
    assemble('alert_b4_zoom', 'private', 'hoplite_alert_B4_close',
             'Hoplite idle / alert B4, close', ['--scale', '1'])
    for table in ('a', 'b'):
        assemble('alert_b3', f'native_{table}', f'hoplite_idle_B3_table_{table}',
                 f'Hoplite native idle fallback B3, table {table.upper()}')
    assemble('alert_b4', 'private', 'hoplite_alert_B4_blue',
             'Hoplite idle / alert B4, blue team', ['--facings', '2', '--team', 'blue'])

    for path in sorted(out.glob('*.gif')):
        with Image.open(path) as im:
            duration = 0
            for i in range(im.n_frames):
                im.seek(i)
                im.load()
                duration += im.info['duration']
            receipt['media'][path.name] = {'sha256': digest(path), 'frames': im.n_frames,
                                          'duration_ms': duration, 'bytes': path.stat().st_size}
            assert path.stat().st_size < 4_500_000
            expected = 3000 if 'table_a' in path.name else 2400 if 'table_b' in path.name else 2220
            assert duration == expected, (path.name, duration, expected)
    for path in sorted(out.glob('*.png')):
        with Image.open(path) as im:
            im.load()
        receipt['media'][path.name] = {'sha256': digest(path), 'bytes': path.stat().st_size}
    (out / 'review_receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print('Verified recovered inputs, 300 beauty/mask pairs, and', len(receipt['media']), 'review files.')


if __name__ == '__main__':
    main()
