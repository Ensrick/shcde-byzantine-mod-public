"""Package one walk review with the current look and native/x frame alternation."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image

import atlas_gif
from package_alert import compact_bands

REPO = Path(__file__).resolve().parents[4]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--frames', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    inputs = {}
    for name in ('native', 'native_x', 'close', 'close_x', 'proof'):
        root = args.frames / name
        clip = json.loads((root / 'clip.json').read_text())
        assert clip['config'].endswith('sleeve_match/sprite_config.candidate.json')
        assert sha(REPO / clip['config']).upper() == clip['config_sha256']
        assert sha(Path(clip['base'])).upper() == clip['base_sha256']
        assert sha(REPO / 'art/hoplite/actions' / clip['source']['source']) == clip['source']['sha256']
        assert clip['helmet_flag']['applied']
        override = clip['sleeve_colour_override']
        assert override['geometry_pose_sha256_before'] == override['geometry_pose_sha256_after']
        assert override['geometry_and_source_material_unchanged']
        images = {}
        for entry in clip['frames']:
            for suffix in ('.png', '_raw_m.png'):
                path = root / (entry['key'] + suffix)
                with Image.open(path) as image:
                    image.load()
                    assert image.getbbox() is not None
                images[path.name] = sha(path)
        inputs[name] = {'clip_sha256': sha(root / 'clip.json'),
                        'frame_count': len(clip['frames']), 'images': images}
        (args.out / f'clip_{name}.json').write_bytes((root / 'clip.json').read_bytes())

    # Inferred carrier cadence: native pose 50 ms, x pose 25 ms, 16 phases.
    # Alternating 20/30 ms for the x poses preserves a 1200 ms cycle in GIF.
    sequence = [entry for i in range(16) for entry in (
        [i, 50, 'walk'], [f'{i}x', 20 if i % 2 == 0 else 30, 'walk halfway'])]
    seqfile = args.out / 'sequence.json'
    seqfile.write_text(json.dumps(sequence, indent=2) + '\n')
    atlas_gif.with_bands = compact_bands

    def assemble(root, name, scale, extra=()):
        sys.argv = ['atlas_gif.py', '--frames', str(args.frames / root),
                    '--out', str(args.out), '--name', name, '--title', 'Hoplite walk / current look',
                    '--scale', str(scale), '--still-phase', '4', *extra]
        atlas_gif.main()

    for root, name, scale in (('native', 'hoplite_walk_native', 2), ('close', 'hoplite_walk_close', 2)):
        assemble(root, name, scale, ['--sequence', 'walk', '--x-frames', str(args.frames / (root + '_x')),
                                   '--sequence-file', str(seqfile)])
    # Eight-facing proof sheets, using only the two stride extremes.
    for phase in (4, 12):
        assemble('proof', f'hoplite_walk_proof_p{phase:02d}', 1,
                 ['--facing-sheet', str(phase), '--still-phase', str(phase), '--stills-only'])
    media = {}
    for path in sorted(args.out.glob('*.gif')):
        with Image.open(path) as image:
            duration = 0
            for i in range(image.n_frames):
                image.seek(i)
                image.load()
                duration += image.info['duration']
            assert image.n_frames == 32 and duration == 1200
            assert path.stat().st_size < 4_500_000
            media[path.name] = {'sha256': sha(path), 'frames': image.n_frames,
                                'duration_ms': duration, 'bytes': path.stat().st_size}
    for path in sorted(args.out.glob('*.png')):
        with Image.open(path) as image:
            image.load()
        media[path.name] = {'sha256': sha(path), 'bytes': path.stat().st_size}
    receipt = {'schema': 'hoplite_walk_review/1', 'inputs': inputs, 'media': media,
               'cadence': {'native_ms': 50, 'alternate_ms': 25, 'cycle_ms': 1200,
                           'status': 'inferred from carrier speed, not a live movement trace'}}
    (args.out / 'review_receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print('Verified', sum(v['frame_count'] for v in inputs.values()), 'beauty/mask pairs,',
          len(media), 'review files, and 1200 ms walk loops.')


if __name__ == '__main__':
    main()
