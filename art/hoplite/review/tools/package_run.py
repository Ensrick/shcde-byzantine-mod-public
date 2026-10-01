"""Package the Quaternius-derived run candidate at donor timing with the current look."""
import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

from PIL import Image

import atlas_gif
from package_alert import compact_bands, gif_sequence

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
        assert clip['source']['source'] == 'run_candidate/run.json'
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

    # Source cycle: 20 donor frames at 30 fps, sampled into 32 poses.
    # No in-game jog clock exists yet. Keep donor timing for this first look.
    phases = [entry for i in range(16) for entry in (i, f'{i}x')]
    sequence = gif_sequence(phases, [1000 * 20 / 30 / 32] * 32, 'run preview')
    seqfile = args.out / 'sequence.json'
    seqfile.write_text(json.dumps(sequence, indent=2) + '\n')
    atlas_gif.with_bands = compact_bands

    def assemble(root, name, scale, extra=()):
        sys.argv = ['atlas_gif.py', '--frames', str(args.frames / root),
                    '--out', str(args.out), '--name', name, '--title', 'Hoplite run / current look / donor timing',
                    '--scale', str(scale), '--still-phase', '4', *extra]
        atlas_gif.main()

    for root, name, scale in (('native', 'hoplite_run_native', 2), ('close', 'hoplite_run_close', 2)):
        assemble(root, name, scale, ['--sequence', 'walk', '--x-frames', str(args.frames / (root + '_x')),
                                   '--sequence-file', str(seqfile)])
    # Eight-facing proof sheets, using only the two stride extremes.
    for phase in (4, 12):
        assemble('proof', f'hoplite_run_proof_p{phase:02d}', 1,
                 ['--facing-sheet', str(phase), '--still-phase', str(phase), '--stills-only'])
    media = {}
    for path in sorted(args.out.glob('*.gif')):
        with Image.open(path) as image:
            duration = 0
            for i in range(image.n_frames):
                image.seek(i)
                image.load()
                duration += image.info['duration']
            assert image.n_frames == 32 and duration == 670
            assert path.stat().st_size < 4_500_000
            media[path.name] = {'sha256': sha(path), 'frames': image.n_frames,
                                'duration_ms': duration, 'bytes': path.stat().st_size}
    for path in sorted(args.out.glob('*.png')):
        with Image.open(path) as image:
            image.load()
        media[path.name] = {'sha256': sha(path), 'bytes': path.stat().st_size}
    donor = REPO / 'art/shared_humanoid/assets/UAL1_Standard.glb'
    data = donor.read_bytes()
    length, kind = struct.unpack_from('<II', data, 12)
    assert kind == 0x4E4F534A
    document = json.loads(data[20:20 + length])
    assert 'Sprint_Loop' in [a['name'] for a in document['animations']]
    source = json.loads((REPO / 'art/hoplite/actions/run_candidate/run.json').read_text())
    assert source['fps'] == 30
    assert source['actions']['Hoplite_Run']['frames'][-1] == 20
    candidate = REPO / 'art/hoplite/actions/run_candidate'
    assert sha(candidate / 'build.py') == source['meta']['builder_sha256']
    checks = json.loads((candidate / 'checks.json').read_text())
    assert checks == source['meta']['checks']
    assert checks['pelvis_vertical_range_mm'] <= 80
    assert checks['feet']['planted_drift_mm'] <= 1
    assert all(checks['feet']['plants'][s] for s in 'lr')
    receipt = {'schema': 'hoplite_run_review/1', 'inputs': inputs, 'media': media,
               'donor': {'file': 'art/shared_humanoid/assets/UAL1_Standard.glb',
                         'sha256': sha(donor), 'action': 'Sprint_Loop',
                         'source_url': 'https://quaternius.com/packs/universalanimationlibrary.html',
                         'license': 'CC0 1.0 Universal',
                         'license_sha256': sha(donor.parent / 'LICENSE_AnimationLibrary.txt')},
               'candidate': {'builder_sha256': sha(candidate / 'build.py'),
                             'shared_builder_sha256': sha(candidate.parent / 'b3_walk.py'),
                             'checks_sha256': sha(candidate / 'checks.json'),
                             'checks': checks},
               'cadence': {'donor_frames': 20, 'donor_fps': 30, 'source_cycle_ms': 1000 * 20 / 30,
                           'gif_cycle_ms': 670,
                           'status': 'donor timing for preview; no installed run or measured travel match'}}
    (args.out / 'review_receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print('Verified', sum(v['frame_count'] for v in inputs.values()), 'beauty/mask pairs,',
          len(media), 'review files, and 670 ms donor-timed run loops.')


if __name__ == '__main__':
    main()
